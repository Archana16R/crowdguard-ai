import cv2
import numpy as np
from collections import deque
from tensorflow.keras.models import load_model
import winsound

# ==========================================
# LOAD PANIC MODEL
# ==========================================

panic_model = load_model(
    r"C:\Users\Darshan\Downloads\model_epoch_50_1.keras",
    compile=False
)

# ==========================================
# MOBILE CAMERA URL
# ==========================================

url = "http://192.0.0.4:8080/video"

cap = cv2.VideoCapture(url)

if not cap.isOpened():
    print("Cannot open camera")
    exit()

# ==========================================
# FRAME BUFFER
# ==========================================

sequence_length = 20

frame_buffer = deque(maxlen=sequence_length)

# ==========================================
# PANIC THRESHOLD
# ==========================================

panic_threshold = 0.7

# ==========================================
# MAIN LOOP
# ==========================================

while True:

    ret, frame = cap.read()

    if not ret:
        print("Failed to grab frame")
        continue

    # ==========================================
    # PREPROCESS FRAME
    # ==========================================

    resized_frame = cv2.resize(frame, (96, 96))

    normalized_frame = resized_frame / 255.0

    frame_buffer.append(normalized_frame)

    panic_score = 0

    # ==========================================
    # PREDICTION
    # ==========================================

    if len(frame_buffer) == sequence_length:

        input_data = np.array(frame_buffer)

        # Add batch dimension
        input_data = np.expand_dims(input_data, axis=0)

        print("Input Shape:", input_data.shape)

        # Predict panic
        prediction = panic_model.predict(
            input_data,
            verbose=0
        )

        panic_score = float(prediction[0][0])

        print("Panic Score:", panic_score)

        # ==========================================
        # ALERT
        # ==========================================

        if panic_score > panic_threshold:

            print("HIGH PANIC DETECTED")

            winsound.Beep(1500, 500)

            cv2.putText(
                frame,
                "HIGH PANIC ALERT",
                (50, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.5,
                (0, 0, 255),
                4
            )

    # ==========================================
    # DISPLAY PANIC SCORE
    # ==========================================

    cv2.putText(
        frame,
        f"Panic Score: {panic_score:.2f}",
        (50, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    # ==========================================
    # SHOW VIDEO
    # ==========================================

    cv2.imshow("CrowdGuard AI - Panic Detection", frame)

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