import serial
import time

arduino = serial.Serial('/dev/ttyACM0', 9600, timeout=1)
time.sleep(3)

while True:
    data = arduino.readline().decode('utf-8', errors='ignore').strip()

    if data.startswith("MQ135:"):
        value = int(data.split(":")[1])
        print("Air:", value)

        if value < 350:
            arduino.write(b'F')   # walk
            print("Walking 🚶‍♂️")
        else:
            arduino.write(b'S')   # stop
            print("Stopped ❌")