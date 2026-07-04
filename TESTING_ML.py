import sys
sys.path.append("/usr/lib/python3/dist-packages")

from picamera2 import Picamera2
import cv2
import numpy as np
import tensorflow as tf
from keras.layers import TFSMLayer
import time

# -----------------------------
# Load AI Model
# -----------------------------
model = TFSMLayer(
    "/home/tanvi/SilentGuardian/model.savedmodel",
    call_endpoint="serving_default"
)

CLASS_NAMES = [
    "Moss",            # Class 1
    "Crack",           # Class 2
    "Cave_Painting",   # Class 3
    "Nothing"          # Class 4
]

# -----------------------------
# Camera Setup
# -----------------------------
picam2 = Picamera2()

config = picam2.create_preview_configuration(
    main={"size": (640, 480), "format": "RGB888"}
)

picam2.configure(config)
picam2.start()

time.sleep(2)

print("Camera Started!")

# -----------------------------
# Main Loop
# -----------------------------
while True:

    # Capture frame
    frame = picam2.capture_array()

    # Resize for AI model
    img = cv2.resize(frame, (224, 224))

    # Normalize
    img = img.astype(np.float32)
    img = (img / 127.5) - 1

    img = np.expand_dims(img, axis=0)

    # Run inference
    output = model(img)

    # Get prediction
    prediction = output["sequential_7"].numpy()

    index = np.argmax(prediction)
    confidence = float(prediction[0][index])

    label = CLASS_NAMES[index]

    # Print to terminal
    print(f"{label} : {confidence*100:.2f}%")

    # Draw on image
    cv2.putText(
        frame,
        f"{label}",
        (20, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0,255,0),
        2
    )

    cv2.putText(
        frame,
        f"{confidence*100:.1f}%",
        (20,75),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255,255,0),
        2
    )

    # Display
    cv2.imshow("Cavex AI", frame)

    key = cv2.waitKey(1)

    if key == ord('q'):
        break

cv2.destroyAllWindows()
picam2.stop()
