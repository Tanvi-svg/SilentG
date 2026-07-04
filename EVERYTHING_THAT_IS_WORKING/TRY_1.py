import serial
import time

# ==========================
# CONNECT TO ARDUINO
# ==========================
arduino = serial.Serial('/dev/ttyACM0', 9600, timeout=1)
time.sleep(3)

print("Raspberry Pi connected to Arduino\n")

while True:
    try:
        data = arduino.readline().decode('utf-8', errors='ignore').strip()

        if not data:
            continue

        print("Raw:", data)

        values = {}

        parts = data.split(";")

        for part in parts:
            if ":" in part:
                key, val = part.split(":", 1)
                values[key.strip()] = val.strip()

        mq = int(values.get("MQ135", 0))
        temp = float(values.get("TEMP", 0))
        hum = float(values.get("HUM", 0))
        ir1 = int(values.get("IR1", 1))
        ir2 = int(values.get("IR2", 1))
        ir3 = int(values.get("IR3", 1))
        ir4 = int(values.get("IR4", 1))
        dist = float(values.get("DIST", 999))

        print(f"Air Quality : {mq}")
        print(f"Temp        : {temp} C")
        print(f"Humidity    : {hum} %")
        print(f"Distance    : {dist} cm")
        print(f"IR Sensors  : {ir1} {ir2} {ir3} {ir4}")

        if mq >= 400:
            print("BAD AIR -> FORCE STOP")
            arduino.write(b'S')

        elif dist < 10:
            print("TOO CLOSE -> FORCE STOP")
            arduino.write(b'S')

        elif ir1 == 0 or ir2 == 0:
            print("FRONT BLOCKED -> FORCE STOP")
            arduino.write(b'S')

        else:
            pass

        print("-" * 40)
        time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nStopped by user")
        arduino.write(b'S')
        arduino.close()
        break

    except Exception as e:
        print("Error:", e)
