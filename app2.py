import cv2
from ultralytics import YOLO

# ================= CONFIG =================
MONKEY_MODEL_PATH = "best.engine"   # use "best.pt" if engine gives issue
VIDEO_PATH = "input_video.mp4"
OUTPUT_VIDEO = "final_output.mp4"

IMGSZ = 416
CONF_THRESH = 0.25
ALERT_HOLD_FRAMES = 5


# ================= MAIN =================
def main():
    model = YOLO(MONKEY_MODEL_PATH)

    cap = cv2.VideoCapture(VIDEO_PATH)

    if not cap.isOpened():
        print("Error: Could not open input video")
        return

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps == 0 or fps is None:
        fps = 25

    out = cv2.VideoWriter(
        OUTPUT_VIDEO,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (w, h)
    )

    frame_idx = 0
    detected_frames = 0
    alert_counter = 0

    print(f"Video opened: {w}x{h}, FPS={fps}")

    while True:
        ret, frame = cap.read()

        if not ret:
            break

        frame_idx += 1
        monkey_detected_this_frame = False

        result = model.predict(
            frame,
            imgsz=IMGSZ,
            conf=CONF_THRESH,
            verbose=False
        )[0]

        if result.boxes is not None and len(result.boxes) > 0:
            monkey_detected_this_frame = True
            detected_frames += 1

            for box in result.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                cv2.putText(
                    frame,
                    f"Monkey {conf:.2f}",
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2
                )

        # Alert hold logic
        if monkey_detected_this_frame:
            alert_counter = ALERT_HOLD_FRAMES
            print(f"ALERT: Monkey detected at frame {frame_idx}")
        else:
            alert_counter = max(0, alert_counter - 1)

        if alert_counter > 0:
            cv2.putText(
                frame,
                "MONKEY DETECTED",
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                3
            )

        out.write(frame)

        if frame_idx % 30 == 0:
            print(f"Processed {frame_idx} frames | Detected frames: {detected_frames}")

    cap.release()
    out.release()
    cv2.destroyAllWindows()

    print("Inference completed")
    print(f"Total frames processed: {frame_idx}")
    print(f"Frames with monkey detection: {detected_frames}")
    print(f"Output saved as: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    main()
