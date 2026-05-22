import cv2
from ultralytics import YOLO

# Load trained YOLO model
model = YOLO("best.pt")

# Mobile camera URL
url = "http://192.168.0.13:8080/video"

# Open camera
cap = cv2.VideoCapture(url)


if not cap.isOpened():
    print("Cannot open camera")
    exit()

while True:
    ret, frame = cap.read()

    if not ret:
        print("Failed to grab frame")
        continue

    # Run detection
    results = model(frame)

    # Draw detections
    annotated_frame = results[0].plot()

    # Display output
    cv2.imshow("CrowdGuard AI", annotated_frame)

    # Press q to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()