# import cv2
# import csv
# import json
# from collections import deque
# import numpy as np
# import pandas as pd
# import matplotlib.pyplot as plt
# from ultralytics import YOLO

# # =========================================================
# # CONFIG
# # =========================================================
# MONKEY_MODEL_PATH = "best.pt"
# PERSON_MODEL_PATH = "yolov8n.pt"
# VIDEO_PATH = "input_video.mp4"

# # output videos
# MONKEY_ONLY_VIDEO = "monkey_only_output.mp4"
# FINAL_ALERT_VIDEO = "final_output.mp4"

# # output files
# DPRED_CSV = "D_pred.csv"
# DGT_CSV = "D_gt.csv"
# COMPARE_CSV = "D_compare.csv"
# DETECTIONS_JSON = "detections.json"

# # plots
# COMPARE_PLOT = "compare.png"
# ABS_ERROR_PLOT = "Abs_Error.png"
# ALERT_TIMELINE_PLOT = "Alert_Timeline.png"
# DMH_PLOT = "Monkey_Human_Distance.png"

# # ---------------- BUFFER ----------------
# BUFFER_SIZE = 5
# PROCESS_EVERY = 3
# MIN_MONKEY_COUNT = 2
# MIN_DANGER_COUNT = 3

# # monkey-human danger threshold
# ALERT_DIST_THRESH = 2.0

# # ---------------- CALIBRATION ----------------
# # order: top-left, top-right, bottom-left, bottom-right
# image_points = np.array([
#     [150, 405],
#     [395, 405],
#     [95, 800],
#     [430, 800]
# ], dtype=np.float32)

# world_points = np.array([
#     [0.0, 0.0],
#     [1.5, 0.0],
#     [0.0, 6.0],
#     [1.5, 6.0]
# ], dtype=np.float32)

# # camera ground point in world coordinates
# CAMERA_WORLD = np.array([0.75, 6.8], dtype=np.float32)

# # approximate monkey height in meters
# MONKEY_HEIGHT = 0.5

# # =========================================================
# # FUNCTIONS
# # =========================================================
# def compute_H():
#     H, _ = cv2.findHomography(image_points, world_points)
#     if H is None:
#         raise ValueError("Homography computation failed.")
#     return H

# def pixel_to_world(x, y, H):
#     p = np.array([x, y, 1.0], dtype=np.float64)
#     w = H @ p
#     if abs(w[2]) < 1e-8:
#         return None
#     w /= w[2]
#     return float(w[0]), float(w[1])

# def bottom_center(box):
#     x1, y1, x2, y2 = box
#     return int((x1 + x2) / 2), int(y2)

# def draw_box(frame, box, label, color):
#     x1, y1, x2, y2 = map(int, box)
#     cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
#     cv2.putText(
#         frame,
#         label,
#         (x1, max(20, y1 - 10)),
#         cv2.FONT_HERSHEY_SIMPLEX,
#         0.55,
#         color,
#         2
#     )

# # =========================================================
# # MAIN
# # =========================================================
# def main():
#     monkey_model = YOLO(MONKEY_MODEL_PATH)
#     person_model = YOLO(PERSON_MODEL_PATH)

#     H = compute_H()

#     cap = cv2.VideoCapture(VIDEO_PATH)
#     if not cap.isOpened():
#         raise FileNotFoundError(f"Could not open video: {VIDEO_PATH}")

#     w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#     h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
#     fps = cap.get(cv2.CAP_PROP_FPS)
#     if fps <= 0:
#         fps = 25.0

#     total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

#     fourcc = cv2.VideoWriter_fourcc(*"mp4v")
#     out_monkey = cv2.VideoWriter(MONKEY_ONLY_VIDEO, fourcc, fps, (w, h))
#     out_alert = cv2.VideoWriter(FINAL_ALERT_VIDEO, fourcc, fps, (w, h))

#     focal = 0.9 * w  # rough focal length in pixels

#     # buffers
#     monkey_buffer = deque(maxlen=BUFFER_SIZE)
#     danger_buffer = deque(maxlen=BUFFER_SIZE)

#     # CSVs
#     f_pred = open(DPRED_CSV, "w", newline="")
#     w_pred = csv.writer(f_pred)
#     w_pred.writerow(["frame", "D_pred"])

#     f_gt = open(DGT_CSV, "w", newline="")
#     w_gt = csv.writer(f_gt)
#     w_gt.writerow([
#         "frame",
#         "D_gt",
#         "monkey_world_x",
#         "monkey_world_y",
#         "human_world_x",
#         "human_world_y",
#         "D_mh",
#         "instant_alert",
#         "buffered_alert"
#     ])

#     frame_idx = 0
#     processed_frames = 0

#     detections_records = []
#     alert_rows = []
#     dmh_rows = []

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         frame_idx += 1

#         frame_monkey = frame.copy()
#         frame_alert = frame.copy()

#         monkey_present = 0
#         danger_present = 0

#         D_pred = None
#         D_gt = None
#         D_mh = None

#         monkey_bbox = None
#         human_bbox = None
#         monkey_world = None
#         human_world = None
#         monkey_conf = None

#         if frame_idx % PROCESS_EVERY == 0:
#             processed_frames += 1

#             # -------------------------
#             # DETECTION
#             # -------------------------
#             m_res = monkey_model.predict(frame, conf=0.25, verbose=False)[0]
#             p_res = person_model.predict(frame, conf=0.25, verbose=False)[0]

#             monkeys = []
#             persons = []

#             if m_res.boxes is not None and len(m_res.boxes) > 0:
#                 for b in m_res.boxes:
#                     monkeys.append({
#                         "bbox": list(map(int, b.xyxy[0])),
#                         "conf": float(b.conf[0])
#                     })

#             if p_res.boxes is not None and len(p_res.boxes) > 0:
#                 for b in p_res.boxes:
#                     if int(b.cls[0]) == 0:
#                         persons.append({
#                             "bbox": list(map(int, b.xyxy[0])),
#                             "conf": float(b.conf[0])
#                         })

#             # choose best monkey by confidence
#             if len(monkeys) > 0:
#                 monkey_present = 1
#                 best_monkey = max(monkeys, key=lambda x: x["conf"])
#                 monkey_bbox = best_monkey["bbox"]
#                 monkey_conf = best_monkey["conf"]

#                 mx, my = bottom_center(monkey_bbox)
#                 h_pix = max(monkey_bbox[3] - monkey_bbox[1], 1)

#                 monkey_world = pixel_to_world(mx, my, H)

#                 if monkey_world is not None:
#                     Xm, Ym = monkey_world

#                     # D_pred: size-based estimate
#                     D_pred = (focal * MONKEY_HEIGHT) / h_pix
#                     w_pred.writerow([frame_idx, D_pred])

#                     # D_gt: calibrated camera->monkey ground-plane distance
#                     D_gt = float(np.linalg.norm(np.array([Xm, Ym]) - CAMERA_WORLD))

#                     # -------------------------
#                     # Find nearest human
#                     # -------------------------
#                     if len(persons) > 0:
#                         dmin = None
#                         best_p = None
#                         best_human_world = None

#                         for p in persons:
#                             px, py = bottom_center(p["bbox"])
#                             pw = pixel_to_world(px, py, H)
#                             if pw is None:
#                                 continue

#                             Xp, Yp = pw
#                             d = float(np.sqrt((Xm - Xp) ** 2 + (Ym - Yp) ** 2))

#                             if dmin is None or d < dmin:
#                                 dmin = d
#                                 best_p = p
#                                 best_human_world = (Xp, Yp)

#                         if best_p is not None:
#                             human_bbox = best_p["bbox"]
#                             human_world = best_human_world
#                             D_mh = dmin

#                             if D_mh < ALERT_DIST_THRESH:
#                                 danger_present = 1

#         # -------------------------
#         # BUFFER UPDATE
#         # -------------------------
#         monkey_buffer.append(monkey_present)
#         danger_buffer.append(danger_present)

#         monkey_alert = int(sum(monkey_buffer) >= MIN_MONKEY_COUNT)
#         buffered_alert = int(sum(danger_buffer) >= MIN_DANGER_COUNT)

#         # -------------------------
#         # DRAW MONKEY-ONLY VIDEO
#         # -------------------------
#         if monkey_bbox is not None:
#             draw_box(
#                 frame_monkey,
#                 monkey_bbox,
#                 f"Monkey {monkey_conf:.2f}" if monkey_conf is not None else "Monkey",
#                 (0, 255, 0)
#             )

#         cv2.putText(
#             frame_monkey,
#             f"MonkeyBuf: {list(monkey_buffer)}",
#             (20, 40),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (255, 255, 0),
#             2
#         )

#         if monkey_alert:
#             cv2.putText(
#                 frame_monkey,
#                 "MONKEY DETECTED",
#                 (20, 80),
#                 cv2.FONT_HERSHEY_SIMPLEX,
#                 0.9,
#                 (0, 165, 255),
#                 3
#             )

#         cv2.putText(
#             frame_monkey,
#             f"Frame {frame_idx}/{total_frames}",
#             (20, h - 20),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (255, 255, 255),
#             2
#         )

#         # -------------------------
#         # DRAW ALERT VIDEO
#         # -------------------------
#         if monkey_bbox is not None:
#             draw_box(
#                 frame_alert,
#                 monkey_bbox,
#                 f"Monkey Dp:{D_pred:.2f} Dg:{D_gt:.2f}" if D_pred is not None and D_gt is not None else "Monkey",
#                 (0, 255, 0) if not buffered_alert else (0, 0, 255)
#             )

#         if human_bbox is not None:
#             draw_box(
#                 frame_alert,
#                 human_bbox,
#                 f"Human Dmh:{D_mh:.2f}" if D_mh is not None else "Human",
#                 (255, 0, 0)
#             )

#             mxp, myp = bottom_center(monkey_bbox)
#             hxp, hyp = bottom_center(human_bbox)
#             cv2.line(frame_alert, (mxp, myp), (hxp, hyp), (255, 255, 0), 2)

#         cv2.putText(
#             frame_alert,
#             f"MonkeyBuf: {list(monkey_buffer)}",
#             (20, 40),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (255, 255, 0),
#             2
#         )

#         cv2.putText(
#             frame_alert,
#             f"DangerBuf: {list(danger_buffer)}",
#             (20, 75),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (0, 255, 255),
#             2
#         )

#         if monkey_alert:
#             cv2.putText(
#                 frame_alert,
#                 "MONKEY DETECTED",
#                 (20, 115),
#                 cv2.FONT_HERSHEY_SIMPLEX,
#                 0.8,
#                 (0, 165, 255),
#                 3
#             )

#         if buffered_alert:
#             cv2.putText(
#                 frame_alert,
#                 "DANGER ALERT",
#                 (20, 155),
#                 cv2.FONT_HERSHEY_SIMPLEX,
#                 1.0,
#                 (0, 0, 255),
#                 4
#             )

#         cv2.putText(
#             frame_alert,
#             f"Frame {frame_idx}/{total_frames}",
#             (20, h - 20),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (255, 255, 255),
#             2
#         )

#         out_monkey.write(frame_monkey)
#         out_alert.write(frame_alert)

#         # -------------------------
#         # SAVE ROWS / JSON
#         # -------------------------
#         if D_gt is not None:
#             w_gt.writerow([
#                 frame_idx,
#                 D_gt,
#                 monkey_world[0] if monkey_world else "",
#                 monkey_world[1] if monkey_world else "",
#                 human_world[0] if human_world else "",
#                 human_world[1] if human_world else "",
#                 D_mh if D_mh is not None else "",
#                 int(danger_present),
#                 int(buffered_alert)
#             ])

#         detections_records.append({
#             "frame": frame_idx,
#             "processed": bool(frame_idx % PROCESS_EVERY == 0),
#             "monkey_present": bool(monkey_present),
#             "danger_present": bool(danger_present),
#             "monkey_alert": bool(monkey_alert),
#             "buffered_alert": bool(buffered_alert),
#             "D_pred": D_pred,
#             "D_gt": D_gt,
#             "D_mh": D_mh,
#             "monkey_bbox": monkey_bbox,
#             "human_bbox": human_bbox,
#             "monkey_world": monkey_world,
#             "human_world": human_world
#         })

#         alert_rows.append([frame_idx, monkey_alert, buffered_alert])

#         if D_mh is not None:
#             dmh_rows.append([frame_idx, D_mh])

#     # close files
#     cap.release()
#     out_monkey.release()
#     out_alert.release()
#     f_pred.close()
#     f_gt.close()

#     with open(DETECTIONS_JSON, "w") as f:
#         json.dump(detections_records, f, indent=4)

#     print("Saved:")
#     print(" -", MONKEY_ONLY_VIDEO)
#     print(" -", FINAL_ALERT_VIDEO)
#     print(" -", DPRED_CSV)
#     print(" -", DGT_CSV)
#     print(" -", DETECTIONS_JSON)

#     # =====================================================
#     # EVALUATION
#     # =====================================================
#     try:
#         dfp = pd.read_csv(DPRED_CSV)
#         dfg = pd.read_csv(DGT_CSV)

#         if not dfp.empty and not dfg.empty:
#             df = pd.merge(dfp, dfg[["frame", "D_gt"]], on="frame", how="inner")

#             if len(df) > 0:
#                 df["abs_error"] = np.abs(df["D_pred"] - df["D_gt"])
#                 df["sq_error"] = (df["D_pred"] - df["D_gt"]) ** 2

#                 mae = df["abs_error"].mean()
#                 rmse = np.sqrt(df["sq_error"].mean())

#                 print("\nMetrics")
#                 print("MAE :", mae)
#                 print("RMSE:", rmse)

#                 df.to_csv(COMPARE_CSV, index=False)

#                 # compare plot
#                 plt.figure(figsize=(10, 5))
#                 plt.plot(df["frame"], df["D_pred"], label="D_pred")
#                 plt.plot(df["frame"], df["D_gt"], label="D_gt")
#                 plt.xlabel("Frame")
#                 plt.ylabel("Camera-to-Monkey Distance")
#                 plt.title("D_pred vs D_gt")
#                 plt.legend()
#                 plt.grid(True)
#                 plt.tight_layout()
#                 plt.savefig(COMPARE_PLOT)
#                 plt.close()

#                 # abs error plot
#                 plt.figure(figsize=(10, 4))
#                 plt.plot(df["frame"], df["abs_error"], color="red")
#                 plt.xlabel("Frame")
#                 plt.ylabel("Absolute Error")
#                 plt.title("Absolute Error")
#                 plt.grid(True)
#                 plt.tight_layout()
#                 plt.savefig(ABS_ERROR_PLOT)
#                 plt.close()
#     except Exception as e:
#         print("Evaluation skipped due to error:", e)

#     # alert timeline
#     if len(alert_rows) > 0:
#         dfa = pd.DataFrame(alert_rows, columns=["frame", "monkey_alert", "buffered_alert"])
#         plt.figure(figsize=(10, 4))
#         plt.plot(dfa["frame"], dfa["monkey_alert"], drawstyle="steps-post", label="Monkey Alert")
#         plt.plot(dfa["frame"], dfa["buffered_alert"], drawstyle="steps-post", label="Buffered Danger Alert")
#         plt.xlabel("Frame")
#         plt.ylabel("Alert")
#         plt.title("Alert Timeline")
#         plt.legend()
#         plt.grid(True)
#         plt.tight_layout()
#         plt.savefig(ALERT_TIMELINE_PLOT)
#         plt.close()

#     # monkey-human distance plot
#     if len(dmh_rows) > 0:
#         dfd = pd.DataFrame(dmh_rows, columns=["frame", "D_mh"])
#         plt.figure(figsize=(10, 4))
#         plt.plot(dfd["frame"], dfd["D_mh"])
#         plt.axhline(y=ALERT_DIST_THRESH, color="r", linestyle="--", label="Alert Threshold")
#         plt.xlabel("Frame")
#         plt.ylabel("Monkey-Human Distance")
#         plt.title("Monkey-Human Distance Over Time")
#         plt.legend()
#         plt.grid(True)
#         plt.tight_layout()
#         plt.savefig(DMH_PLOT)
#         plt.close()

#     print("Done.")

# if __name__ == "__main__":
#     main()
import cv2
import csv
import json
from collections import deque
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from ultralytics import YOLO

# =========================================================
# CONFIG
# =========================================================
MONKEY_MODEL_PATH = "best.pt"
PERSON_MODEL_PATH = "yolov8n.pt"
VIDEO_PATH = "input_video.mp4"

# output videos
MONKEY_ONLY_VIDEO = "monkey_only_output.mp4"
FINAL_ALERT_VIDEO = "final_output.mp4"

# output files
DPRED_CSV = "D_pred.csv"
DGT_CSV = "D_gt.csv"
COMPARE_CSV = "D_compare.csv"
DETECTIONS_JSON = "detections.json"

# plots
COMPARE_PLOT = "compare.png"
ABS_ERROR_PLOT = "Abs_Error.png"
ALERT_TIMELINE_PLOT = "Alert_Timeline.png"
DMH_PLOT = "Monkey_Human_Distance.png"

# ---------------- BUFFER ----------------
BUFFER_SIZE = 3
PROCESS_EVERY = 2
MIN_MONKEY_COUNT = 2
MIN_DANGER_COUNT = 2

# monkey-human danger threshold
ALERT_DIST_THRESH = 2.5

# ---------------- CALIBRATION ----------------
# order: top-left, top-right, bottom-left, bottom-right
image_points = np.array([
    [150, 405],
    [395, 405],
    [95, 800],
    [430, 800]
], dtype=np.float32)

world_points = np.array([
    [0.0, 0.0],
    [1.5, 0.0],
    [0.0, 6.0],
    [1.5, 6.0]
], dtype=np.float32)

# camera ground point in world coordinates
CAMERA_WORLD = np.array([0.75, 6.8], dtype=np.float32)

# approximate monkey height in meters
MONKEY_HEIGHT = 0.5

# =========================================================
# FUNCTIONS
# =========================================================
def compute_H():
    H, _ = cv2.findHomography(image_points, world_points)
    if H is None:
        raise ValueError("Homography computation failed.")
    return H

def pixel_to_world(x, y, H):
    p = np.array([x, y, 1.0], dtype=np.float64)
    w = H @ p
    if abs(w[2]) < 1e-8:
        return None
    w /= w[2]
    return float(w[0]), float(w[1])

def bottom_center(box):
    x1, y1, x2, y2 = box
    return int((x1 + x2) / 2), int(y2)

def draw_box(frame, box, label, color):
    x1, y1, x2, y2 = map(int, box)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    cv2.putText(
        frame,
        label,
        (x1, max(20, y1 - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        color,
        2
    )

# =========================================================
# MAIN
# =========================================================
def main():
    monkey_model = YOLO(MONKEY_MODEL_PATH)
    person_model = YOLO(PERSON_MODEL_PATH)

    H = compute_H()

    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        raise FileNotFoundError(f"Could not open video: {VIDEO_PATH}")

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 25.0

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out_monkey = cv2.VideoWriter(MONKEY_ONLY_VIDEO, fourcc, fps, (w, h))
    out_alert = cv2.VideoWriter(FINAL_ALERT_VIDEO, fourcc, fps, (w, h))

    focal = 0.9 * w  # rough focal length in pixels

    # buffers
    monkey_buffer = deque(maxlen=BUFFER_SIZE)
    danger_buffer = deque(maxlen=BUFFER_SIZE)

    # CSVs
    f_pred = open(DPRED_CSV, "w", newline="")
    w_pred = csv.writer(f_pred)
    w_pred.writerow(["frame", "D_pred"])

    f_gt = open(DGT_CSV, "w", newline="")
    w_gt = csv.writer(f_gt)
    w_gt.writerow([
        "frame",
        "D_gt",
        "monkey_world_x",
        "monkey_world_y",
        "human_world_x",
        "human_world_y",
        "D_mh",
        "instant_alert",
        "buffered_alert"
    ])

    frame_idx = 0
    processed_frames = 0

    detections_records = []
    alert_rows = []
    dmh_rows = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1

        frame_monkey = frame.copy()
        frame_alert = frame.copy()

        monkey_present = 0
        danger_present = 0

        D_pred = None
        D_gt = None
        D_mh = None

        monkey_bbox = None
        human_bbox = None
        monkey_world = None
        human_world = None
        monkey_conf = None

        if frame_idx % PROCESS_EVERY == 0:
            processed_frames += 1

            # -------------------------
            # DETECTION
            # -------------------------
            m_res = monkey_model.predict(frame, conf=0.25, verbose=False)[0]
            p_res = person_model.predict(frame, conf=0.25, verbose=False)[0]

            monkeys = []
            persons = []

            if m_res.boxes is not None and len(m_res.boxes) > 0:
                for b in m_res.boxes:
                    monkeys.append({
                        "bbox": list(map(int, b.xyxy[0])),
                        "conf": float(b.conf[0])
                    })

            if p_res.boxes is not None and len(p_res.boxes) > 0:
                for b in p_res.boxes:
                    if int(b.cls[0]) == 0:
                        persons.append({
                            "bbox": list(map(int, b.xyxy[0])),
                            "conf": float(b.conf[0])
                        })

            # choose best monkey by confidence
            if len(monkeys) > 0:
                monkey_present = 1
                best_monkey = max(monkeys, key=lambda x: x["conf"])
                monkey_bbox = best_monkey["bbox"]
                monkey_conf = best_monkey["conf"]

                mx, my = bottom_center(monkey_bbox)
                h_pix = max(monkey_bbox[3] - monkey_bbox[1], 1)

                monkey_world = pixel_to_world(mx, my, H)

                if monkey_world is not None:
                    Xm, Ym = monkey_world

                    # D_pred: size-based estimate
                    D_pred = (focal * MONKEY_HEIGHT) / h_pix
                    w_pred.writerow([frame_idx, D_pred])

                    # D_gt: calibrated camera->monkey ground-plane distance
                    D_gt = float(np.linalg.norm(np.array([Xm, Ym]) - CAMERA_WORLD))

                    # -------------------------
                    # Find nearest human
                    # -------------------------
                    if len(persons) > 0:
                        dmin = None
                        best_p = None
                        best_human_world = None

                        for p in persons:
                            px, py = bottom_center(p["bbox"])
                            pw = pixel_to_world(px, py, H)
                            if pw is None:
                                continue

                            Xp, Yp = pw
                            d = float(np.sqrt((Xm - Xp) ** 2 + (Ym - Yp) ** 2))

                            if dmin is None or d < dmin:
                                dmin = d
                                best_p = p
                                best_human_world = (Xp, Yp)

                        if best_p is not None:
                            human_bbox = best_p["bbox"]
                            human_world = best_human_world
                            D_mh = dmin

                            if D_mh < ALERT_DIST_THRESH:
                                danger_present = 1

        # -------------------------
        # BUFFER UPDATE
        # -------------------------
        monkey_buffer.append(monkey_present)
        danger_buffer.append(danger_present)

        monkey_alert = int(sum(monkey_buffer) >= MIN_MONKEY_COUNT)
        buffered_alert = int(sum(danger_buffer) >= MIN_DANGER_COUNT)

        # -------------------------
        # DRAW MONKEY-ONLY VIDEO
        # -------------------------
        if monkey_bbox is not None:
            draw_box(
                frame_monkey,
                monkey_bbox,
                f"Monkey {monkey_conf:.2f}" if monkey_conf is not None else "Monkey",
                (0, 255, 0)
            )

        cv2.putText(
            frame_monkey,
            f"MonkeyBuf: {list(monkey_buffer)}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        if monkey_alert:
            cv2.putText(
                frame_monkey,
                "MONKEY DETECTED",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 165, 255),
                3
            )

        cv2.putText(
            frame_monkey,
            f"Frame {frame_idx}/{total_frames}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        # -------------------------
        # DRAW ALERT VIDEO
        # -------------------------
        if monkey_bbox is not None:
            draw_box(
                frame_alert,
                monkey_bbox,
                f"Monkey Dp:{D_pred:.2f} Dg:{D_gt:.2f}" if D_pred is not None and D_gt is not None else "Monkey",
                (0, 255, 0) if not buffered_alert else (0, 0, 255)
            )

        if human_bbox is not None:
            draw_box(
                frame_alert,
                human_bbox,
                f"Human Dmh:{D_mh:.2f}" if D_mh is not None else "Human",
                (255, 0, 0)
            )

            mxp, myp = bottom_center(monkey_bbox)
            hxp, hyp = bottom_center(human_bbox)
            cv2.line(frame_alert, (mxp, myp), (hxp, hyp), (255, 255, 0), 2)

        cv2.putText(
            frame_alert,
            f"MonkeyBuf: {list(monkey_buffer)}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        cv2.putText(
            frame_alert,
            f"DangerBuf: {list(danger_buffer)}",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2
        )

        if monkey_alert:
            cv2.putText(
                frame_alert,
                "MONKEY DETECTED",
                (20, 115),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 165, 255),
                3
            )

        if buffered_alert:
            cv2.putText(
                frame_alert,
                "DANGER ALERT",
                (20, 155),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (0, 0, 255),
                4
            )

        cv2.putText(
            frame_alert,
            f"Frame {frame_idx}/{total_frames}",
            (20, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        out_monkey.write(frame_monkey)
        out_alert.write(frame_alert)

        # -------------------------
        # SAVE ROWS / JSON
        # -------------------------
        if D_gt is not None:
            w_gt.writerow([
                frame_idx,
                D_gt,
                monkey_world[0] if monkey_world else "",
                monkey_world[1] if monkey_world else "",
                human_world[0] if human_world else "",
                human_world[1] if human_world else "",
                D_mh if D_mh is not None else "",
                int(danger_present),
                int(buffered_alert)
            ])

        detections_records.append({
            "frame": frame_idx,
            "processed": bool(frame_idx % PROCESS_EVERY == 0),
            "monkey_present": bool(monkey_present),
            "danger_present": bool(danger_present),
            "monkey_alert": bool(monkey_alert),
            "buffered_alert": bool(buffered_alert),
            "D_pred": D_pred,
            "D_gt": D_gt,
            "D_mh": D_mh,
            "monkey_bbox": monkey_bbox,
            "human_bbox": human_bbox,
            "monkey_world": monkey_world,
            "human_world": human_world
        })

        alert_rows.append([frame_idx, monkey_alert, buffered_alert])

        if D_mh is not None:
            dmh_rows.append([frame_idx, D_mh])

    # close files
    cap.release()
    out_monkey.release()
    out_alert.release()
    f_pred.close()
    f_gt.close()

    with open(DETECTIONS_JSON, "w") as f:
        json.dump(detections_records, f, indent=4)

    print("Saved:")
    print(" -", MONKEY_ONLY_VIDEO)
    print(" -", FINAL_ALERT_VIDEO)
    print(" -", DPRED_CSV)
    print(" -", DGT_CSV)
    print(" -", DETECTIONS_JSON)

    # =====================================================
    # EVALUATION
    # =====================================================
    try:
        dfp = pd.read_csv(DPRED_CSV)
        dfg = pd.read_csv(DGT_CSV)

        if not dfp.empty and not dfg.empty:
            df = pd.merge(dfp, dfg[["frame", "D_gt"]], on="frame", how="inner")

            if len(df) > 0:
                df["abs_error"] = np.abs(df["D_pred"] - df["D_gt"])
                df["sq_error"] = (df["D_pred"] - df["D_gt"]) ** 2

                mae = df["abs_error"].mean()
                rmse = np.sqrt(df["sq_error"].mean())

                print("\nMetrics")
                print("MAE :", mae)
                print("RMSE:", rmse)

                df.to_csv(COMPARE_CSV, index=False)

                # compare plot
                plt.figure(figsize=(10, 5))
                plt.plot(df["frame"], df["D_pred"], label="D_pred")
                plt.plot(df["frame"], df["D_gt"], label="D_gt")
                plt.xlabel("Frame")
                plt.ylabel("Camera-to-Monkey Distance")
                plt.title("D_pred vs D_gt")
                plt.legend()
                plt.grid(True)
                plt.tight_layout()
                plt.savefig(COMPARE_PLOT)
                plt.close()

                # abs error plot
                plt.figure(figsize=(10, 4))
                plt.plot(df["frame"], df["abs_error"], color="red")
                plt.xlabel("Frame")
                plt.ylabel("Absolute Error")
                plt.title("Absolute Error")
                plt.grid(True)
                plt.tight_layout()
                plt.savefig(ABS_ERROR_PLOT)
                plt.close()
    except Exception as e:
        print("Evaluation skipped due to error:", e)

    # alert timeline
    if len(alert_rows) > 0:
        dfa = pd.DataFrame(alert_rows, columns=["frame", "monkey_alert", "buffered_alert"])
        plt.figure(figsize=(10, 4))
        plt.plot(dfa["frame"], dfa["monkey_alert"], drawstyle="steps-post", label="Monkey Alert")
        plt.plot(dfa["frame"], dfa["buffered_alert"], drawstyle="steps-post", label="Buffered Danger Alert")
        plt.xlabel("Frame")
        plt.ylabel("Alert")
        plt.title("Alert Timeline")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(ALERT_TIMELINE_PLOT)
        plt.close()

    # monkey-human distance plot
    if len(dmh_rows) > 0:
        dfd = pd.DataFrame(dmh_rows, columns=["frame", "D_mh"])
        plt.figure(figsize=(10, 4))
        plt.plot(dfd["frame"], dfd["D_mh"])
        plt.axhline(y=ALERT_DIST_THRESH, color="r", linestyle="--", label="Alert Threshold")
        plt.xlabel("Frame")
        plt.ylabel("Monkey-Human Distance")
        plt.title("Monkey-Human Distance Over Time")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(DMH_PLOT)
        plt.close()

    print("Done.")

if __name__ == "__main__":
    main()