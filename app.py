import cv2
from collections import deque
from ultralytics import YOLO

# ================= CONFIG =================
MONKEY_MODEL_PATH = "best.pt"

VIDEO_PATH = 0
# For Jetson camera later:
# VIDEO_PATH = 0

OUTPUT_VIDEO = "final_output.mp4"

BUFFER_SIZE = 5
PROCESS_EVERY = 3
MIN_MONKEY_COUNT = 2


# ================= MAIN =================
def main():
    monkey_model = YOLO(MONKEY_MODEL_PATH)

    cap = cv2.VideoCapture(VIDEO_PATH)

    if not cap.isOpened():
        print("Error: Could not open video/camera")
        return

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25

    out = cv2.VideoWriter(
        OUTPUT_VIDEO,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (w, h)
    )

    monkey_buffer = deque(maxlen=BUFFER_SIZE)

    frame_idx = 0

    last_monkey_present = 0
    last_monkey_box = None

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1

        monkey_present = last_monkey_present
        monkey_box = last_monkey_box

        # Run YOLO only every PROCESS_EVERY frames
        if frame_idx % PROCESS_EVERY == 0:
            monkey_present = 0
            monkey_box = None

            result = monkey_model.predict(
                frame,
                verbose=False,
                imgsz=416,
                device=0
            )[0]

            monkeys = []

            if result.boxes is not None:
                for b in result.boxes:
                    monkeys.append(list(map(int, b.xyxy[0])))

            if monkeys:
                monkey_present = 1
                monkey_box = monkeys[0]

            # Update memory only after processed frame
            last_monkey_present = monkey_present
            last_monkey_box = monkey_box

        monkey_buffer.append(monkey_present)

        monkey_alert = sum(monkey_buffer) >= MIN_MONKEY_COUNT

        if monkey_box is not None:
            cv2.rectangle(
                frame,
                (monkey_box[0], monkey_box[1]),
                (monkey_box[2], monkey_box[3]),
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                "Monkey",
                (monkey_box[0], monkey_box[1] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

        if monkey_alert:
            cv2.putText(
                frame,
                "MONKEY DETECTED",
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 165, 255),
                3
            )

        out.write(frame)

        # cv2.imshow("Monkey Detection", frame)

        # if cv2.waitKey(1) & 0xFF == ord("q"):
        #     break

    cap.release()
    out.release()
    cv2.destroyAllWindows()

    print("Inference completed")


if __name__ == "__main__":
    main()
