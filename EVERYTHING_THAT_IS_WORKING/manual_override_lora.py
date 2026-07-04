import time
import serial
import spidev
import RPi.GPIO as GPIO

ARDUINO_PORT = "/dev/ttyUSB0"
BAUD = 9600

LORA_RST = 25
LORA_DIO0 = 4

FREQ = 433E6
SYNC_WORD = 0x12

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
REG_VERSION = 0x42

MODE_LONG_RANGE = 0x80
MODE_SLEEP = 0x00
MODE_STDBY = 0x01
MODE_TX = 0x03
MODE_RX_CONTINUOUS = 0x05

IRQ_TX_DONE = 0x08
IRQ_RX_DONE = 0x40
IRQ_CRC_ERR = 0x20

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

def set_rx():
    write_reg(REG_OP_MODE, MODE_LONG_RANGE | MODE_RX_CONTINUOUS)

def lora_send(message):
    data = message.encode("utf-8")[:240]

    write_reg(REG_OP_MODE, MODE_LONG_RANGE | MODE_STDBY)
    write_reg(REG_IRQ_FLAGS, 0xFF)
    write_reg(REG_FIFO_ADDR_PTR, 0x00)

    for b in data:
        write_reg(REG_FIFO, b)

    write_reg(REG_PAYLOAD_LENGTH, len(data))
    write_reg(REG_OP_MODE, MODE_LONG_RANGE | MODE_TX)

    start = time.time()
    while time.time() - start < 2:
        if read_reg(REG_IRQ_FLAGS) & IRQ_TX_DONE:
            write_reg(REG_IRQ_FLAGS, 0xFF)
            break
        time.sleep(0.01)

    set_rx()

def lora_receive():
    irq = read_reg(REG_IRQ_FLAGS)

    if irq & IRQ_RX_DONE:
        write_reg(REG_IRQ_FLAGS, 0xFF)

        if irq & IRQ_CRC_ERR:
            return None

        packet_len = read_reg(REG_RX_NB_BYTES)
        current_addr = read_reg(REG_FIFO_RX_CURRENT_ADDR)
        write_reg(REG_FIFO_ADDR_PTR, current_addr)

        payload = []
        for _ in range(packet_len):
            payload.append(read_reg(REG_FIFO))

        return bytes(payload).decode("utf-8", errors="ignore")

    return None

def setup_lora():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(LORA_RST, GPIO.OUT)
    GPIO.setup(LORA_DIO0, GPIO.IN)

    GPIO.output(LORA_RST, GPIO.LOW)
    time.sleep(0.01)
    GPIO.output(LORA_RST, GPIO.HIGH)
    time.sleep(0.05)

    spi.open(0, 0)
    spi.max_speed_hz = 5000000
    spi.mode = 0

    version = read_reg(REG_VERSION)
    print("LoRa RegVersion:", hex(version))

    if version != 0x12:
        raise RuntimeError("LoRa chip not detected")

    write_reg(REG_OP_MODE, MODE_LONG_RANGE | MODE_SLEEP)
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
    write_reg(REG_PA_CONFIG, 0x8F)
    write_reg(REG_LNA, read_reg(REG_LNA) | 0x03)
    write_reg(REG_IRQ_FLAGS, 0xFF)

    set_rx()
    print("LoRa bridge ready")

arduino = serial.Serial(ARDUINO_PORT, BAUD, timeout=0.1)
time.sleep(2)

try:
    setup_lora()

    while True:
        line = arduino.readline().decode("utf-8", errors="ignore").strip()

        if line:
            packet = "DATA;" + line
            print("Arduino -> LoRa:", packet)
            lora_send(packet)

        incoming = lora_receive()

        if incoming:
            print("LoRa -> Pi:", incoming)

            if incoming.startswith("CMD:"):
                cmd = incoming.split(":", 1)[1].strip()

                if cmd in ["S", "A", "L", "R"]:
                    arduino.write(cmd.encode("utf-8"))
                    print("Sent to Arduino:", cmd)

        time.sleep(0.05)

except KeyboardInterrupt:
    print("Stopping bridge")

finally:
    arduino.close()
    spi.close()
    GPIO.cleanup()
