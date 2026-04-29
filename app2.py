# import cv2
# import numpy as np
# import pandas as pd
# from ultralytics import YOLO

# # ================================
# # CONFIG
# # ================================
# VIDEO_PATH = "input_video.mp4"
# DEPTH_PATH = "depth_output.npz"

# OUTPUT_CSV = "D_compare_depth.csv"

# MONKEY_MODEL = "best.pt"
# PERSON_MODEL = "yolov8n.pt"

# # ================================
# # LOAD MODELS
# # ================================
# monkey_model = YOLO(MONKEY_MODEL)
# person_model = YOLO(PERSON_MODEL)

# # ================================
# # LOAD DEPTH
# # ================================
# depth_data = np.load(DEPTH_PATH)
# depth_maps = depth_data["depth"]   # shape: [frames, H, W]

# # ================================
# # VIDEO
# # ================================
# cap = cv2.VideoCapture(VIDEO_PATH)

# frame_idx = 0
# rows = []

# # ================================
# # MAIN LOOP
# # ================================
# while True:
#     ret, frame = cap.read()
#     if not ret:
#         break

#     if frame_idx >= len(depth_maps):
#         break

#     depth_map = depth_maps[frame_idx]

#     # YOLO detections
#     m_res = monkey_model.predict(frame, verbose=False)[0]
#     p_res = person_model.predict(frame, verbose=False)[0]

#     monkey_box = None
#     person_box = None

#     # get monkey
#     if m_res.boxes:
#         monkey_box = list(map(int, m_res.boxes[0].xyxy[0]))

#     # get person
#     if p_res.boxes:
#         for b in p_res.boxes:
#             if int(b.cls[0]) == 0:
#                 person_box = list(map(int, b.xyxy[0]))
#                 break

#     # ================================
#     # DEPTH DISTANCE
#     # ================================
#     D_pred = None
#     D_mh = None

#     if monkey_box is not None:
#         x1,y1,x2,y2 = monkey_box
#         cx = int((x1+x2)/2)
#         cy = int(y2)

#         # clamp
#         cx = np.clip(cx, 0, depth_map.shape[1]-1)
#         cy = np.clip(cy, 0, depth_map.shape[0]-1)

#         D_pred = float(depth_map[cy, cx])

#     if monkey_box and person_box:
#         mx,my = int((monkey_box[0]+monkey_box[2])/2), monkey_box[3]
#         px,py = int((person_box[0]+person_box[2])/2), person_box[3]

#         mx = np.clip(mx,0,depth_map.shape[1]-1)
#         my = np.clip(my,0,depth_map.shape[0]-1)
#         px = np.clip(px,0,depth_map.shape[1]-1)
#         py = np.clip(py,0,depth_map.shape[0]-1)

#         d1 = depth_map[my,mx]
#         d2 = depth_map[py,px]

#         D_mh = abs(d1 - d2)

#     rows.append({
#         "frame": frame_idx,
#         "D_pred": D_pred,
#         "D_mh": D_mh
#     })

#     frame_idx += 1

# cap.release()

# df = pd.DataFrame(rows)
# df.to_csv(OUTPUT_CSV, index=False)

# print("Saved:", OUTPUT_CSV)
# import cv2
# import json
# import numpy as np
# import pandas as pd
# from ultralytics import YOLO

# # =========================================================
# # CONFIG
# # =========================================================
# VIDEO_PATH = "input_video.mp4"
# DEPTH_PATH = "depth_output.npz"

# MONKEY_MODEL = "best.pt"
# PERSON_MODEL = "yolov8n.pt"

# # outputs
# COMPARE_DEPTH_CSV = "D_compare_depth.csv"
# DEPTH_ALERT_VIDEO = "final_output_depth.mp4"
# DEPTH_MONKEY_VIDEO = "monkey_only_depth_output.mp4"
# DEPTH_JSON = "detections_depth.json"

# # thresholds
# CONF_MONKEY = 0.25
# CONF_PERSON = 0.25
# ALERT_DIST_THRESH = 2.0

# # homography calibration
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

# CAMERA_WORLD = np.array([0.75, 6.8], dtype=np.float32)

# # =========================================================
# # HELPERS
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

# def load_depth_maps(npz_path):
#     depth_data = np.load(npz_path)
#     print("NPZ keys:", depth_data.files)

#     # handle common possible keys
#     if "depth" in depth_data.files:
#         depth_maps = depth_data["depth"]
#     elif "depths" in depth_data.files:
#         depth_maps = depth_data["depths"]
#     elif "arr_0" in depth_data.files:
#         depth_maps = depth_data["arr_0"]
#     else:
#         raise ValueError(f"No valid depth key found in NPZ. Keys: {depth_data.files}")

#     print("Depth shape before fix:", depth_maps.shape)

#     if depth_maps.ndim != 3:
#         raise ValueError(f"Expected 3D depth array, got shape {depth_maps.shape}")

#     # If stored as (H, W, T), convert to (T, H, W)
#     # Heuristic: if first dim is small and last dim is large, last dim is probably frame count
#     if depth_maps.shape[0] < 10 and depth_maps.shape[-1] > 10:
#         depth_maps = np.transpose(depth_maps, (2, 0, 1))

#     print("Depth shape after fix:", depth_maps.shape)
#     return depth_maps

# def choose_best_monkey(results):
#     candidates = []
#     if results.boxes is not None and len(results.boxes) > 0:
#         for b in results.boxes:
#             x1, y1, x2, y2 = map(int, b.xyxy[0])
#             conf = float(b.conf[0])
#             candidates.append({
#                 "bbox": [x1, y1, x2, y2],
#                 "conf": conf
#             })

#     if len(candidates) == 0:
#         return None

#     return max(candidates, key=lambda x: x["conf"])

# def choose_best_person(results):
#     candidates = []
#     if results.boxes is not None and len(results.boxes) > 0:
#         for b in results.boxes:
#             cls_id = int(b.cls[0])
#             if cls_id == 0:
#                 x1, y1, x2, y2 = map(int, b.xyxy[0])
#                 conf = float(b.conf[0])
#                 candidates.append({
#                     "bbox": [x1, y1, x2, y2],
#                     "conf": conf
#                 })

#     if len(candidates) == 0:
#         return None

#     return max(candidates, key=lambda x: x["conf"])

# # =========================================================
# # MAIN
# # =========================================================
# def main():
#     # file checks
#     if not cv2.VideoCapture(VIDEO_PATH).isOpened():
#         raise FileNotFoundError(f"Could not open video: {VIDEO_PATH}")

#     monkey_model = YOLO(MONKEY_MODEL)
#     person_model = YOLO(PERSON_MODEL)
#     H = compute_H()

#     depth_maps = load_depth_maps(DEPTH_PATH)

#     cap = cv2.VideoCapture(VIDEO_PATH)

#     width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#     height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
#     fps = cap.get(cv2.CAP_PROP_FPS)
#     if fps <= 0:
#         fps = 25.0

#     fourcc = cv2.VideoWriter_fourcc(*"mp4v")
#     out_alert = cv2.VideoWriter(DEPTH_ALERT_VIDEO, fourcc, fps, (width, height))
#     out_monkey = cv2.VideoWriter(DEPTH_MONKEY_VIDEO, fourcc, fps, (width, height))

#     rows = []
#     json_rows = []

#     frame_idx = 0

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break

#         if frame_idx >= len(depth_maps):
#             print(f"Stopping early: video frames exceeded depth frames at frame {frame_idx}")
#             break

#         frame_alert = frame.copy()
#         frame_monkey = frame.copy()

#         depth_map = depth_maps[frame_idx]

#         # resize depth map if needed
#         if depth_map.shape[0] != height or depth_map.shape[1] != width:
#             depth_map = cv2.resize(depth_map, (width, height))

#         # detections
#         m_res = monkey_model.predict(frame, conf=CONF_MONKEY, verbose=False)[0]
#         p_res = person_model.predict(frame, conf=CONF_PERSON, verbose=False)[0]

#         monkey = choose_best_monkey(m_res)
#         person = choose_best_person(p_res)

#         D_pred = None
#         D_gt = None
#         D_mh = None
#         monkey_world = None
#         human_world = None
#         alert = 0

#         if monkey is not None:
#             monkey_box = monkey["bbox"]
#             monkey_conf = monkey["conf"]

#             mx, my = bottom_center(monkey_box)
#             mx = int(np.clip(mx, 0, width - 1))
#             my = int(np.clip(my, 0, height - 1))

#             # depth-based predicted distance
#             D_pred = float(depth_map[my, mx])

#             # ground-truth calibrated camera-to-monkey
#             monkey_world = pixel_to_world(mx, my, H)
#             if monkey_world is not None:
#                 Xm, Ym = monkey_world
#                 D_gt = float(np.linalg.norm(np.array([Xm, Ym]) - CAMERA_WORLD))

#             # monkey-only video
#             draw_box(
#                 frame_monkey,
#                 monkey_box,
#                 f"Monkey {monkey_conf:.2f} | Dp={D_pred:.2f}" if D_pred is not None else f"Monkey {monkey_conf:.2f}",
#                 (0, 255, 0)
#             )

#             # alert video monkey box
#             draw_box(
#                 frame_alert,
#                 monkey_box,
#                 f"Monkey {monkey_conf:.2f} | Dp={D_pred:.2f}" if D_pred is not None else f"Monkey {monkey_conf:.2f}",
#                 (0, 255, 0)
#             )

#             if person is not None:
#                 person_box = person["bbox"]
#                 person_conf = person["conf"]

#                 px, py = bottom_center(person_box)
#                 human_world = pixel_to_world(px, py, H)

#                 if monkey_world is not None and human_world is not None:
#                     Xm, Ym = monkey_world
#                     Xp, Yp = human_world
#                     D_mh = float(np.sqrt((Xm - Xp) ** 2 + (Ym - Yp) ** 2))

#                     if D_mh < ALERT_DIST_THRESH:
#                         alert = 1

#                 draw_box(
#                     frame_alert,
#                     person_box,
#                     f"Human {person_conf:.2f} | Dmh={D_mh:.2f}" if D_mh is not None else f"Human {person_conf:.2f}",
#                     (255, 0, 0)
#                 )

#                 cv2.line(frame_alert, (mx, my), (px, py), (255, 255, 0), 2)

#             # alert label
#             if alert:
#                 cv2.putText(
#                     frame_alert,
#                     "DEPTH ALERT",
#                     (20, 40),
#                     cv2.FONT_HERSHEY_SIMPLEX,
#                     1.0,
#                     (0, 0, 255),
#                     4
#                 )

#         # frame info
#         cv2.putText(
#             frame_alert,
#             f"Frame {frame_idx}",
#             (20, height - 20),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (255, 255, 255),
#             2
#         )
#         cv2.putText(
#             frame_monkey,
#             f"Frame {frame_idx}",
#             (20, height - 20),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.6,
#             (255, 255, 255),
#             2
#         )

#         out_alert.write(frame_alert)
#         out_monkey.write(frame_monkey)

#         rows.append({
#             "frame": frame_idx,
#             "D_pred": D_pred,
#             "D_gt": D_gt,
#             "D_mh": D_mh
#         })

#         json_rows.append({
#             "frame": frame_idx,
#             "D_pred": D_pred,
#             "D_gt": D_gt,
#             "D_mh": D_mh,
#             "alert": bool(alert),
#             "monkey_world": monkey_world,
#             "human_world": human_world
#         })

#         frame_idx += 1

#     cap.release()
#     out_alert.release()
#     out_monkey.release()

#     df = pd.DataFrame(rows)
#     df = df.dropna(subset=["D_pred", "D_gt"]).copy()

#     if len(df) == 0:
#         raise ValueError("No valid rows found for depth comparison. Check video/depth alignment.")

#     df["abs_error"] = np.abs(df["D_pred"] - df["D_gt"])
#     df["sq_error"] = (df["D_pred"] - df["D_gt"]) ** 2

#     df.to_csv(COMPARE_DEPTH_CSV, index=False)

#     with open(DEPTH_JSON, "w") as f:
#         json.dump(json_rows, f, indent=4)

#     print("Saved:", COMPARE_DEPTH_CSV)
#     print("Rows:", len(df))
#     print("Saved:", DEPTH_ALERT_VIDEO)
#     print("Saved:", DEPTH_MONKEY_VIDEO)
#     print("Saved:", DEPTH_JSON)

# if __name__ == "__main__":
#     main()
import os
import json
import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO

# =========================================================
# CONFIG
# =========================================================
INPUT_VIDEO = "input_video.mp4"
INPUT_DEPTH = "depth_output.npz"

OUTPUT_MONKEY_VIDEO = "monkey_only_depth_output.mp4"
OUTPUT_ALERT_VIDEO = "final_output_depth.mp4"
OUTPUT_HEATMAP_VIDEO = "depth_heatmap_output.mp4"

OUTPUT_COMPARE_CSV = "D_compare_depth.csv"
OUTPUT_JSON = "detections_depth.json"

# ---------------------------------------------------------
# IMPORTANT:
# Put your trained monkey model path here.
# If your monkey detector is in best.pt, set it below.
# ---------------------------------------------------------
MONKEY_MODEL_PATH = "best.pt"

# YOLO COCO model for human detection
HUMAN_MODEL_PATH = "yolov8n.pt"

# COCO class id for person
PERSON_CLASS_ID = 0

# Thresholds
MONKEY_CONF = 0.25
PERSON_CONF = 0.25
ALERT_DISTANCE_THRESHOLD = 2.0  # in your proxy units

# Optional ground truth CSV (if you have one)
GROUND_TRUTH_CSV_CANDIDATES = [
    "D_compare.csv",
    "D_gt.csv"
]

# =========================================================
# HELPERS
# =========================================================
def file_exists_nonempty(path: str) -> bool:
    return os.path.exists(path) and os.path.getsize(path) > 0


def safe_remove(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def load_depth_npz(npz_path: str):
    """
    Tries to load a depth array from common .npz key names.
    Supports:
      - (T, H, W)
      - (T, H, W, 1)
      - (H, W) for single frame depth
    """
    data = np.load(npz_path, allow_pickle=True)

    possible_keys = list(data.keys())

    preferred_keys = [
        "depth",
        "depth_map",
        "depth_maps",
        "depth_pred",
        "pred_depth",
        "arr_0"
    ]

    arr = None
    for k in preferred_keys:
        if k in data:
            arr = data[k]
            break

    if arr is None and len(possible_keys) > 0:
        arr = data[possible_keys[0]]

    if arr is None:
        raise ValueError("No depth array found inside NPZ file.")

    arr = np.array(arr)

    # Normalize shapes
    if arr.ndim == 4 and arr.shape[-1] == 1:
        arr = arr[..., 0]

    if arr.ndim == 2:
        # single depth map -> treat as one-frame sequence
        arr = arr[None, ...]

    if arr.ndim != 3:
        raise ValueError(f"Unsupported depth array shape: {arr.shape}")

    return arr


def normalize_depth_to_uint8(depth_map: np.ndarray) -> np.ndarray:
    dm = np.array(depth_map, dtype=np.float32)
    dm = np.nan_to_num(dm, nan=0.0, posinf=0.0, neginf=0.0)

    dmin = dm.min()
    dmax = dm.max()

    if dmax - dmin < 1e-8:
        return np.zeros(dm.shape, dtype=np.uint8)

    norm = (dm - dmin) / (dmax - dmin)
    norm = (norm * 255).clip(0, 255).astype(np.uint8)
    return norm


def resize_depth_to_frame(depth_map: np.ndarray, frame_w: int, frame_h: int) -> np.ndarray:
    return cv2.resize(depth_map, (frame_w, frame_h), interpolation=cv2.INTER_LINEAR)


def median_depth_in_box(depth_map: np.ndarray, box):
    """
    depth_map: 2D array HxW
    box: [x1, y1, x2, y2]
    """
    if depth_map.ndim != 2:
        return None

    h, w = depth_map.shape
    x1, y1, x2, y2 = map(int, box)

    x1 = max(0, min(x1, w - 1))
    x2 = max(0, min(x2, w - 1))
    y1 = max(0, min(y1, h - 1))
    y2 = max(0, min(y2, h - 1))

    if x2 <= x1 or y2 <= y1:
        return None

    patch = depth_map[y1:y2, x1:x2]
    if patch.size == 0:
        return None

    vals = patch[np.isfinite(patch)]
    if vals.size == 0:
        return None

    return float(np.median(vals))


def box_center(box):
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def euclidean_2d(p1, p2):
    return float(np.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2))


def proxy_monkey_human_distance(monkey_box, human_box, monkey_depth=None, human_depth=None):
    """
    Simple proxy combining image-plane center distance + depth difference.
    You can tune this if needed.
    """
    mc = box_center(monkey_box)
    hc = box_center(human_box)

    img_dist = euclidean_2d(mc, hc)

    if monkey_depth is None or human_depth is None:
        return img_dist

    depth_gap = abs(monkey_depth - human_depth)

    # Proxy metric: combine both
    return float(np.sqrt(img_dist ** 2 + depth_gap ** 2))


def load_ground_truth_lookup():
    """
    Tries to build frame -> D_gt mapping from available CSVs.
    This is best-effort since your exact GT format may differ.
    """
    for csv_path in GROUND_TRUTH_CSV_CANDIDATES:
        if not file_exists_nonempty(csv_path):
            continue

        try:
            df = pd.read_csv(csv_path)

            if "frame" in df.columns and "D_gt" in df.columns:
                return dict(zip(df["frame"], df["D_gt"]))

            if "frame" in df.columns and "distance_gt" in df.columns:
                return dict(zip(df["frame"], df["distance_gt"]))

            # If D_gt.csv is just a single column
            if csv_path.endswith("D_gt.csv"):
                if "D_gt" in df.columns:
                    return dict(zip(range(len(df)), df["D_gt"]))
                elif df.shape[1] == 1:
                    return dict(zip(range(len(df)), df.iloc[:, 0]))
        except Exception:
            pass

    return {}


def draw_box(frame, box, color, label):
    x1, y1, x2, y2 = map(int, box)
    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
    cv2.putText(
        frame,
        label,
        (x1, max(20, y1 - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2
    )


# =========================================================
# DETECTION FUNCTIONS
# =========================================================
def detect_monkeys(model, frame):
    results = model.predict(frame, conf=MONKEY_CONF, verbose=False)
    boxes = []

    if not results:
        return boxes

    r = results[0]
    if r.boxes is None:
        return boxes

    for b in r.boxes:
        xyxy = b.xyxy[0].cpu().numpy().tolist()
        conf = float(b.conf[0].cpu().numpy())
        boxes.append({
            "box": xyxy,
            "conf": conf
        })

    return boxes


def detect_people(model, frame):
    results = model.predict(frame, conf=PERSON_CONF, verbose=False)
    boxes = []

    if not results:
        return boxes

    r = results[0]
    if r.boxes is None:
        return boxes

    for b in r.boxes:
        cls_id = int(b.cls[0].cpu().numpy())
        if cls_id != PERSON_CLASS_ID:
            continue

        xyxy = b.xyxy[0].cpu().numpy().tolist()
        conf = float(b.conf[0].cpu().numpy())
        boxes.append({
            "box": xyxy,
            "conf": conf
        })

    return boxes


# =========================================================
# MAIN
# =========================================================
def main():
    # Clean previous outputs
    for f in [
        OUTPUT_MONKEY_VIDEO,
        OUTPUT_ALERT_VIDEO,
        OUTPUT_HEATMAP_VIDEO,
        OUTPUT_COMPARE_CSV,
        OUTPUT_JSON
    ]:
        safe_remove(f)

    if not file_exists_nonempty(INPUT_VIDEO):
        raise FileNotFoundError(f"Missing input video: {INPUT_VIDEO}")

    if not file_exists_nonempty(INPUT_DEPTH):
        raise FileNotFoundError(f"Missing depth file: {INPUT_DEPTH}")

    if not file_exists_nonempty(MONKEY_MODEL_PATH):
        raise FileNotFoundError(
            f"Missing monkey model: {MONKEY_MODEL_PATH}\n"
            f"Set MONKEY_MODEL_PATH correctly in app2.py"
        )

    # Load models
    monkey_model = YOLO(MONKEY_MODEL_PATH)
    human_model = YOLO(HUMAN_MODEL_PATH)

    # Load depth sequence
    depth_seq = load_depth_npz(INPUT_DEPTH)

    # Load GT lookup if available
    gt_lookup = load_ground_truth_lookup()

    # Open video
    cap = cv2.VideoCapture(INPUT_VIDEO)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {INPUT_VIDEO}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps is None or fps <= 0:
        fps = 25.0

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer_monkey = cv2.VideoWriter(OUTPUT_MONKEY_VIDEO, fourcc, fps, (width, height))
    writer_alert = cv2.VideoWriter(OUTPUT_ALERT_VIDEO, fourcc, fps, (width, height))
    writer_heatmap = cv2.VideoWriter(OUTPUT_HEATMAP_VIDEO, fourcc, fps, (width, height))

    frame_idx = 0
    compare_rows = []
    detection_rows = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Get matching depth frame
        if frame_idx < len(depth_seq):
            raw_depth = depth_seq[frame_idx]
        else:
            raw_depth = depth_seq[-1]

        raw_depth = np.array(raw_depth, dtype=np.float32)
        raw_depth = np.nan_to_num(raw_depth, nan=0.0, posinf=0.0, neginf=0.0)
        depth_resized = resize_depth_to_frame(raw_depth, width, height)

        heatmap_u8 = normalize_depth_to_uint8(depth_resized)
        heatmap_bgr = cv2.applyColorMap(heatmap_u8, cv2.COLORMAP_JET)

        monkey_frame = frame.copy()
        alert_frame = frame.copy()

        monkey_boxes = detect_monkeys(monkey_model, frame)
        human_boxes = detect_people(human_model, frame)

        best_monkey_depth = None
        best_monkey_box = None

        # Draw monkey detections
        for i, det in enumerate(monkey_boxes):
            box = det["box"]
            conf = det["conf"]
            mdepth = median_depth_in_box(depth_resized, box)

            label = f"Monkey {conf:.2f}"
            if mdepth is not None:
                label += f" | depth={mdepth:.2f}"

            draw_box(monkey_frame, box, (0, 255, 0), label)
            draw_box(alert_frame, box, (0, 255, 0), label)

            if best_monkey_depth is None and mdepth is not None:
                best_monkey_depth = mdepth
                best_monkey_box = box

            detection_rows.append({
                "frame": frame_idx,
                "type": "monkey",
                "conf": conf,
                "x1": box[0],
                "y1": box[1],
                "x2": box[2],
                "y2": box[3],
                "depth": mdepth
            })

        # Draw human detections
        for i, det in enumerate(human_boxes):
            box = det["box"]
            conf = det["conf"]
            hdepth = median_depth_in_box(depth_resized, box)

            label = f"Human {conf:.2f}"
            if hdepth is not None:
                label += f" | depth={hdepth:.2f}"

            draw_box(alert_frame, box, (255, 0, 0), label)

            detection_rows.append({
                "frame": frame_idx,
                "type": "human",
                "conf": conf,
                "x1": box[0],
                "y1": box[1],
                "x2": box[2],
                "y2": box[3],
                "depth": hdepth
            })

        # Find closest monkey-human pair
        best_pair_dist = None
        best_pair = None

        for m in monkey_boxes:
            mbox = m["box"]
            mdepth = median_depth_in_box(depth_resized, mbox)

            for h in human_boxes:
                hbox = h["box"]
                hdepth = median_depth_in_box(depth_resized, hbox)

                dist = proxy_monkey_human_distance(
                    mbox, hbox,
                    monkey_depth=mdepth,
                    human_depth=hdepth
                )

                if best_pair_dist is None or dist < best_pair_dist:
                    best_pair_dist = dist
                    best_pair = (mbox, hbox, mdepth, hdepth)

        alert_flag = False

        if best_pair is not None:
            mbox, hbox, mdepth, hdepth = best_pair
            mc = box_center(mbox)
            hc = box_center(hbox)

            cv2.line(
                alert_frame,
                (int(mc[0]), int(mc[1])),
                (int(hc[0]), int(hc[1])),
                (0, 255, 255),
                2
            )

            if best_pair_dist is not None and best_pair_dist <= ALERT_DISTANCE_THRESHOLD:
                alert_flag = True
                cv2.putText(
                    alert_frame,
                    "ALERT: Monkey close to human!",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.0,
                    (0, 0, 255),
                    3
                )

            cv2.putText(
                alert_frame,
                f"D_mh={best_pair_dist:.2f}",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2
            )

        # D_pred = best monkey depth
        d_pred = best_monkey_depth
        d_gt = gt_lookup.get(frame_idx, np.nan)

        abs_error = np.nan
        if d_pred is not None and not pd.isna(d_gt):
            abs_error = abs(float(d_pred) - float(d_gt))

        compare_rows.append({
            "frame": frame_idx,
            "D_pred": float(d_pred) if d_pred is not None else np.nan,
            "D_gt": float(d_gt) if not pd.isna(d_gt) else np.nan,
            "abs_error": float(abs_error) if not pd.isna(abs_error) else np.nan,
            "D_mh": float(best_pair_dist) if best_pair_dist is not None else np.nan,
            "alert": int(alert_flag)
        })

        writer_monkey.write(monkey_frame)
        writer_alert.write(alert_frame)
        writer_heatmap.write(heatmap_bgr)

        frame_idx += 1

    cap.release()
    writer_monkey.release()
    writer_alert.release()
    writer_heatmap.release()

    pd.DataFrame(compare_rows).to_csv(OUTPUT_COMPARE_CSV, index=False)

    with open(OUTPUT_JSON, "w") as f:
        json.dump(detection_rows, f, indent=2)

    print("Done.")
    print(f"Saved: {OUTPUT_MONKEY_VIDEO}")
    print(f"Saved: {OUTPUT_ALERT_VIDEO}")
    print(f"Saved: {OUTPUT_HEATMAP_VIDEO}")
    print(f"Saved: {OUTPUT_COMPARE_CSV}")
    print(f"Saved: {OUTPUT_JSON}")


if __name__ == "__main__":
    main()