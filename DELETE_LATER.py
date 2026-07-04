import time
import serial
from datetime import datetime
import board
import adafruit_dht

# ==========================
# SETTINGS
# ==========================
ARDUINO_PORT = "/dev/ttyACM0"
BAUD = 9600

LOG_FILE = "/home/tanvi/SilentGuardian/environment_log.txt"

DHT_PIN = board.D27
dht = adafruit_dht.DHT11(DHT_PIN, use_pulseio=False)

arduino = serial.Serial(ARDUINO_PORT, BAUD, timeout=1)
time.sleep(2)

latest_data = {
    "CO2": 0,
    "MQRAW": 0,
    "IR1": 1,
    "IR2": 1,
    "IR3": 1,
    "IR4": 1,
    "DIST": 999,
    "HUM": 0,
    "TEMP": 0
}

last_environment_check = 0
environment_interval = 5


def send_command(command):
    arduino.write((command + "\n").encode("utf-8"))
    print("Sent command:", command)


def parse_arduino_line(line):
    parts = line.split(";")

    for part in parts:
        if ":" in part:
            key, value = part.split(":", 1)
            key = key.strip()
            value = value.strip()

            if key in ["CO2", "MQRAW", "IR1", "IR2", "IR3", "IR4"]:
                latest_data[key] = int(float(value))

            if key == "DIST":
                latest_data[key] = float(value)


def read_environment():
    try:
        humidity = dht.humidity
        temperature = dht.temperature

        if humidity is not None:
            latest_data["HUM"] = humidity

        if temperature is not None:
            latest_data["TEMP"] = temperature

    except RuntimeError as error:
        print("DHT11 read failed:", error.args[0])


def moveArmInspection():
    print("Arm moving to inspection position")
    print("Arm scanning environment")
    print("Arm returning home")


def moveArmAlert():
    print("Arm moving to alert position")
    print("Arm transmitting emergency report")
    print("Alert transmission complete")


def send_alert(message):
    print("ALERT SENT TO SCIENTISTS")
    print(message)


def log_environment(status):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    line = (
        f"{timestamp}, "
        f"CO2:{latest_data['CO2']} ppm, "
        f"Humidity:{latest_data['HUM']} %, "
        f"Temperature:{latest_data['TEMP']} C, "
        f"Status:{status}\n"
    )

    with open(LOG_FILE, "a") as file:
        file.write(line)


def print_readings():
    print("CO2:", latest_data["CO2"], "ppm")
    print("Humidity:", latest_data["HUM"], "%")
    print("Temperature:", latest_data["TEMP"], "C")
    print("Distance:", latest_data["DIST"], "cm")
    print("IR:", latest_data["IR1"], latest_data["IR2"], latest_data["IR3"], latest_data["IR4"])
    print("-" * 40)


def check_CO2():
    co2 = latest_data["CO2"]

    if co2 > 3000:
        print("CRITICAL CO2 LEVEL DETECTED")
        print("Potential limestone corrosion risk")
        print("Potential pigment degradation risk")
        print("ALERT SENT TO SCIENTISTS")
        print("CO2 value:", latest_data["CO2"], "ppm")
        print("Humidity value:", latest_data["HUM"], "%")
        print("Temperature value:", latest_data["TEMP"], "C")
        print("Timestamp:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

        moveArmAlert()
        send_alert("Critical CO2 level detected")
        log_environment("CRITICAL_CO2")
        return "CRITICAL"

    elif 2400 <= co2 <= 3000:
        print("WARNING: Elevated CO2 detected")
        print("Cave paintings may be at risk")

        moveArmInspection()
        log_environment("WARNING_CO2")
        return "WARNING"

    return "SAFE"


def check_humidity():
    hum = latest_data["HUM"]

    if hum > 70:
        print("HIGH HUMIDITY ALERT")
        print("Possible fungal growth risk")
        print("Possible condensation risk")

        moveArmInspection()
        send_alert("High humidity alert")
        log_environment("CRITICAL_HUMIDITY")
        return "CRITICAL"

    elif hum < 40:
        print("LOW HUMIDITY ALERT")
        print("Risk of paint drying and flaking")

        moveArmInspection()
        send_alert("Low humidity alert")
        log_environment("LOW_HUMIDITY_WARNING")
        return "WARNING"

    elif 60 < hum <= 70:
        print("Humidity warning: humidity is above ideal range")
        log_environment("WARNING_HUMIDITY")
        return "WARNING"

    return "SAFE"


def check_temperature():
    temp = latest_data["TEMP"]

    if temp > 25:
        print("TEMPERATURE ALERT")
        print("Environmental instability detected")

        moveArmInspection()
        send_alert("Temperature critical alert")
        log_environment("CRITICAL_TEMPERATURE")
        return "CRITICAL"

    elif 14 < temp <= 25:
        print("Temperature warning: above ideal cave range")
        log_environment("WARNING_TEMPERATURE")
        return "WARNING"

    return "SAFE"


def handle_obstacle_avoidance():
    dist = latest_data["DIST"]
    ir1 = latest_data["IR1"]
    ir2 = latest_data["IR2"]
    ir3 = latest_data["IR3"]
    ir4 = latest_data["IR4"]

    if dist < 20 or ir1 == 0 or ir2 == 0:
        print("Obstacle detected ahead")
        send_command("STOP")
        time.sleep(0.5)

        print("Trying left turn")
        send_command("LEFT")
        time.sleep(1)

        if latest_data["DIST"] < 20:
            print("Still blocked, turning right")
            send_command("RIGHT")
            time.sleep(1)

        send_command("FORWARD")
        return "OBSTACLE_AVOIDANCE"

    if ir3 == 0:
        print("Left side obstacle detected")
        send_command("RIGHT")
        time.sleep(1)
        send_command("FORWARD")
        return "LEFT_OBSTACLE"

    if ir4 == 0:
        print("Right side obstacle detected")
        send_command("LEFT")
        time.sleep(1)
        send_command("FORWARD")
        return "RIGHT_OBSTACLE"

    send_command("FORWARD")
    return "NORMAL_PATROL"


def main():
    global last_environment_check

    print("SilentGuardian system started")
    send_command("STOP")
    time.sleep(1)

    while True:
        try:
            if arduino.in_waiting:
                line = arduino.readline().decode("utf-8", errors="ignore").strip()

                if line:
                    if ";" in line:
                        parse_arduino_line(line)
                    else:
                        print("Arduino:", line)

            now = time.time()

            if now - last_environment_check >= environment_interval:
                read_environment()
                print_readings()

                co2_status = check_CO2()

                if co2_status == "CRITICAL":
                    send_command("STOP")

                    while latest_data["CO2"] > 2400:
                        print("Waiting for CO2 to return to safe range...")
                        time.sleep(5)

                        if arduino.in_waiting:
                            line = arduino.readline().decode("utf-8", errors="ignore").strip()
                            if ";" in line:
                                parse_arduino_line(line)

                        read_environment()
                        print_readings()

                    print("CO2 returned to safe range. Resuming patrol.")
                    send_command("FORWARD")

                else:
                    humidity_status = check_humidity()

                    if humidity_status == "CRITICAL":
                        send_command("STOP")

                    else:
                        temperature_status = check_temperature()

                        if temperature_status == "CRITICAL":
                            send_command("STOP")

                        else:
                            status = handle_obstacle_avoidance()
                            log_environment(status)

                last_environment_check = now

            time.sleep(0.1)

        except KeyboardInterrupt:
            print("Stopping SilentGuardian")
            send_command("STOP")
            break


main()