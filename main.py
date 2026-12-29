import os
import time
from datetime import datetime

import cv2
import mediapipe as mp
import numpy as np
import serial
from twilio.rest import Client


# ================= WHATSAPP =================
ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "sid")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "token")
FROM_WHATSAPP = os.getenv("TWILIO_FROM_WHATSAPP", "whatsapp:+14155238886")
TO_WHATSAPP = os.getenv("TWILIO_TO_WHATSAPP", "whatsapp:+91XXXXXXXXXX")

client = (
    Client(ACCOUNT_SID, AUTH_TOKEN)
    if ACCOUNT_SID != "sid" and AUTH_TOKEN != "token"
    else None
)


def send_whatsapp_alert(reason):
    if client is None:
        print(f"WhatsApp skipped (set TWILIO_ACCOUNT_SID/TWILIO_AUTH_TOKEN): {reason}")
        return
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = f"""
🚨 DRIVER SAFETY ALERT

Reason: {reason}
Time: {timestamp}
Status: Unsafe driver behavior detected
"""
        client.messages.create(
            body=message,
            from_=FROM_WHATSAPP,
            to=TO_WHATSAPP
        )
        print("WhatsApp alert sent")
    except Exception as e:
        print("WhatsApp error:", e)


# ================= SERIAL =================
SERIAL_PORT = os.getenv("SERIAL_PORT", "COM4")
BAUD_RATE = 9600

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE)
    time.sleep(2)
except serial.SerialException as e:
    ser = None
    print(f"Serial warning ({SERIAL_PORT}): {e}. Running without ESP32 hardware.")


# ================= MEDIAPIPE =================
mp_face_mesh = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils
mp_styles = mp.solutions.drawing_styles

face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)


# ================= CAMERA =================
cap = cv2.VideoCapture(0)


# ================= LANDMARKS =================
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]


# ================= SETTINGS =================
EAR_THRESHOLD = 0.25
DROWSY_FRAMES = 15
ALERT_COOLDOWN = 10

frame_count = 0
hardware_on = False
blink_count = 0
last_blink = False
prev_time = time.time()
scan_y = 0
last_alert_time = 0


# ================= FUNCTIONS =================
def eye_aspect_ratio(eye):
    A = np.linalg.norm(np.array(eye[1]) - np.array(eye[5]))
    B = np.linalg.norm(np.array(eye[2]) - np.array(eye[4]))
    C = np.linalg.norm(np.array(eye[0]) - np.array(eye[3]))

    if C == 0:
        return 0

    return (A + B) / (2.0 * C)


def draw_glass_panel(frame, x, y, w, h):
    overlay = frame.copy()
    cv2.rectangle(overlay, (x, y), (x + w, y + h), (30, 30, 30), -1)
    cv2.addWeighted(overlay, 0.45, frame, 0.55, 0, frame)


def draw_scan_bar(frame, pos):
    cv2.line(frame, (0, pos), (frame.shape[1], pos), (255, 255, 255), 1)


# ================= MAIN LOOP =================
print("ADAS Cinematic HUD + WhatsApp Started")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w = frame.shape[:2]

    current_time = time.time()
    fps = int(1 / max(current_time - prev_time, 1e-6))
    prev_time = current_time

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb)

    ai_status = "SAFE"
    attention = "YES"
    eye_open_percent = 100
    pitch = 0
    yaw = 0
    alert_reason = None

    if results.multi_face_landmarks:
        for face_landmarks in results.multi_face_landmarks:
            mp_drawing.draw_landmarks(
                image=frame,
                landmark_list=face_landmarks,
                connections=mp_face_mesh.FACEMESH_TESSELATION,
                landmark_drawing_spec=None,
                connection_drawing_spec=mp_styles.get_default_face_mesh_tesselation_style()
            )

            left_eye = []
            right_eye = []
            xs = []
            ys = []

            for lm in face_landmarks.landmark:
                x = int(lm.x * w)
                y = int(lm.y * h)
                xs.append(x)
                ys.append(y)

            x_min = min(xs)
            x_max = max(xs)
            y_min = min(ys)
            y_max = max(ys)

            cv2.rectangle(
                frame,
                (x_min - 20, y_min - 20),
                (x_max + 20, y_max + 20),
                (255, 255, 255),
                1
            )

            for idx in LEFT_EYE:
                x = int(face_landmarks.landmark[idx].x * w)
                y = int(face_landmarks.landmark[idx].y * h)
                left_eye.append((x, y))

            for idx in RIGHT_EYE:
                x = int(face_landmarks.landmark[idx].x * w)
                y = int(face_landmarks.landmark[idx].y * h)
                right_eye.append((x, y))

            left_EAR = eye_aspect_ratio(left_eye)
            right_EAR = eye_aspect_ratio(right_eye)
            EAR = (left_EAR + right_EAR) / 2.0

            eye_open_percent = int(min(EAR / 0.35, 1.0) * 100)

            if EAR < EAR_THRESHOLD:
                if not last_blink:
                    blink_count += 1
                    last_blink = True
            else:
                last_blink = False

            nose = face_landmarks.landmark[1]
            pitch = int((nose.y - 0.5) * 120)
            yaw = int((nose.x - 0.5) * 120)

            if EAR < EAR_THRESHOLD:
                frame_count += 1
            else:
                frame_count = 0

            if frame_count > DROWSY_FRAMES:
                ai_status = "DROWSY"
                attention = "NO"
                alert_reason = "DROWSINESS DETECTED"
            elif pitch > 15 or pitch < -15:
                ai_status = "LOOK DOWN/UP"
                attention = "NO"
                alert_reason = "DRIVER DISTRACTION (HEAD)"
            elif yaw > 20 or yaw < -20:
                ai_status = "LOOK AWAY"
                attention = "NO"
                alert_reason = "DRIVER LOOKING AWAY"
            else:
                ai_status = "SAFE"
                attention = "YES"
    else:
        ai_status = "NO FACE"
        attention = "NO"
        alert_reason = "NO DRIVER FACE DETECTED"

    # ================= ESP32 =================
    if attention == "NO":
        if not hardware_on:
            if ser is not None:
                ser.write(b'1')
            hardware_on = True
    else:
        if hardware_on:
            if ser is not None:
                ser.write(b'0')
            hardware_on = False

    # ================= WHATSAPP =================
    if attention == "NO":
        if time.time() - last_alert_time > ALERT_COOLDOWN:
            send_whatsapp_alert(alert_reason)
            last_alert_time = time.time()

    # ================= UI =================
    draw_glass_panel(frame, w - 340, 20, 310, 320)

    cv2.putText(
        frame,
        "DRIVER STATUS",
        (w - 300, 60),
        cv2.FONT_HERSHEY_DUPLEX,
        0.8,
        (255, 255, 255),
        2
    )

    info = [
        f"Driver ID    : USER_01",
        f"Eye Openness : {eye_open_percent}%",
        f"Blink Count  : {blink_count}",
        f"Pitch        : {pitch} deg",
        f"Yaw          : {yaw} deg",
        f"Attention    : {attention}",
        f"Drowsiness   : {ai_status}",
        f"FPS          : {fps}"
    ]

    y_offset = 100
    for line in info:
        color = (255, 255, 255)
        if "DROWSY" in line:
            color = (0, 0, 255)
        elif "LOOK" in line:
            color = (0, 165, 255)
        elif "NO" in line:
            color = (0, 0, 255)

        cv2.putText(
            frame,
            line,
            (w - 310, y_offset),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            1
        )
        y_offset += 30

    draw_scan_bar(frame, scan_y)
    scan_y += 3
    if scan_y > h:
        scan_y = 0

    if attention == "NO":
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (0, h - 90),
            (w, h),
            (0, 0, 255),
            -1
        )
        cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)

        cv2.putText(
            frame,
            f"WARNING : {ai_status}",
            (80, h - 35),
            cv2.FONT_HERSHEY_DUPLEX,
            1,
            (255, 255, 255),
            2
        )

    cv2.imshow("AUTONOMOUS DRIVER SAFETY HUD", frame)

    if cv2.waitKey(1) == 27:
        break


# ================= CLEANUP =================
if ser is not None:
    ser.write(b'0')
    ser.close()
cap.release()
cv2.destroyAllWindows()
