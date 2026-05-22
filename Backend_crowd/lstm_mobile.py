import cv2
import numpy as np
import matplotlib.pyplot as plt
from collections import deque
from ultralytics import YOLO
from tensorflow.keras.models import load_model
import joblib

people_model = YOLO("best.pt")

lstm_model = load_model(
    "lstm_model.h5",
    compile=False
)

scaler = joblib.load("scaler.pkl")

url = "http://192.168.0.13:8080/video"

cap = cv2.VideoCapture(url)

if not cap.isOpened():
    print("Cannot open IP Webcam")
    exit()


sequence_length = 10

feature_sequence = deque(maxlen=sequence_length)
prev_people_count= 0

plt.ion()

fig, ax = plt.subplots(figsize=(8, 4))

forecast_values = []

while True:

    ret, frame = cap.read()

    if not ret:
        print("Failed to grab frame")
        continue

    # ==========================================
    # YOLO PEOPLE DETECTION
    # ==========================================

    results = people_model(frame)

    person_count = 0

    for box in results[0].boxes:

        cls = int(box.cls[0])

        # Class 0 = person
        if cls == 0:
            person_count += 1

    # ==========================================
    # FEATURE EXTRACTION
    # ==========================================

    growth_rate = person_count - prev_people_count

    entry_count = max(growth_rate, 0)

    exit_count = abs(min(growth_rate, 0))
    net_flow = entry_count - exit_count
    density = person_count / 100
    frame_area = frame.shape[0] * frame.shape[1]

    crowd_density = person_count / 100

    prev_people_count = person_count

    # ==========================================
    # CREATE FEATURE VECTOR
    # ==========================================

    features = [
    person_count,
    growth_rate,
    entry_count,
    exit_count,
    net_flow,
    density
     ]

    scaled_features = scaler.transform([features])
    
    feature_sequence.append(scaled_features)
    print("Feature sequence length :",feature_sequence)
    # ==========================================
    # LSTM PREDICTION
    # ==========================================

    prediction_value = 0

    if len(feature_sequence) == sequence_length:

        input_data = np.array(feature_sequence)
        input_data = np.expand_dims(input_data, axis=0)
        prediction = lstm_model.predict(input_data, verbose=0)
        prediction_value = float(prediction[0][0])
        forecast_values.append(prediction_value)
        if len(forecast_values) > 50:
            forecast_values.pop(0)
        # ==========================================
        # LIVE FORECAST PLOT
        # ==========================================

        ax.clear()

        ax.plot(forecast_values)

        ax.set_title("Live Crowd Forecast")

        ax.set_xlabel("Time")

        ax.set_ylabel("Forecast Value")

        plt.pause(0.01)

    # ==========================================
    # DRAW YOLO DETECTIONS
    # ==========================================

    annotated_frame = results[0].plot()

    # ==========================================
    # DISPLAY LIVE INFO
    # ==========================================

    cv2.putText(
        annotated_frame,
        f"People Count: {person_count}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    cv2.putText(
        annotated_frame,
        f"Growth Rate: {growth_rate}",
        (20, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 0, 0),
        2
    )

    cv2.putText(
        annotated_frame,
        f"Forecast: {prediction_value:.2f}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        2
    )

    # ==========================================
    # SHOW VIDEO
    # ==========================================

    cv2.imshow("CrowdGuard AI", annotated_frame)

    # ==========================================
    # EXIT
    # ==========================================

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ==========================================
# CLEANUP
# ==========================================

cap.release()
cv2.destroyAllWindows()
