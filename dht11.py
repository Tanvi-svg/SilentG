import time
import board
import adafruit_dht

dht = adafruit_dht.DHT11(board.D27, use_pulseio=False)

while True:
    try:
        temperature = dht.temperature
        humidity = dht.humidity

        print(f"Temperature: {temperature} C")
        print(f"Humidity: {humidity} %")
        print("-" * 30)

    except RuntimeError as error:
        print("Read failed:", error.args[0])

    time.sleep(2)
