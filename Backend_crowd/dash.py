from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

import cv2
import numpy as np
import pandas as pd
import joblib
from collections import deque
from ultralytics import YOLO
from tensorflow.keras.models import load_model
import time
import smtplib
from email.mime.text import MIMEText

# =========================
# APP
# =========================
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# LOAD MODELS
# =========================
people_model = YOLO("best.pt")
lstm_model = load_model("lstm_model.h5", compile=False)
panic_model = load_model("panic_model.h5", compile=False)
scaler = joblib.load("scaler.pkl")

print("✅ Models Loaded")

# =========================
# CAMERA URL
# =========================
URL = "http://192.0.0.4:8080/video"


def create_camera():
    cap = cv2.VideoCapture(URL)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
    time.sleep(1)
    return cap


cap = create_camera()

if not cap.isOpened():
    print("⚠ Switching to webcam")
    cap = cv2.VideoCapture(0)

# =========================
# GLOBALS
# =========================
seq_len = 10
panic_len = 20

feature_seq = deque(maxlen=seq_len)
frame_buffer = deque(maxlen=panic_len)

latest_people = 0
latest_forecast = 0
latest_panic = 0
latest_alert = "NORMAL"

frame_count = 0
SKIP = 2

alpha = 0.7
smooth_people = 0
smooth_panic = 0

# Lower for testing
PANIC_THRESHOLD = 0.2

EMAIL_SENT = False

# =========================
# EMAIL CONFIG
# =========================
SENDER_EMAIL = "msdarshan249@gmail.com"

# PUT YOUR GOOGLE APP PASSWORD HERE
APP_PASSWORD = ""

RECEIVER_EMAIL = "msdarshan249@gmail.com"


# =========================
# EMAIL FUNCTION
# =========================
def send_email(score, people):
    subject = "🚨 CrowdGuard HIGH RISK ALERT"

    body = f"""
HIGH PANIC DETECTED!

Crowd Risk Status: HIGH RISK

People Count: {people}
Panic Score: {score:.2f}

Immediate action required.

CrowdGuard AI Security System
"""

    msg = MIMEText(body)

    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()

        server.login(
            SENDER_EMAIL,
            APP_PASSWORD
        )

        server.sendmail(
            SENDER_EMAIL,
            RECEIVER_EMAIL,
            msg.as_string()
        )

        server.quit()

        print("✅ ALERT EMAIL SENT")

    except Exception as e:
        print("❌ Email Error:", e)


# =========================
# SAFE CAMERA READ
# =========================
def safe_read():
    global cap

    try:
        ret, frame = cap.read()

        if not ret or frame is None:
            raise Exception("Frame error")

        return frame

    except:
        print("🔄 Reconnecting camera...")

        cap.release()
        cap = create_camera()

        return None


# =========================
# VIDEO STREAM
# =========================
def generate_frames():
    global latest_people
    global latest_forecast
    global latest_panic
    global latest_alert
    global smooth_people
    global smooth_panic
    global frame_count
    global EMAIL_SENT

    prev = 0

    while True:

        frame = safe_read()

        if frame is None:
            continue

        frame_count += 1

        if frame_count % SKIP != 0:
            continue

        # =====================
        # YOLO PEOPLE COUNT
        # =====================
        results = people_model(frame)

        count = 0

        if results and len(results) > 0:
            for box in results[0].boxes:
                if int(box.cls[0]) == 0:
                    count += 1

        # =====================
        # SMOOTH PEOPLE
        # =====================
        smooth_people = int(
            alpha * smooth_people +
            (1 - alpha) * count
        )

        latest_people = smooth_people

        # =====================
        # FEATURE ENGINEERING
        # =====================
        growth = count - prev
        entry = max(growth, 0)
        exit = abs(min(growth, 0))
        net = entry - exit
        density = count / 100

        prev = count

        features = [[
            count,
            growth,
            entry,
            exit,
            net,
            density
        ]]

        scaled = scaler.transform(
            pd.DataFrame(
                features,
                columns=[
                    "people_count",
                    "growth_rate",
                    "entry_count",
                    "exit_count",
                    "net_flow",
                    "density"
                ]
            )
        )

        feature_seq.append(scaled[0])

        # =====================
        # LSTM FORECAST
        # =====================
        forecast = 0

        if len(feature_seq) == seq_len:
            inp = np.expand_dims(
                np.array(feature_seq),
                axis=0
            )

            forecast = float(
                lstm_model.predict(
                    inp,
                    verbose=0
                )[0][0]
            )

        latest_forecast = forecast

        # =====================
        # PANIC MODEL
        # =====================
        resized = cv2.resize(
            frame,
            (96, 96)
        ) / 255.0

        frame_buffer.append(resized)

        panic = 0

        if len(frame_buffer) == panic_len:
            inp = np.expand_dims(
                np.array(frame_buffer),
                axis=0
            )

            panic = float(
                panic_model.predict(
                    inp,
                    verbose=0
                )[0][0]
            )

        smooth_panic = (
            alpha * smooth_panic
            + (1 - alpha) * panic
        )

        smooth_panic = float(
            np.clip(
                smooth_panic,
                0,
                1
            )
        )

        latest_panic = smooth_panic

        # =====================
        # ALERT SYSTEM
        # =====================
        if latest_panic > PANIC_THRESHOLD:
            latest_alert = "HIGH PANIC"

            if not EMAIL_SENT:
                send_email(
                    latest_panic,
                    latest_people
                )

                EMAIL_SENT = True

        else:
            latest_alert = "NORMAL"
            EMAIL_SENT = False

        # =====================
        # DRAW FRAME
        # =====================
        if results and len(results) > 0:
            frame = results[0].plot()

        cv2.putText(
            frame,
            f"People: {latest_people}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"Panic: {latest_panic:.2f}",
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

        cv2.putText(
            frame,
            latest_alert,
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            3
        )

        ret, buffer = cv2.imencode(".jpg", frame)

        if not ret:
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )


# =========================
# ROUTES
# =========================
@app.get("/")
def home():
    return {
        "message": "CrowdGuard AI Running"
    }


@app.get("/stats")
def stats():
    return {
        "people_count": latest_people,
        "forecast": latest_forecast,
        "panic_score": latest_panic,
        "alert": latest_alert
    }


@app.get("/video_feed")
def video_feed():
    return StreamingResponse(
        generate_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )