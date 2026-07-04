import sys
sys.path.append("/usr/lib/python3/dist-packages")

import cv2
import numpy as np
import time
from picamera2 import Picamera2

red_file = "/home/tanvi/SilentGuardian/painting_red.jpg"
green_file = "/home/tanvi/SilentGuardian/moss_green.jpg"

camera = Picamera2()
camera_config = camera.create_preview_configuration(
    main={"format": "RGB888", "size": (640, 480)}
)
camera.configure(camera_config)
camera.start()
time.sleep(1)

last_red_time = 0
last_green_time = 0
cooldown = 5

print("camera started")
print("red = cave painting")
print("green = moss")
print("press q to stop")

while True:
    frame = camera.capture_array()

    # for your camera, keep display normal by not converting it
    img = frame.copy()

    # use HSV for detecting colors
    # if colors look wrong, this is usually the line that matters
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # red range
    red_low1 = np.array([0, 80, 60])
    red_high1 = np.array([10, 255, 255])

    red_low2 = np.array([170, 80, 60])
    red_high2 = np.array([180, 255, 255])

    red_mask1 = cv2.inRange(hsv, red_low1, red_high1)
    red_mask2 = cv2.inRange(hsv, red_low2, red_high2)
    red_mask = red_mask1 + red_mask2

    # green range
    green_low = np.array([35, 60, 40])
    green_high = np.array([90, 255, 255])
    green_mask = cv2.inRange(hsv, green_low, green_high)

    red_contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    green_contours, _ = cv2.findContours(green_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    red_found = False
    green_found = False

    for c in red_contours:
        area = cv2.contourArea(c)

        if area > 1200:
            red_found = True
            x, y, w, h = cv2.boundingRect(c)
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 0, 255), 2)
            cv2.putText(img, "painting", (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    for c in green_contours:
        area = cv2.contourArea(c)

        if area > 1200:
            green_found = True
            x, y, w, h = cv2.boundingRect(c)
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(img, "moss", (x, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    now = time.time()

    if red_found and now - last_red_time > cooldown:
        cv2.imwrite(red_file, img)
        print("red painting found, saved picture")
        last_red_time = now

    if green_found and now - last_green_time > cooldown:
        cv2.imwrite(green_file, img)
        print("green moss found, saved picture")
        last_green_time = now

    cv2.imshow("camera", img)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.stop()
cv2.destroyAllWindows()