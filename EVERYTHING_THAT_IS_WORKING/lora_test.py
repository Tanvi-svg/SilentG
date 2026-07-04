import spidev
import RPi.GPIO as GPIO
import time

# ==========================
# LoRa Pins
# ==========================
LORA_RST = 25
LORA_DIO0 = 4

# ==========================
# LoRa Settings
# Must match ESP32
# ==========================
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
REG_DIO_MAPPING_1 = 0x40
REG_VERSION = 0x42

MODE_LONG_RANGE_MODE = 0x80
MODE_SLEEP = 0x00
MODE_STDBY = 0x01
MODE_RX_CONTINUOUS = 0x05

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
    print("LoRa RegVersion:", hex(version))

    if version != 0x12:
        raise RuntimeError("LoRa chip not detected")

    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_SLEEP)
    time.sleep(0.01)

    set_frequency(FREQ)

    write_reg(REG_FIFO_TX_BASE_ADDR, 0x00)
    write_reg(REG_FIFO_RX_BASE_ADDR, 0x00)

    # Explicit common defaults to match Sandeep Mistry LoRa library
    # BW 125 kHz, CR 4/5, explicit header
    write_reg(REG_MODEM_CONFIG_1, 0x72)

    # SF7, CRC off
    write_reg(REG_MODEM_CONFIG_2, 0x74)

    # Low data rate optimize off, AGC auto on
    write_reg(REG_MODEM_CONFIG_3, 0x04)

    write_reg(REG_PREAMBLE_MSB, 0x00)
    write_reg(REG_PREAMBLE_LSB, 0x08)

    write_reg(REG_SYNC_WORD, SYNC_WORD)

    # Boost LNA
    write_reg(REG_LNA, read_reg(REG_LNA) | 0x03)

    # Clear IRQs
    write_reg(REG_IRQ_FLAGS, 0xFF)

    # Continuous receive
    write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_RX_CONTINUOUS)

    print("LoRa receiver ready")

def read_packet():
    irq_flags = read_reg(REG_IRQ_FLAGS)

    if irq_flags & IRQ_RX_DONE_MASK:
        write_reg(REG_IRQ_FLAGS, 0xFF)

        if irq_flags & IRQ_PAYLOAD_CRC_ERROR_MASK:
            print("CRC error")
            return None

        packet_len = read_reg(REG_RX_NB_BYTES)
        current_addr = read_reg(REG_FIFO_RX_CURRENT_ADDR)
        write_reg(REG_FIFO_ADDR_PTR, current_addr)

        payload = []
        for _ in range(packet_len):
            payload.append(read_reg(REG_FIFO))

        try:
            message = bytes(payload).decode("utf-8", errors="ignore")
        except Exception:
            message = str(payload)

        rssi = read_reg(REG_PKT_RSSI_VALUE) - 164

        return message, rssi

    return None

try:
    setup_lora()

    while True:
        packet = read_packet()

        if packet:
            message, rssi = packet
            print("Received:", message)
            print("RSSI:", rssi, "dBm")
            print("-" * 30)

        time.sleep(0.05)

except KeyboardInterrupt:
    print("\nStopping LoRa receiver")

finally:
    try:
        write_reg(REG_OP_MODE, MODE_LONG_RANGE_MODE | MODE_SLEEP)
    except Exception:
        pass

    spi.close()
    GPIO.cleanup()
