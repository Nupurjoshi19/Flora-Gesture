from flask import Flask, render_template, Response
import cv2
import time
import numpy as np
import mediapipe as mp
from pathlib import Path

app = Flask(__name__)

cap = cv2.VideoCapture(0)

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)
draw = mp.solutions.drawing_utils

# IMPORTANT: make sure this matches your actual folder name exactly.
ASSET_DIR = Path(__file__).resolve().parent / "assets"

FLOWER_MAP = {
    "pinch": "tulip.png",
    "open_palm": "lily.png",
    "peace": "rose.png",
    "thumbs_up": "sunflower.png"
}

# Sanity check on startup - prints which images are missing
print(f"Looking for assets in: {ASSET_DIR}")
for gesture, filename in FLOWER_MAP.items():
    path = ASSET_DIR / filename
    print(f"  {gesture} -> {path} -> {'FOUND' if path.exists() else 'MISSING'}")

flowers = []
last_gesture_time = 0
last_gesture = None
COOLDOWN = 0.8

def detect_gesture(hand_landmarks):
    thumb_tip = hand_landmarks.landmark[4]
    index_tip = hand_landmarks.landmark[8]
    middle_tip = hand_landmarks.landmark[12]
    ring_tip = hand_landmarks.landmark[16]
    pinky_tip = hand_landmarks.landmark[20]

    index_pip = hand_landmarks.landmark[6]
    middle_pip = hand_landmarks.landmark[10]
    ring_pip = hand_landmarks.landmark[14]
    pinky_pip = hand_landmarks.landmark[18]
    wrist = hand_landmarks.landmark[0]

    pinch_dist = ((thumb_tip.x - index_tip.x) ** 2 + (thumb_tip.y - index_tip.y) ** 2) ** 0.5

    fingers_up = 0
    if index_tip.y < index_pip.y: fingers_up += 1
    if middle_tip.y < middle_pip.y: fingers_up += 1
    if ring_tip.y < ring_pip.y: fingers_up += 1
    if pinky_tip.y < pinky_pip.y: fingers_up += 1

    thumb_up = thumb_tip.x < wrist.x if hand_landmarks.landmark[17].x < wrist.x else thumb_tip.x > wrist.x

    if pinch_dist < 0.05:
        return "pinch"
    if fingers_up == 4:
        return "open_palm"
    if fingers_up == 2 and index_tip.y < index_pip.y and middle_tip.y < middle_pip.y:
        return "peace"
    if thumb_up and fingers_up == 0:
        return "thumbs_up"

    return None

def overlay_png(frame, png_path, x, y, scale=1.0, alpha=1.0):
    if not png_path.exists():
        print(f"WARNING: missing asset {png_path}")
        return frame

    img = cv2.imread(str(png_path), cv2.IMREAD_UNCHANGED)
    if img is None:
        print(f"WARNING: failed to read {png_path}")
        return frame

    if img.shape[2] == 3:
        b, g, r = cv2.split(img)
        a = np.ones((img.shape[0], img.shape[1]), dtype=np.uint8) * 255
        img = cv2.merge((b, g, r, a))

    h, w = img.shape[:2]
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)

    h, w = img.shape[:2]
    x1 = x - w // 2
    y1 = y - h // 2
    x2 = x1 + w
    y2 = y1 + h

    fh, fw = frame.shape[:2]
    if x2 < 0 or y2 < 0 or x1 >= fw or y1 >= fh:
        return frame

    sx1 = max(0, -x1)
    sy1 = max(0, -y1)
    dx1 = max(0, x1)
    dy1 = max(0, y1)
    dx2 = min(fw, x2)
    dy2 = min(fh, y2)

    sw = dx2 - dx1
    sh = dy2 - dy1
    if sw <= 0 or sh <= 0:
        return frame

    roi = frame[dy1:dy2, dx1:dx2]
    img_crop = img[sy1:sy1+sh, sx1:sx1+sw]

    overlay = img_crop[:, :, :3]
    mask = (img_crop[:, :, 3].astype(float) / 255.0) * alpha
    inv_mask = 1.0 - mask

    for c in range(3):
        roi[:, :, c] = (mask * overlay[:, :, c] + inv_mask * roi[:, :, c]).astype(np.uint8)

    frame[dy1:dy2, dx1:dx2] = roi
    return frame

def draw_bloom(frame, flower):
    elapsed = time.time() - flower["start"]
    duration = flower["duration"]
    progress = min(1.0, elapsed / duration)

    ease = progress * progress * (3 - 2 * progress)
    scale = 0.18 + 0.95 * ease
    alpha = 0.12 + 0.88 * ease

    x = flower["x"]
    y = flower["y"]
    png = ASSET_DIR / flower["file"]

    shadow_shift = int(16 * ease)
    frame = overlay_png(frame, png, x + shadow_shift, y + shadow_shift, scale=scale * 1.02, alpha=0.18 * alpha)
    frame = overlay_png(frame, png, x, y, scale=scale, alpha=alpha)

    return frame, progress

def generate_frames():
    global flowers, last_gesture_time, last_gesture

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                gesture = detect_gesture(hand_landmarks)
                now = time.time()

                # Only trigger when gesture is newly formed (not held continuously)
                if gesture and gesture != last_gesture and (now - last_gesture_time) > COOLDOWN:
                    print(f"Gesture detected: {gesture}")
                    x = int(hand_landmarks.landmark[8].x * frame.shape[1])
                    y = int(hand_landmarks.landmark[8].y * frame.shape[0])
                    flowers.append({
                        "x": x,
                        "y": y,
                        "file": FLOWER_MAP[gesture],
                        "start": now,
                        "duration": 1.8
                    })
                    last_gesture_time = now

                last_gesture = gesture
        else:
            last_gesture = None

        for flower in flowers[:]:
            frame, progress = draw_bloom(frame, flower)
            if progress >= 1.0:
                flowers.remove(flower)

        cv2.putText(
            frame,
            "Pinch=Tulip | OpenPalm=Lily | Peace=Rose | ThumbsUp=Sunflower",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        ok, buffer = cv2.imencode(".jpg", frame)
        if not ok:
            continue

        frame_bytes = buffer.tobytes()
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(), mimetype="multipart/x-mixed-replace; boundary=frame")

if __name__ == "__main__":
    app.run(debug=True)