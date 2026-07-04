import serial
import time

arduino = serial.Serial('/dev/ttyACM0', 9600, timeout=1)
time.sleep(3)   # give Arduino time to reboot
arduino.flushInput()

while True:
    try:
        data = arduino.readline().decode('utf-8', errors='ignore').strip()

        if not data:
            continue

        print("Raw:", data)

        if data.startswith("MQ135:"):
            value = int(data.split(":")[1])
            print("Air Quality:", value)

    except Exception as e:
        print("Error:", e)