import sys
sys.path.append("/usr/lib/python3/dist-packages")

import time
import json
import cv2
import numpy as np
import serial
import spidev
import RPi.GPIO as GPIO
from picamera2 import Picamera2
from keras.layers import TFSMLayer

# Serial devices on Pi
ARDUINO1_PORT = "/dev/ttyACM0"
ARDUINO2_PORT = "/dev/ttyACM1"
BAUD = 115200

# LoRa pins and settings
LORA_RST = 25
LORA_DIO0 = 4
FREQ = 433E6
SYNC_WORD = 0x12

CLASS_NAMES = [
    "Moss",
    "Crack",
    "Cave_Painting",
    "Nothing"
]

DETECTION_THRESHOLD = 0.75
CONSECUTIVE_FRAMES_REQUIRED = 3
SPRAY_DURATION_SECONDS = 5
EVENT_COOLDOWN_SECONDS = 20
CO2_ALERT_THRESHOLD = 800
SENSOR_POLL_INTERVAL_SECONDS = 10

REG_FIFO = 0x00
REG_OP_MODE = 0x01
REG_FRF_MSB = 0x06
REG_FRF_MID = 0x07
REG_FRF_LSB = 0x08
REG_PA_CONFIG = 0x09
REG_LNA = 0x0C
REG_FIFO_ADDR_PTR = 0x0D
REG_FIFO_TX_BASE_ADDR = 0x0E
REG_FIFO_RX_BASE_ADDR = 0x0F
REG_FIFO_RX_CURRENT_ADDR = 0x10
REG_IRQ_FLAGS = 0x12
REG_RX_NB_BYTES = 0x13
REG_PKT_RSSI_VALUE = 0x1A
REG_MODEM_CONFIG_1 = 0x1D
REG_MODEM_CONFIG_2 = 0x1E
REG_PREAMBLE_MSB = 0x20
REG_PREAMBLE_LSB = 0x21
REG_PAYLOAD_LENGTH = 0x22
REG_MODEM_CONFIG_3 = 0x26
REG_SYNC_WORD = 0x39
REG_DIO_MAPPING_1 = 0x40
REG_VERSION = 0x42

MODE_LONG_RANGE_MODE = 0x80
MODE_SLEEP = 0x00
MODE_STDBY = 0x01
MODE_TX = 0x03
MODE_RX_CONTINUOUS = 0x05

IRQ_TX_DONE_MASK = 0x08
IRQ_RX_DONE_MASK = 0x40
IRQ_PAYLOAD_CRC_ERROR_MASK = 0x20

spi = spidev.SpiDev()

def write_reg(addr, value):
    spi.xfer2([addr | 0x80, value & 0xFF])

def read_reg(addr):
    return spi.xfer2([addr & 0x7F, 0x00])[1]

def set_frequency(freq):
    frf = int((freq / 32000000.0) * (1 << 19))
    write_reg(REG_FRF_MSB, (frf >> 16) & 0xFF)
    write_reg(REG_FRF_MID, (frf >> 8) & 0xFF)
    write_reg(REG_FRF_LSB, frf & 0xFF)

def reset_lora():
    GPIO.output(LORA_RST, GPIO.LOW)
    time.sleep(0.01)
    GPIO.output(LORA_RST, GPIO.HIGH)
    time.sleep(0.01)

def setup_lora():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(LORA_RST, GPIO.OUT)
    GPIO.setup(LORA_DIO0, GPIO.IN)
    reset_lora()

    spi.open(0, 0)
    spi.max_speed_hz = 5000000
    spi.mode = 0

    version = read_reg(REG_VERSION)
    print("LoRa version:", hex(version))
    if version != 0x12:
        raise RuntimeError("LoRa chip not detected")

    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_SLEEP)
    time.sleep(0.01)
    set_frequency(FREQ)
    write_reg(REG_FIFO_TX_BASE_ADDR, 0x00)
    write_reg(REG_FIFO_RX_BASE_ADDR, 0x00)
    write_reg(REG_MODEM_CONFIG_1, 0x72)
    write_reg(REG_MODEM_CONFIG_2, 0x74)
    write_reg(REG_MODEM_CONFIG_3, 0x04)
    write_reg(REG_PREAMBLE_MSB, 0x00)
    write_reg(REG_PREAMBLE_LSB, 0x08)
    write_reg(REG_SYNC_WORD, SYNC_WORD)
    write_reg(REG_LNA, read_reg(REG_LNA) | 0x03)
    write_reg(REG_IRQ_FLAGS, 0xFF)
    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_RX_CONTINUOUS)
    print("LoRa ready")

def send_lora_packet(text):
    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_STDBY)
    time.sleep(0.01)
    write_reg(REG_FIFO_ADDR_PTR, 0)
    payload = text.encode("utf-8")
    for byte in payload:
        write_reg(REG_FIFO, byte)
    write_reg(REG_PAYLOAD_LENGTH, len(payload))
    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_TX)
    while GPIO.input(LORA_DIO0) == 0:
        time.sleep(0.001)
    write_reg(REG_IRQ_FLAGS, IRQ_TX_DONE_MASK)
    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_RX_CONTINUOUS)

def send_serial_cmd(port, cmd):
    port.write((cmd + "\n").encode("utf-8"))
    port.flush()

def read_serial_line(port, timeout=1.0):
    start = time.time()
    while time.time() - start < timeout:
        if port.in_waiting:
            return port.readline().decode("utf-8", errors="ignore").strip()
        time.sleep(0.01)
    return None

def wait_for(arduino, expected_prefix, timeout=2.0):
    start = time.time()
    while time.time() - start < timeout:
        line = read_serial_line(arduino, timeout=0.1)
        if line and line.startswith(expected_prefix):
            return line
    return None

def parse_sensor_line(line):
    parts = (line or "").strip().split(',')
    result = {}
    if len(parts) >= 6 and parts[0] == "SENSORS":
        for i in range(1, len(parts) - 1, 2):
            result[parts[i]] = parts[i + 1]
    return result

def run_detection_loop(arduino1, arduino2):
    model = TFSMLayer("/home/tanvi/SilentGuardian/model.savedmodel", call_endpoint="serving_default")

    camera = Picamera2()
    config = camera.create_preview_configuration(main={"size": (640, 480), "format": "RGB888"})
    camera.configure(config)
    camera.start()
    time.sleep(2.0)
    print("Camera ready")

    consecutive = 0
    last_label = "Nothing"
    spray_active = False
    spray_start = 0
    last_event_label = None
    last_event_time = 0
    last_sensor_poll = 0

    try:
        while True:
            now = time.time()

            if now - last_sensor_poll >= SENSOR_POLL_INTERVAL_SECONDS:
                last_sensor_poll = now
                send_serial_cmd(arduino2, "READ_SENSORS")
                sensor_line = read_serial_line(arduino2, timeout=2.0)
                sensors = parse_sensor_line(sensor_line)
                if "CO2" in sensors:
                    try:
                        co2_value = int(sensors["CO2"])
                    except ValueError:
                        co2_value = None
                    if co2_value is not None and co2_value > CO2_ALERT_THRESHOLD:
                        send_lora_packet(json.dumps({
                            "event": "co2_alert",
                            "co2": co2_value,
                            "timestamp": now
                        }))

            if spray_active:
                if now - spray_start >= SPRAY_DURATION_SECONDS:
                    send_serial_cmd(arduino2, "SPRAY_OFF")
                    send_serial_cmd(arduino2, "HOME_ARM")
                    send_serial_cmd(arduino1, "RESUME")
                    wait_for(arduino1, "RESUMED")
                    spray_active = False
                    send_lora_packet(json.dumps({
                        "event": "spray_complete",
                        "timestamp": time.time()
                    }))
                time.sleep(0.1)
                continue

            frame = camera.capture_array()
            img = cv2.resize(frame, (224, 224)).astype(np.float32)
            img = (img / 127.5) - 1.0
            img = np.expand_dims(img, axis=0)

            output = model(img)
            prediction = output["sequential_7"].numpy()
            index = int(np.argmax(prediction))
            confidence = float(prediction[0][index])
            label = CLASS_NAMES[index]

            if label == last_label and confidence >= DETECTION_THRESHOLD:
                consecutive += 1
            else:
                consecutive = 1
                last_label = label

            print(f"{label} {confidence*100:.1f}% | consecutive={consecutive}")

            event_age = now - last_event_time
            if label != "Nothing" and consecutive >= CONSECUTIVE_FRAMES_REQUIRED:
                if label == last_event_label and event_age < EVENT_COOLDOWN_SECONDS:
                    print(f"Skipping repeated {label} event ({int(event_age)}s since last event)")
                else:
                    if label == "Cave_Painting":
                        print("Cave painting detected: moving toward painting, then checking moss")
                        send_serial_cmd(arduino1, "MOVE_TO_PAINTING")
                        wait_for(arduino1, "MOVED_TO_PAINTING")

                        moss_found = False
                        for _ in range(5):
                            frame2 = camera.capture_array()
                            img2 = cv2.resize(frame2, (224, 224)).astype(np.float32)
                            img2 = (img2 / 127.5) - 1.0
                            img2 = np.expand_dims(img2, axis=0)
                            out2 = model(img2)
                            pred2 = out2["sequential_7"].numpy()
                            idx2 = int(np.argmax(pred2))
                            label2 = CLASS_NAMES[idx2]
                            conf2 = float(pred2[0][idx2])
                            print(f"Moss-check: {label2} {conf2*100:.1f}%")
                            if label2 == "Moss" and conf2 >= DETECTION_THRESHOLD:
                                moss_found = True
                                break
                            time.sleep(0.2)

                        if moss_found:
                            send_serial_cmd(arduino1, "STOP")
                            wait_for(arduino1, "STOPPED")
                            send_serial_cmd(arduino2, "DEPLOY_ARM")
                            time.sleep(0.5)
                            send_serial_cmd(arduino2, "SPRAY_ON")
                            spray_active = True
                            spray_start = time.time()
                            last_event_label = label
                            last_event_time = time.time()
                            send_lora_packet(json.dumps({
                                "event": "painting_moss_spray_started",
                                "label": label,
                                "confidence": confidence,
                                "timestamp": time.time()
                            }))
                        else:
                            print("No moss on painting; sending painting alert and resuming patrol")
                            send_serial_cmd(arduino2, "HOME_ARM")
                            send_serial_cmd(arduino1, "RESUME")
                            wait_for(arduino1, "RESUMED")
                            send_lora_packet(json.dumps({
                                "event": "painting_detected",
                                "label": label,
                                "confidence": confidence,
                                "timestamp": time.time()
                            }))
                            last_event_label = label
                            last_event_time = time.time()

                    elif label == "Moss":
                        print("Moss detected: stop and spray")
                        send_serial_cmd(arduino1, "STOP")
                        wait_for(arduino1, "STOPPED")
                        send_serial_cmd(arduino2, "DEPLOY_ARM")
                        time.sleep(0.5)
                        send_serial_cmd(arduino2, "SPRAY_ON")
                        spray_active = True
                        spray_start = time.time()
                        last_event_label = label
                        last_event_time = time.time()
                        send_lora_packet(json.dumps({
                            "event": "moss_spray_started",
                            "label": label,
                            "confidence": confidence,
                            "timestamp": time.time()
                        }))

                    elif label == "Crack":
                        print("Crack detected: alert only")
                        send_serial_cmd(arduino1, "STOP")
                        wait_for(arduino1, "STOPPED")
                        send_serial_cmd(arduino2, "READ_SENSORS")
                        sensor_line = read_serial_line(arduino2, timeout=2.0)
                        sensors = parse_sensor_line(sensor_line)
                        send_lora_packet(json.dumps({
                            "event": "crack_alert",
                            "label": label,
                            "confidence": confidence,
                            "sensors": sensors,
                            "timestamp": time.time()
                        }))
                        send_serial_cmd(arduino2, "HOME_ARM")
                        send_serial_cmd(arduino1, "RESUME")
                        wait_for(arduino1, "RESUMED")
                        last_event_label = label
                        last_event_time = time.time()

            cv2.putText(frame, f"{label} {confidence*100:.1f}%", (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow("Cavex AI", frame)
            if cv2.waitKey(1) == ord('q'):
                break

    except KeyboardInterrupt:
        print("Stopping main loop")
    finally:
        camera.stop()
        cv2.destroyAllWindows()

def main():
    setup_lora()

    arduino1 = serial.Serial(ARDUINO1_PORT, BAUD, timeout=1)
    arduino2 = serial.Serial(ARDUINO2_PORT, BAUD, timeout=1)

    time.sleep(2)
    arduino1.flushInput()
    arduino2.flushInput()

    try:
        run_detection_loop(arduino1, arduino2)
    finally:
        arduino1.close()
        arduino2.close()
        spi.close()
        GPIO.cleanup()

if __name__ == "__main__":
    main()