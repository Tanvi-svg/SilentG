import sys
sys.path.append("/usr/lib/python3/dist-packages")

import time
import cv2
import numpy as np
from picamera2 import Picamera2

# ==========================
# PI CAMERA SETUP
# ==========================
picam2 = Picamera2()

config = picam2.create_preview_configuration(
    main={"format": "RGB888", "size": (640, 480)}
)

picam2.configure(config)
picam2.start()
time.sleep(1)

old_frame = picam2.capture_array()

if old_frame is None:
    print("Could not read Pi Camera")
    exit()

old_gray = cv2.cvtColor(old_frame, cv2.COLOR_RGB2GRAY)

features = cv2.goodFeaturesToTrack(
    old_gray,
    maxCorners=120,
    qualityLevel=0.3,
    minDistance=7,
    blockSize=7
)

# ==========================
# MAP SETUP
# ==========================
map_img = np.zeros((600, 600, 3), dtype=np.uint8)

robot_x = 300
robot_y = 300
last_x = robot_x
last_y = robot_y

print("Pi Camera visual SLAM prototype running")
print("Press Q on the camera window to quit")

while True:
    frame = picam2.capture_array()
    gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)

    if features is None or len(features) < 10:
        features = cv2.goodFeaturesToTrack(
            old_gray,
            maxCorners=120,
            qualityLevel=0.3,
            minDistance=7,
            blockSize=7
        )

    if features is not None:
        new_features, status, error = cv2.calcOpticalFlowPyrLK(
            old_gray,
            gray,
            features,
            None
        )

        if new_features is not None and status is not None:
            good_new = new_features[status == 1]
            good_old = features[status == 1]

            if len(good_new) > 8:
                matrix, inliers = cv2.estimateAffinePartial2D(good_old, good_new)

                if matrix is not None:
                    dx = matrix[0, 2]
                    dy = matrix[1, 2]

                    angle = np.degrees(np.arctan2(matrix[1, 0], matrix[0, 0]))

                    print(
                        "dx:", round(dx, 2),
                        "dy:", round(dy, 2),
                        "angle:", round(angle, 2)
                    )

                    # If camera is mostly rotating, don't draw fake path
                    if abs(angle) > 3:
                        print("Turning detected - path not updated")
                    else:
                        robot_x -= int(dx * 0.25)
                        robot_y -= int(dy * 0.25)

                        robot_x = max(0, min(599, robot_x))
                        robot_y = max(0, min(599, robot_y))

                        cv2.line(
                            map_img,
                            (last_x, last_y),
                            (robot_x, robot_y),
                            (0, 255, 0),
                            2
                        )

                        last_x = robot_x
                        last_y = robot_y

                    for point in good_new:
                        x, y = point.ravel()
                        cv2.circle(frame, (int(x), int(y)), 3, (0, 255, 0), -1)

                    features = good_new.reshape(-1, 1, 2)
                else:
                    features = None
            else:
                features = None

    cv2.circle(map_img, (robot_x, robot_y), 6, (0, 0, 255), -1)

    frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    cv2.putText(
        frame_bgr,
        "Pi Camera Visual SLAM Prototype",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (255, 255, 255),
        2
    )

    cv2.putText(
        map_img,
        "Live Cave Path Map",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (255, 255, 255),
        2
    )

    cv2.imshow("Pi Camera View", frame_bgr)
    cv2.imshow("SLAM Map", map_img)

    old_gray = gray.copy()

    key = cv2.waitKey(30) & 0xFF

    if key == ord("q"):
        break

picam2.stop()
cv2.destroyAllWindows()