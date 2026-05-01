import PySpin

system = PySpin.System.GetInstance()
cam_list = system.GetCameras()

print("Cameras detected:", cam_list.GetSize())

cam = cam_list.GetByIndex(0)
cam.Init()
cam.BeginAcquisition()

img = cam.GetNextImage()
print("Frame captured:", not img.IsIncomplete())

img.Release()
cam.EndAcquisition()
cam.DeInit()

cam_list.Clear()
system.ReleaseInstance()





import PySpin
import numpy as np
import cv2
from ultralytics import YOLO
from collections import deque

# ================= CONFIG =================
MODEL_PATH = "best.engine"   # use TensorRT model
BUFFER_SIZE = 5
PROCESS_EVERY = 3
MIN_MONKEY_COUNT = 2

# ================= YOLO =================
model = YOLO(MODEL_PATH)

# ================= CAMERA INIT =================
system = PySpin.System.GetInstance()
cam_list = system.GetCameras()

if cam_list.GetSize() == 0:
    print("No camera detected")
    cam_list.Clear()
    system.ReleaseInstance()
    exit()

cam = cam_list.GetByIndex(0)
cam.Init()

nodemap = cam.GetNodeMap()

cam.BeginAcquisition()

# ================= BUFFER =================
monkey_buffer = deque(maxlen=BUFFER_SIZE)
frame_idx = 0

last_monkey_present = 0
last_monkey_box = None

print("Starting real-time detection...")

# ================= MAIN LOOP =================
while True:
    image_result = cam.GetNextImage()

    if image_result.IsIncomplete():
        print("Incomplete image")
        continue

    image_data = image_result.GetNDArray()

    # Convert to BGR
    frame = cv2.cvtColor(image_data, cv2.COLOR_BAYER_BG2BGR)

    frame_idx += 1

    monkey_present = last_monkey_present
    monkey_box = last_monkey_box

    if frame_idx % PROCESS_EVERY == 0:
        monkey_present = 0
        monkey_box = None

        results = model.predict(frame, verbose=False, imgsz=416)[0]

        monkeys = []

        if results.boxes is not None:
            for b in results.boxes:
                monkeys.append(list(map(int, b.xyxy[0])))

        if monkeys:
            monkey_present = 1
            monkey_box = monkeys[0]

        last_monkey_present = monkey_present
        last_monkey_box = monkey_box

    monkey_buffer.append(monkey_present)
    monkey_alert = sum(monkey_buffer) >= MIN_MONKEY_COUNT

    # Draw box
    if monkey_box is not None:
        cv2.rectangle(frame,
                      (monkey_box[0], monkey_box[1]),
                      (monkey_box[2], monkey_box[3]),
                      (0, 255, 0), 2)

        cv2.putText(frame, "Monkey",
                    (monkey_box[0], monkey_box[1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 255, 0), 2)

    if monkey_alert:
        cv2.putText(frame, "MONKEY DETECTED",
                    (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (0, 165, 255), 3)

    cv2.imshow("Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    image_result.Release()

# ================= CLEANUP =================
cam.EndAcquisition()
cam.DeInit()
del cam
cam_list.Clear()
system.ReleaseInstance()

cv2.destroyAllWindows()
