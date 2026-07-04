import sys
sys.path.append("/usr/lib/python3/dist-packages")

import time
import math
import cv2
import numpy as np
from picamera2 import Picamera2

# ==========================
# SETTINGS
# ==========================
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

MAP_SIZE = 800
MAP_CENTER = MAP_SIZE // 2

ORB_FEATURES = 800
MIN_MATCHES = 40
GOOD_MATCH_PERCENT = 0.35

POSE_SCALE = 4.0
SMOOTHING = 0.85

SAVE_PATH = "/home/tanvi/SilentGuardian/final_cave_map.png"

# Approximate camera matrix for 640x480 Pi Camera
K = np.array([
    [520, 0, FRAME_WIDTH / 2],
    [0, 520, FRAME_HEIGHT / 2],
    [0, 0, 1]
], dtype=np.float64)

# ==========================
# CAMERA
# ==========================
def setup_camera():
    picam2 = Picamera2()

    config = picam2.create_preview_configuration(
        main={"format": "RGB888", "size": (FRAME_WIDTH, FRAME_HEIGHT)}
    )

    picam2.configure(config)

    try:
        picam2.set_controls({
            "AeEnable": True,
            "AwbEnable": True,
            "NoiseReductionMode": 1
        })
    except Exception:
        pass

    picam2.start()
    time.sleep(1)
    return picam2


def capture_frame(picam2):
    return picam2.capture_array()


# ==========================
# IMAGE PREPROCESSING
# ==========================
def preprocess(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.5,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)
    enhanced = cv2.GaussianBlur(enhanced, (3, 3), 0)

    return enhanced


# ==========================
# ORB FEATURES
# ==========================
def create_orb():
    return cv2.ORB_create(
        nfeatures=ORB_FEATURES,
        scaleFactor=1.2,
        nlevels=8,
        edgeThreshold=15,
        patchSize=31,
        fastThreshold=12
    )


def extract_orb(orb, gray):
    keypoints, descriptors = orb.detectAndCompute(gray, None)
    return keypoints, descriptors


# ==========================
# FEATURE MATCHING
# ==========================
def match_features(desc1, desc2):
    if desc1 is None or desc2 is None:
        return []

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = matcher.match(desc1, desc2)

    matches = sorted(matches, key=lambda m: m.distance)

    keep = int(len(matches) * GOOD_MATCH_PERCENT)
    keep = max(keep, MIN_MATCHES)

    return matches[:keep]


# ==========================
# POSE ESTIMATION
# ==========================
def estimate_pose(kp1, kp2, matches):
    if len(matches) < MIN_MATCHES:
        return None, None, 0

    pts1 = np.float32([kp1[m.queryIdx].pt for m in matches])
    pts2 = np.float32([kp2[m.trainIdx].pt for m in matches])

    E, mask = cv2.findEssentialMat(
        pts1,
        pts2,
        K,
        method=cv2.RANSAC,
        prob=0.999,
        threshold=1.5
    )

    if E is None:
        return None, None, 0

    _, R, t, pose_mask = cv2.recoverPose(E, pts1, pts2, K)

    inliers = int(np.sum(pose_mask > 0)) if pose_mask is not None else 0

    return R, t, inliers


# ==========================
# TRAJECTORY UPDATE
# ==========================
def yaw_from_rotation(R):
    return math.atan2(R[1, 0], R[0, 0])


def update_trajectory(robot, R, t, inliers):
    x, y, heading, smooth_dx, smooth_dy = robot

    if R is None or t is None or inliers < MIN_MATCHES:
        return robot

    yaw = yaw_from_rotation(R)
    heading += yaw * 0.25

    forward = float(t[2][0])
    side = float(t[0][0])

    dx = (math.sin(heading) * forward + math.cos(heading) * side) * POSE_SCALE
    dy = (math.cos(heading) * forward - math.sin(heading) * side) * POSE_SCALE

    smooth_dx = SMOOTHING * smooth_dx + (1 - SMOOTHING) * dx
    smooth_dy = SMOOTHING * smooth_dy + (1 - SMOOTHING) * dy

    if abs(smooth_dx) > 20 or abs(smooth_dy) > 20:
        return robot

    x += smooth_dx
    y -= smooth_dy

    x = max(10, min(MAP_SIZE - 10, x))
    y = max(10, min(MAP_SIZE - 10, y))

    return [x, y, heading, smooth_dx, smooth_dy]


# ==========================
# ULTRASONIC WALL SIMULATION
# ==========================
def simulate_ultrasonic_scan(frame_count):
    angle = -70 + (frame_count % 140)

    fake_distance = 120 + 40 * math.sin(frame_count * 0.05)
    fake_distance += np.random.normal(0, 3)

    return angle, max(30, min(220, fake_distance))


def plot_ultrasonic_point(map_img, robot, servo_angle, distance):
    x, y, heading, _, _ = robot

    theta = heading + math.radians(servo_angle)

    r = distance * 0.6

    wall_x = int(x + r * math.sin(theta))
    wall_y = int(y - r * math.cos(theta))

    if 0 <= wall_x < MAP_SIZE and 0 <= wall_y < MAP_SIZE:
        cv2.circle(map_img, (wall_x, wall_y), 2, (255, 255, 255), -1)


# ==========================
# VISUALIZATION
# ==========================
def draw_camera_view(frame, keypoints, matches, kp_prev, kp_curr, inliers):
    display = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    if keypoints is not None:
        display = cv2.drawKeypoints(
            display,
            keypoints,
            None,
            color=(0, 255, 0),
            flags=cv2.DrawMatchesFlags_DRAW_RICH_KEYPOINTS
        )

    if matches and kp_prev and kp_curr:
        for m in matches[:40]:
            x1, y1 = kp_prev[m.queryIdx].pt
            x2, y2 = kp_curr[m.trainIdx].pt
            cv2.line(display, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 1)

    cv2.putText(display, "ORB Visual SLAM Prototype", (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    cv2.putText(display, f"Matches: {len(matches)}  Inliers: {inliers}", (15, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    return display


def draw_map(map_img, robot, last_pos):
    x, y, heading, _, _ = robot

    current = (int(x), int(y))

    cv2.line(map_img, last_pos, current, (0, 255, 0), 2)
    cv2.circle(map_img, current, 6, (0, 0, 255), -1)

    arrow_x = int(x + 20 * math.sin(heading))
    arrow_y = int(y - 20 * math.cos(heading))
    cv2.line(map_img, current, (arrow_x, arrow_y), (0, 0, 255), 2)

    overlay = map_img.copy()

    cv2.putText(overlay, "Live Cave SLAM Map", (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    cv2.putText(overlay, "Green: trajectory  White: ultrasonic wall points", (20, 65),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    return overlay, current


# ==========================
# MAIN
# ==========================
def main():
    picam2 = setup_camera()
    orb = create_orb()

    map_img = np.zeros((MAP_SIZE, MAP_SIZE, 3), dtype=np.uint8)

    robot = [MAP_CENTER, MAP_CENTER, 0.0, 0.0, 0.0]
    last_map_pos = (MAP_CENTER, MAP_CENTER)

    prev_frame = capture_frame(picam2)
    prev_gray = preprocess(prev_frame)
    prev_kp, prev_desc = extract_orb(orb, prev_gray)

    frame_count = 0

    print("Lightweight ORB SLAM running")
    print("Press Q to quit")

    try:
        while True:
            frame = capture_frame(picam2)
            gray = preprocess(frame)

            curr_kp, curr_desc = extract_orb(orb, gray)
            matches = match_features(prev_desc, curr_desc)

            R, t, inliers = estimate_pose(prev_kp, curr_kp, matches)
            robot = update_trajectory(robot, R, t, inliers)

            servo_angle, distance = simulate_ultrasonic_scan(frame_count)
            plot_ultrasonic_point(map_img, robot, servo_angle, distance)

            camera_view = draw_camera_view(
                frame,
                curr_kp,
                matches,
                prev_kp,
                curr_kp,
                inliers
            )

            map_view, last_map_pos = draw_map(map_img, robot, last_map_pos)

            cv2.imshow("Camera ORB Tracking", camera_view)
            cv2.imshow("Top Down SLAM Map", map_view)

            prev_gray = gray
            prev_kp = curr_kp
            prev_desc = curr_desc

            frame_count += 1

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

    finally:
        cv2.imwrite(SAVE_PATH, map_img)
        print("Saved map to:", SAVE_PATH)

        picam2.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()