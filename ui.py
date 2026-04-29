# import os
# import shutil
# import subprocess
# import streamlit as st
# import pandas as pd

# # =========================================================
# # PAGE CONFIG
# # =========================================================
# st.set_page_config(
#     page_title="Monkey Intrusion Detection",
#     layout="wide"
# )

# # =========================================================
# # CUSTOM CSS
# # =========================================================
# st.markdown("""
# <style>
#     .main-title {
#         font-size: 42px;
#         font-weight: 700;
#         color: #1f2937;
#         margin-bottom: 10px;
#     }
#     .sub-text {
#         font-size: 18px;
#         color: #4b5563;
#         margin-bottom: 20px;
#     }
#     .metric-card {
#         padding: 18px;
#         border-radius: 14px;
#         background: #f8fafc;
#         border: 1px solid #e5e7eb;
#         text-align: center;
#     }
# </style>
# """, unsafe_allow_html=True)

# # =========================================================
# # CONFIG
# # =========================================================
# APP_SCRIPT = "app_full.py"
# INPUT_VIDEO_NAME = "input_video.mp4"
# BROWSER_VIDEO = "final_output_browser.mp4"

# RAW_VIDEO_CANDIDATES = [
#     "final_output.mp4",
#     "buffered_alert_output.mp4",
#     "output.mp4",
#     "alert_output.mp4",
#     "annotated_output.mp4"
# ]

# GRAPH_CANDIDATES = [
#     "compare.png",
#     "Dgt_vs_Dpred.png",
#     "Abs_Error.png",
#     "Scatter_Dgt_Dpred.png",
#     "Alert_Timeline.png",
#     "Monkey_Human_Distance.png",
#     "distance_plot.png",
#     "alert_plot.png"
# ]

# CSV_CANDIDATES = [
#     "D_compare.csv",
#     "D_pred.csv",
#     "D_gt.csv"
# ]

# # =========================================================
# # HELPERS
# # =========================================================
# def file_exists_nonempty(path: str) -> bool:
#     return os.path.exists(path) and os.path.getsize(path) > 0

# def find_first_existing(paths):
#     for p in paths:
#         if file_exists_nonempty(p):
#             return p
#     return None

# def ffmpeg_available():
#     return shutil.which("ffmpeg") is not None

# def run_pipeline():
#     result = subprocess.run(
#         ["python", APP_SCRIPT],
#         capture_output=True,
#         text=True
#     )
#     return result

# def reencode_video_for_browser(input_path: str, output_path: str) -> bool:
#     if not ffmpeg_available():
#         return False

#     cmd = [
#         "ffmpeg", "-y",
#         "-i", input_path,
#         "-vcodec", "libx264",
#         "-pix_fmt", "yuv420p",
#         "-movflags", "+faststart",
#         output_path
#     ]

#     try:
#         result = subprocess.run(cmd, capture_output=True, text=True)
#         return result.returncode == 0 and file_exists_nonempty(output_path)
#     except Exception:
#         return False

# def resize_video_for_ui(input_path: str, output_path: str, width=720) -> bool:
#     if not ffmpeg_available():
#         return False

#     cmd = [
#         "ffmpeg", "-y",
#         "-i", input_path,
#         "-vf", f"scale={width}:-2",
#         "-vcodec", "libx264",
#         "-pix_fmt", "yuv420p",
#         "-movflags", "+faststart",
#         output_path
#     ]

#     try:
#         result = subprocess.run(cmd, capture_output=True, text=True)
#         return result.returncode == 0 and file_exists_nonempty(output_path)
#     except Exception:
#         return False

# def show_metrics():
#     compare_csv = "D_compare.csv"

#     if not file_exists_nonempty(compare_csv):
#         st.info("No metrics file found yet.")
#         return

#     df = pd.read_csv(compare_csv)

#     mae = None
#     rmse = None
#     matched_frames = len(df)

#     if "abs_error" in df.columns:
#         mae = df["abs_error"].mean()

#     if {"D_pred", "D_gt"}.issubset(df.columns):
#         rmse = ((df["D_pred"] - df["D_gt"]) ** 2).mean() ** 0.5

#     st.subheader("Metrics")

#     c1, c2, c3 = st.columns(3)

#     with c1:
#         st.metric("Matched Frames", matched_frames)

#     with c2:
#         if mae is not None:
#             st.metric("MAE", f"{mae:.4f}")
#         else:
#             st.metric("MAE", "N/A")

#     with c3:
#         if rmse is not None:
#             st.metric("RMSE", f"{rmse:.4f}")
#         else:
#             st.metric("RMSE", "N/A")

# def show_graphs():
#     existing_graphs = [g for g in GRAPH_CANDIDATES if file_exists_nonempty(g)]

#     if not existing_graphs:
#         st.info("No graph files found yet.")
#         return

#     st.subheader("Graphs")

#     cols = st.columns(2)
#     for i, g in enumerate(existing_graphs):
#         with cols[i % 2]:
#             st.image(g, caption=g, use_container_width=True)

# def show_downloads(video_path):
#     st.subheader("Downloads")

#     c1, c2, c3, c4 = st.columns(4)

#     if file_exists_nonempty(video_path):
#         with open(video_path, "rb") as vf:
#             c1.download_button(
#                 "Download Output Video",
#                 data=vf,
#                 file_name=os.path.basename(video_path),
#                 mime="video/mp4"
#             )

#     for i, f in enumerate(CSV_CANDIDATES):
#         if file_exists_nonempty(f):
#             with open(f, "rb") as fp:
#                 [c2, c3, c4][min(i, 2)].download_button(
#                     f"Download {f}",
#                     data=fp,
#                     file_name=f,
#                     mime="text/csv"
#                 )

# def show_two_videos_side_by_side():
#     monkey_only_candidates = [
#         "monkey_only_output.mp4",
#         "monkey_detection_output.mp4",
#         "monkey_only_browser.mp4"
#     ]

#     alert_candidates = [
#         "final_output.mp4",
#         "buffered_alert_output.mp4",
#         "alert_output.mp4",
#         "final_output_browser.mp4"
#     ]

#     monkey_video = find_first_existing(monkey_only_candidates)
#     alert_video = find_first_existing(alert_candidates)

#     if monkey_video is None and alert_video is None:
#         st.error("No output videos found.")
#         return

#     st.subheader("Output Videos")

#     col1, col2 = st.columns(2)

#     with col1:
#         st.markdown("### Monkey Detection Only")
#         if monkey_video is not None:
#             with open(monkey_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Monkey-only video not found.")

#     with col2:
#         st.markdown("### Monkey-Human Alert Video")
#         if alert_video is not None:
#             with open(alert_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Alert video not found.")

# def show_logs(stdout_text, stderr_text):
#     with st.expander("Pipeline Logs", expanded=False):
#         st.text("STDOUT")
#         st.code(stdout_text if stdout_text else "No stdout")
#         st.text("STDERR")
#         st.code(stderr_text if stderr_text else "No stderr")

# # =========================================================
# # UI
# # =========================================================
# st.markdown('<div class="main-title">Monkey Intrusion Detection System</div>', unsafe_allow_html=True)
# st.markdown(
#     '<div class="sub-text">Upload a video, process it, and view the alert video, metrics, and graphs.</div>',
#     unsafe_allow_html=True
# )

# uploaded_file = st.file_uploader("Upload Video", type=["mp4", "avi", "mov", "mkv"])

# if uploaded_file is not None:
#     with open(INPUT_VIDEO_NAME, "wb") as f:
#         f.write(uploaded_file.read())

#     st.success("Video uploaded successfully.")

#     left, center, right = st.columns([1.5, 2, 1.5])
#     with center:
#         st.subheader("Uploaded Video")
#         with open(INPUT_VIDEO_NAME, "rb") as vf:
#             st.video(vf.read())

#     if st.button("Process Video", use_container_width=True):
#         if not os.path.exists(APP_SCRIPT):
#             st.error(f"`{APP_SCRIPT}` not found.")
#         else:
#             with st.spinner("Processing video... Please wait."):
#                 result = run_pipeline()

#             show_logs(result.stdout, result.stderr)

#             if result.returncode != 0:
#                 st.error("Pipeline failed. Check logs above.")
#             else:
#                 st.success("Processing completed successfully.")
#                 show_two_videos_side_by_side()
#                 show_metrics()
#                 show_graphs()

# import os
# import shutil
# import subprocess
# import streamlit as st
# import pandas as pd

# # =========================================================
# # PAGE CONFIG
# # =========================================================
# st.set_page_config(
#     page_title="Monkey Intrusion Detection System",
#     layout="wide"
# )

# # =========================================================
# # STYLE
# # =========================================================
# st.markdown("""
# <style>
#     .main-title {
#         font-size: 42px;
#         font-weight: 700;
#         color: #1f2937;
#         margin-bottom: 8px;
#     }
#     .sub-text {
#         font-size: 18px;
#         color: #4b5563;
#         margin-bottom: 24px;
#     }
# </style>
# """, unsafe_allow_html=True)

# # =========================================================
# # CONFIG
# # =========================================================
# APP_SCRIPT = "app_full.py"
# INPUT_VIDEO = "input_video.mp4"

# MONKEY_VIDEO_RAW = "monkey_only_output.mp4"
# ALERT_VIDEO_RAW = "final_output.mp4"

# MONKEY_VIDEO_BROWSER = "monkey_only_browser.mp4"
# ALERT_VIDEO_BROWSER = "final_output_browser.mp4"

# COMPARE_CSV = "D_compare.csv"
# DPRED_CSV = "D_pred.csv"
# DGT_CSV = "D_gt.csv"

# GRAPH_FILES = [
#     "compare.png",
#     "Abs_Error.png",
#     "Alert_Timeline.png",
#     "Monkey_Human_Distance.png"
# ]

# # =========================================================
# # HELPERS
# # =========================================================
# def file_exists_nonempty(path: str) -> bool:
#     return os.path.exists(path) and os.path.getsize(path) > 0

# def ffmpeg_available():
#     return shutil.which("ffmpeg") is not None

# def run_pipeline():
#     result = subprocess.run(
#         ["python", APP_SCRIPT],
#         capture_output=True,
#         text=True
#     )
#     return result

# def make_browser_video(input_path: str, output_path: str, width=720):
#     """
#     Re-encode + resize to browser-friendly MP4.
#     """
#     if not ffmpeg_available():
#         return input_path if file_exists_nonempty(input_path) else None

#     cmd = [
#         "ffmpeg", "-y",
#         "-i", input_path,
#         "-vf", f"scale={width}:-2",
#         "-vcodec", "libx264",
#         "-pix_fmt", "yuv420p",
#         "-movflags", "+faststart",
#         output_path
#     ]

#     try:
#         result = subprocess.run(cmd, capture_output=True, text=True)
#         if result.returncode == 0 and file_exists_nonempty(output_path):
#             return output_path
#         return input_path if file_exists_nonempty(input_path) else None
#     except Exception:
#         return input_path if file_exists_nonempty(input_path) else None

# def show_logs(stdout_text, stderr_text):
#     with st.expander("Pipeline Logs", expanded=False):
#         st.text("STDOUT")
#         st.code(stdout_text if stdout_text else "No stdout")
#         st.text("STDERR")
#         st.code(stderr_text if stderr_text else "No stderr")

# def show_metrics():
#     st.subheader("Metrics")

#     c1, c2, c3 = st.columns(3)

#     if file_exists_nonempty(COMPARE_CSV):
#         df = pd.read_csv(COMPARE_CSV)

#         mae = df["abs_error"].mean() if "abs_error" in df.columns else None
#         rmse = None
#         if {"D_pred", "D_gt"}.issubset(df.columns):
#             rmse = ((df["D_pred"] - df["D_gt"]) ** 2).mean() ** 0.5

#         c1.metric("Matched Frames", len(df))
#         c2.metric("MAE", f"{mae:.4f}" if mae is not None else "N/A")
#         c3.metric("RMSE", f"{rmse:.4f}" if rmse is not None else "N/A")

#         with st.expander("Comparison Table"):
#             st.dataframe(df, use_container_width=True)

#     else:
#         c1.metric("Matched Frames", "N/A")
#         c2.metric("MAE", "N/A")
#         c3.metric("RMSE", "N/A")

# def show_graphs():
#     existing = [g for g in GRAPH_FILES if file_exists_nonempty(g)]

#     if not existing:
#         st.info("No graphs found yet.")
#         return

#     st.subheader("Graphs")
#     cols = st.columns(2)

#     for i, g in enumerate(existing):
#         with cols[i % 2]:
#             st.image(g, caption=g, use_container_width=True)

# def show_downloads(monkey_video, alert_video):
#     st.subheader("Downloads")

#     cols = st.columns(5)

#     if monkey_video and file_exists_nonempty(monkey_video):
#         with open(monkey_video, "rb") as f:
#             cols[0].download_button(
#                 "Download Monkey Video",
#                 data=f,
#                 file_name=os.path.basename(monkey_video),
#                 mime="video/mp4"
#             )

#     if alert_video and file_exists_nonempty(alert_video):
#         with open(alert_video, "rb") as f:
#             cols[1].download_button(
#                 "Download Alert Video",
#                 data=f,
#                 file_name=os.path.basename(alert_video),
#                 mime="video/mp4"
#             )

#     if file_exists_nonempty(COMPARE_CSV):
#         with open(COMPARE_CSV, "rb") as f:
#             cols[2].download_button(
#                 "Download D_compare.csv",
#                 data=f,
#                 file_name=COMPARE_CSV,
#                 mime="text/csv"
#             )

#     if file_exists_nonempty(DPRED_CSV):
#         with open(DPRED_CSV, "rb") as f:
#             cols[3].download_button(
#                 "Download D_pred.csv",
#                 data=f,
#                 file_name=DPRED_CSV,
#                 mime="text/csv"
#             )

#     if file_exists_nonempty(DGT_CSV):
#         with open(DGT_CSV, "rb") as f:
#             cols[4].download_button(
#                 "Download D_gt.csv",
#                 data=f,
#                 file_name=DGT_CSV,
#                 mime="text/csv"
#             )

# def show_output_videos():
#     st.subheader("Output Videos")

#     monkey_video = None
#     alert_video = None

#     if file_exists_nonempty(MONKEY_VIDEO_RAW):
#         monkey_video = make_browser_video(MONKEY_VIDEO_RAW, MONKEY_VIDEO_BROWSER, width=640)

#     if file_exists_nonempty(ALERT_VIDEO_RAW):
#         alert_video = make_browser_video(ALERT_VIDEO_RAW, ALERT_VIDEO_BROWSER, width=640)

#     col1, col2 = st.columns(2)

#     with col1:
#         st.markdown("### Monkey Detection Only")
#         if monkey_video and file_exists_nonempty(monkey_video):
#             with open(monkey_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Monkey-only video not found.")

#     with col2:
#         st.markdown("### Monkey-Human Alert Video")
#         if alert_video and file_exists_nonempty(alert_video):
#             with open(alert_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Alert video not found.")

#     show_downloads(monkey_video, alert_video)

# # =========================================================
# # MAIN UI
# # =========================================================
# st.markdown('<div class="main-title">Monkey Intrusion Detection System</div>', unsafe_allow_html=True)
# st.markdown(
#     '<div class="sub-text">Upload a video, run the pipeline, and view monkey-only detection, buffered alerts, graphs, and metrics.</div>',
#     unsafe_allow_html=True
# )

# uploaded_file = st.file_uploader("Upload Video", type=["mp4", "avi", "mov", "mkv"])

# if uploaded_file is not None:
#     with open(INPUT_VIDEO, "wb") as f:
#         f.write(uploaded_file.read())

#     st.success("Video uploaded successfully.")

#     left, center, right = st.columns([1.5, 2, 1.5])
#     with center:
#         st.subheader("Uploaded Video")
#         with open(INPUT_VIDEO, "rb") as vf:
#             st.video(vf.read())

#     if st.button("Process Video", use_container_width=True):
#         if not os.path.exists(APP_SCRIPT):
#             st.error(f"`{APP_SCRIPT}` not found.")
#         else:
#             with st.spinner("Processing video... Please wait."):
#                 result = run_pipeline()

#             show_logs(result.stdout, result.stderr)

#             if result.returncode != 0:
#                 st.error("Pipeline failed. Check logs above.")
#             else:
#                 st.success("Processing completed successfully.")

#                 if not ffmpeg_available():
#                     st.warning("ffmpeg not found. Raw MP4 files may not play properly in browser. Install ffmpeg for reliable video playback.")

#                 show_output_videos()
#                 show_metrics()
#                 show_graphs()

# page = st.sidebar.radio("Navigate", ["Processing", "Comparison"])
# import os
# import shutil
# import subprocess
# import streamlit as st
# import pandas as pd

# # =========================================================
# # PAGE CONFIG
# # =========================================================
# st.set_page_config(
#     page_title="Monkey Intrusion Detection System",
#     layout="wide"
# )

# # =========================================================
# # STYLE
# # =========================================================
# st.markdown("""
# <style>
#     .main-title {
#         font-size: 42px;
#         font-weight: 700;
#         color: #1f2937;
#         margin-bottom: 8px;
#     }
#     .sub-text {
#         font-size: 18px;
#         color: #4b5563;
#         margin-bottom: 24px;
#     }
# </style>
# """, unsafe_allow_html=True)

# # =========================================================
# # CONFIG
# # =========================================================
# APP_SCRIPT = "app_full.py"
# INPUT_VIDEO = "input_video.mp4"

# MONKEY_VIDEO_RAW = "monkey_only_output.mp4"
# ALERT_VIDEO_RAW = "final_output.mp4"

# MONKEY_VIDEO_BROWSER = "monkey_only_browser.mp4"
# ALERT_VIDEO_BROWSER = "final_output_browser.mp4"

# COMPARE_CSV = "D_compare.csv"
# DPRED_CSV = "D_pred.csv"
# DGT_CSV = "D_gt.csv"

# GRAPH_FILES = [
#     "compare.png",
#     "Abs_Error.png",
#     "Alert_Timeline.png",
#     "Monkey_Human_Distance.png"
# ]

# ALL_OUTPUT_FILES = [
#     INPUT_VIDEO,
#     MONKEY_VIDEO_RAW,
#     ALERT_VIDEO_RAW,
#     MONKEY_VIDEO_BROWSER,
#     ALERT_VIDEO_BROWSER,
#     COMPARE_CSV,
#     DPRED_CSV,
#     DGT_CSV,
#     "detections.json",
#     "compare.png",
#     "Abs_Error.png",
#     "Alert_Timeline.png",
#     "Monkey_Human_Distance.png"
# ]

# # =========================================================
# # SESSION STATE
# # =========================================================
# if "processed" not in st.session_state:
#     st.session_state.processed = False

# # =========================================================
# # HELPERS
# # =========================================================
# def file_exists_nonempty(path: str) -> bool:
#     return os.path.exists(path) and os.path.getsize(path) > 0

# def ffmpeg_available():
#     return shutil.which("ffmpeg") is not None

# def run_pipeline():
#     result = subprocess.run(
#         ["python", APP_SCRIPT],
#         capture_output=True,
#         text=True
#     )
#     return result

# def make_browser_video(input_path: str, output_path: str, width=640):
#     if not file_exists_nonempty(input_path):
#         return None

#     if not ffmpeg_available():
#         return input_path

#     cmd = [
#         "ffmpeg", "-y",
#         "-i", input_path,
#         "-vf", f"scale={width}:-2",
#         "-vcodec", "libx264",
#         "-pix_fmt", "yuv420p",
#         "-movflags", "+faststart",
#         output_path
#     ]

#     try:
#         result = subprocess.run(cmd, capture_output=True, text=True)
#         if result.returncode == 0 and file_exists_nonempty(output_path):
#             return output_path
#         return input_path
#     except Exception:
#         return input_path

# def show_logs(stdout_text, stderr_text):
#     with st.expander("Pipeline Logs", expanded=False):
#         st.text("STDOUT")
#         st.code(stdout_text if stdout_text else "No stdout")
#         st.text("STDERR")
#         st.code(stderr_text if stderr_text else "No stderr")

# def show_metrics():
#     st.subheader("Metrics")

#     c1, c2, c3 = st.columns(3)

#     if file_exists_nonempty(COMPARE_CSV):
#         df = pd.read_csv(COMPARE_CSV)

#         mae = df["abs_error"].mean() if "abs_error" in df.columns else None
#         rmse = None
#         if {"D_pred", "D_gt"}.issubset(df.columns):
#             rmse = ((df["D_pred"] - df["D_gt"]) ** 2).mean() ** 0.5

#         c1.metric("Matched Frames", len(df))
#         c2.metric("MAE", f"{mae:.4f}" if mae is not None else "N/A")
#         c3.metric("RMSE", f"{rmse:.4f}" if rmse is not None else "N/A")

#         with st.expander("Comparison Table"):
#             st.dataframe(df, use_container_width=True)
#     else:
#         c1.metric("Matched Frames", "N/A")
#         c2.metric("MAE", "N/A")
#         c3.metric("RMSE", "N/A")

# def show_graphs():
#     existing = [g for g in GRAPH_FILES if file_exists_nonempty(g)]

#     if not existing:
#         st.info("No graphs found yet.")
#         return

#     st.subheader("Graphs")
#     cols = st.columns(2)

#     for i, g in enumerate(existing):
#         with cols[i % 2]:
#             st.image(g, caption=g, use_container_width=True)

# def show_downloads(monkey_video, alert_video):
#     st.subheader("Downloads")

#     cols = st.columns(5)

#     if monkey_video and file_exists_nonempty(monkey_video):
#         with open(monkey_video, "rb") as f:
#             cols[0].download_button(
#                 "Download Monkey Video",
#                 data=f,
#                 file_name=os.path.basename(monkey_video),
#                 mime="video/mp4"
#             )

#     if alert_video and file_exists_nonempty(alert_video):
#         with open(alert_video, "rb") as f:
#             cols[1].download_button(
#                 "Download Alert Video",
#                 data=f,
#                 file_name=os.path.basename(alert_video),
#                 mime="video/mp4"
#             )

#     if file_exists_nonempty(COMPARE_CSV):
#         with open(COMPARE_CSV, "rb") as f:
#             cols[2].download_button(
#                 "Download D_compare.csv",
#                 data=f,
#                 file_name=COMPARE_CSV,
#                 mime="text/csv"
#             )

#     if file_exists_nonempty(DPRED_CSV):
#         with open(DPRED_CSV, "rb") as f:
#             cols[3].download_button(
#                 "Download D_pred.csv",
#                 data=f,
#                 file_name=DPRED_CSV,
#                 mime="text/csv"
#             )

#     if file_exists_nonempty(DGT_CSV):
#         with open(DGT_CSV, "rb") as f:
#             cols[4].download_button(
#                 "Download D_gt.csv",
#                 data=f,
#                 file_name=DGT_CSV,
#                 mime="text/csv"
#             )

# def show_output_videos():
#     st.subheader("Output Videos")

#     monkey_video = None
#     alert_video = None

#     if file_exists_nonempty(MONKEY_VIDEO_RAW):
#         monkey_video = make_browser_video(MONKEY_VIDEO_RAW, MONKEY_VIDEO_BROWSER, width=640)

#     if file_exists_nonempty(ALERT_VIDEO_RAW):
#         alert_video = make_browser_video(ALERT_VIDEO_RAW, ALERT_VIDEO_BROWSER, width=640)

#     col1, col2 = st.columns(2)

#     with col1:
#         st.markdown("### Monkey Detection Only")
#         if monkey_video and file_exists_nonempty(monkey_video):
#             with open(monkey_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Monkey-only video not found.")

#     with col2:
#         st.markdown("### Monkey-Human Alert Video")
#         if alert_video and file_exists_nonempty(alert_video):
#             with open(alert_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Alert video not found.")

#     show_downloads(monkey_video, alert_video)

# def clear_outputs():
#     for f in ALL_OUTPUT_FILES:
#         if os.path.exists(f):
#             try:
#                 os.remove(f)
#             except Exception:
#                 pass

# # =========================================================
# # MAIN UI
# # =========================================================
# st.markdown('<div class="main-title">Monkey Intrusion Detection System</div>', unsafe_allow_html=True)
# st.markdown(
#     '<div class="sub-text">Upload a video, run the pipeline, and view monkey-only detection, buffered alerts, graphs, and metrics.</div>',
#     unsafe_allow_html=True
# )

# uploaded_file = st.file_uploader("Upload Video", type=["mp4", "avi", "mov", "mkv"], key="uploader")

# if uploaded_file is not None:
#     with open(INPUT_VIDEO, "wb") as f:
#         f.write(uploaded_file.read())

#     st.success("Video uploaded successfully.")

#     left, center, right = st.columns([1.5, 2, 1.5])
#     with center:
#         st.subheader("Uploaded Video")
#         with open(INPUT_VIDEO, "rb") as vf:
#             st.video(vf.read())

#     if st.button("Process Video", use_container_width=True):
#         if not os.path.exists(APP_SCRIPT):
#             st.error(f"`{APP_SCRIPT}` not found.")
#         else:
#             with st.spinner("Processing video... Please wait."):
#                 result = run_pipeline()

#             show_logs(result.stdout, result.stderr)

#             if result.returncode != 0:
#                 st.error("Pipeline failed. Check logs above.")
#             else:
#                 st.session_state.processed = True
#                 st.success("Processing completed successfully.")

# if st.session_state.processed:
#     if not ffmpeg_available():
#         st.warning("ffmpeg not found. Raw MP4 files may not play properly in browser. Install ffmpeg for better playback.")

#     show_output_videos()
#     show_metrics()
#     show_graphs()

#     st.write("---")
#     if st.button("Upload Another Video", use_container_width=True):
#         clear_outputs()
#         st.session_state.processed = False
#         st.rerun()

# import os
# import shutil
# import subprocess
# import streamlit as st
# import pandas as pd
# import matplotlib.pyplot as plt

# # =========================================================
# # PAGE CONFIG
# # =========================================================
# st.set_page_config(
#     page_title="Monkey Intrusion Detection System",
#     layout="wide"
# )

# # =========================================================
# # STYLE
# # =========================================================
# st.markdown("""
# <style>
#     .main-title {
#         font-size: 40px;
#         font-weight: 700;
#         color: #1f2937;
#         margin-bottom: 8px;
#     }
#     .sub-text {
#         font-size: 17px;
#         color: #4b5563;
#         margin-bottom: 18px;
#     }
# </style>
# """, unsafe_allow_html=True)

# # =========================================================
# # CONFIG
# # =========================================================
# APP_YOLO = "app_full.py"
# APP_DEPTH = "app2.py"

# INPUT_VIDEO = "input_video.mp4"
# INPUT_DEPTH = "depth_output.npz"

# # YOLO-only outputs
# MONKEY_VIDEO_RAW = "monkey_only_output.mp4"
# ALERT_VIDEO_RAW = "final_output.mp4"
# MONKEY_VIDEO_BROWSER = "monkey_only_browser.mp4"
# ALERT_VIDEO_BROWSER = "final_output_browser.mp4"

# # CSVs
# YOLO_COMPARE_CSV = "D_compare.csv"
# YOLO_DPRED_CSV = "D_pred.csv"
# YOLO_DGT_CSV = "D_gt.csv"
# DEPTH_COMPARE_CSV = "D_compare_depth.csv"

# # plots from app.py
# GRAPH_FILES = [
#     "compare.png",
#     "Abs_Error.png",
#     "Alert_Timeline.png",
#     "Monkey_Human_Distance.png"
# ]

# # files to clear on reset
# ALL_OUTPUT_FILES = [
#     INPUT_VIDEO,
#     INPUT_DEPTH,
#     MONKEY_VIDEO_RAW,
#     ALERT_VIDEO_RAW,
#     MONKEY_VIDEO_BROWSER,
#     ALERT_VIDEO_BROWSER,
#     YOLO_COMPARE_CSV,
#     YOLO_DPRED_CSV,
#     YOLO_DGT_CSV,
#     DEPTH_COMPARE_CSV,
#     "detections.json",
#     "compare.png",
#     "Abs_Error.png",
#     "Alert_Timeline.png",
#     "Monkey_Human_Distance.png"
# ]

# # =========================================================
# # SESSION STATE
# # =========================================================
# if "yolo_done" not in st.session_state:
#     st.session_state.yolo_done = False

# if "depth_done" not in st.session_state:
#     st.session_state.depth_done = False

# # =========================================================
# # HELPERS
# # =========================================================
# def file_exists_nonempty(path: str) -> bool:
#     return os.path.exists(path) and os.path.getsize(path) > 0

# def ffmpeg_available():
#     return shutil.which("ffmpeg") is not None

# def make_browser_video(input_path: str, output_path: str, width=640):
#     """
#     Re-encode + resize for browser-friendly playback.
#     """
#     if not file_exists_nonempty(input_path):
#         return None

#     if not ffmpeg_available():
#         return input_path

#     cmd = [
#         "ffmpeg", "-y",
#         "-i", input_path,
#         "-vf", f"scale={width}:-2",
#         "-vcodec", "libx264",
#         "-pix_fmt", "yuv420p",
#         "-movflags", "+faststart",
#         output_path
#     ]

#     try:
#         result = subprocess.run(cmd, capture_output=True, text=True)
#         if result.returncode == 0 and file_exists_nonempty(output_path):
#             return output_path
#         return input_path
#     except Exception:
#         return input_path

# def run_python_script(script_name):
#     result = subprocess.run(
#         ["python", script_name],
#         capture_output=True,
#         text=True
#     )
#     return result

# def show_logs(title, stdout_text, stderr_text):
#     with st.expander(title, expanded=False):
#         st.text("STDOUT")
#         st.code(stdout_text if stdout_text else "No stdout")
#         st.text("STDERR")
#         st.code(stderr_text if stderr_text else "No stderr")

# def clear_outputs():
#     for f in ALL_OUTPUT_FILES:
#         if os.path.exists(f):
#             try:
#                 os.remove(f)
#             except Exception:
#                 pass

# def show_processing_videos():
#     st.subheader("Output Videos")

#     monkey_video = None
#     alert_video = None

#     if file_exists_nonempty(MONKEY_VIDEO_RAW):
#         monkey_video = make_browser_video(MONKEY_VIDEO_RAW, MONKEY_VIDEO_BROWSER, width=640)

#     if file_exists_nonempty(ALERT_VIDEO_RAW):
#         alert_video = make_browser_video(ALERT_VIDEO_RAW, ALERT_VIDEO_BROWSER, width=640)

#     col1, col2 = st.columns(2)

#     with col1:
#         st.markdown("### Monkey Detection Only")
#         if monkey_video and file_exists_nonempty(monkey_video):
#             with open(monkey_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Monkey-only video not found.")

#     with col2:
#         st.markdown("### Monkey-Human Alert Video")
#         if alert_video and file_exists_nonempty(alert_video):
#             with open(alert_video, "rb") as vf:
#                 st.video(vf.read())
#         else:
#             st.info("Alert video not found.")

# def show_yolo_metrics():
#     if not file_exists_nonempty(YOLO_COMPARE_CSV):
#         st.info("YOLO-only metrics not found yet.")
#         return

#     df = pd.read_csv(YOLO_COMPARE_CSV)

#     mae = df["abs_error"].mean() if "abs_error" in df.columns else None
#     rmse = None
#     if {"D_pred", "D_gt"}.issubset(df.columns):
#         rmse = ((df["D_pred"] - df["D_gt"]) ** 2).mean() ** 0.5

#     st.subheader("YOLO-only Metrics")
#     c1, c2, c3 = st.columns(3)
#     c1.metric("Matched Frames", len(df))
#     c2.metric("MAE", f"{mae:.4f}" if mae is not None else "N/A")
#     c3.metric("RMSE", f"{rmse:.4f}" if rmse is not None else "N/A")

# def show_yolo_graphs():
#     existing = [g for g in GRAPH_FILES if file_exists_nonempty(g)]
#     if not existing:
#         st.info("YOLO-only graphs not found yet.")
#         return

#     st.subheader("YOLO-only Graphs")
#     cols = st.columns(2)
#     for i, g in enumerate(existing):
#         with cols[i % 2]:
#             st.image(g, caption=g, use_container_width=True)

# def show_downloads():
#     st.subheader("Downloads")
#     cols = st.columns(4)

#     if file_exists_nonempty(MONKEY_VIDEO_RAW):
#         with open(MONKEY_VIDEO_RAW, "rb") as f:
#             cols[0].download_button(
#                 "Download Monkey Video",
#                 data=f,
#                 file_name=MONKEY_VIDEO_RAW,
#                 mime="video/mp4"
#             )

#     if file_exists_nonempty(ALERT_VIDEO_RAW):
#         with open(ALERT_VIDEO_RAW, "rb") as f:
#             cols[1].download_button(
#                 "Download Alert Video",
#                 data=f,
#                 file_name=ALERT_VIDEO_RAW,
#                 mime="video/mp4"
#             )

#     if file_exists_nonempty(YOLO_COMPARE_CSV):
#         with open(YOLO_COMPARE_CSV, "rb") as f:
#             cols[2].download_button(
#                 "Download YOLO Compare CSV",
#                 data=f,
#                 file_name=YOLO_COMPARE_CSV,
#                 mime="text/csv"
#             )

#     if file_exists_nonempty(DEPTH_COMPARE_CSV):
#         with open(DEPTH_COMPARE_CSV, "rb") as f:
#             cols[3].download_button(
#                 "Download Depth Compare CSV",
#                 data=f,
#                 file_name=DEPTH_COMPARE_CSV,
#                 mime="text/csv"
#             )

# def show_comparison_dashboard():
#     st.subheader("YOLO-only vs YOLO+Depth Comparison")

#     if not file_exists_nonempty(YOLO_COMPARE_CSV):
#         st.error("YOLO-only comparison file not found. Run app.py first.")
#         return

#     df_yolo = pd.read_csv(YOLO_COMPARE_CSV)
#     df_depth = None

#     if file_exists_nonempty(DEPTH_COMPARE_CSV):
#         df_depth = pd.read_csv(DEPTH_COMPARE_CSV)

#     # -----------------------------------
#     # Graph 1: D_pred comparison
#     # -----------------------------------
#     st.markdown("### Camera-to-Monkey Distance")

#     fig1 = plt.figure(figsize=(10, 5))
#     plt.plot(df_yolo["frame"], df_yolo["D_gt"], label="D_gt", linewidth=2)
#     plt.plot(df_yolo["frame"], df_yolo["D_pred"], label="YOLO D_pred", linewidth=2)

#     if df_depth is not None and {"frame", "D_pred"}.issubset(df_depth.columns):
#         plt.plot(df_depth["frame"], df_depth["D_pred"], label="YOLO+Depth D_pred", linewidth=2)

#     plt.xlabel("Frame")
#     plt.ylabel("Distance")
#     plt.title("D_pred vs D_gt")
#     plt.legend()
#     plt.grid(True)
#     st.pyplot(fig1)
#     plt.close(fig1)

#     # -----------------------------------
#     # Graph 2: Monkey-human distance
#     # -----------------------------------
#     if "D_mh" in df_yolo.columns:
#         st.markdown("### Monkey-Human Distance")

#         fig2 = plt.figure(figsize=(10, 5))
#         plt.plot(df_yolo["frame"], df_yolo["D_mh"], label="YOLO D_mh", linewidth=2)

#         if df_depth is not None and "D_mh" in df_depth.columns:
#             plt.plot(df_depth["frame"], df_depth["D_mh"], label="YOLO+Depth D_mh", linewidth=2)

#         plt.axhline(y=2.0, color='r', linestyle='--', label="Alert Threshold")
#         plt.xlabel("Frame")
#         plt.ylabel("Distance")
#         plt.title("Monkey-Human Distance Comparison")
#         plt.legend()
#         plt.grid(True)
#         st.pyplot(fig2)
#         plt.close(fig2)

#     # -----------------------------------
#     # Metrics table
#     # -----------------------------------
#     st.markdown("### Metrics Comparison")

#     rows = []

#     mae_y = df_yolo["abs_error"].mean() if "abs_error" in df_yolo.columns else None
#     rmse_y = None
#     if {"D_pred", "D_gt"}.issubset(df_yolo.columns):
#         rmse_y = ((df_yolo["D_pred"] - df_yolo["D_gt"]) ** 2).mean() ** 0.5

#     rows.append({
#         "Model": "YOLO-only",
#         "Frames": len(df_yolo),
#         "MAE": mae_y,
#         "RMSE": rmse_y
#     })

#     if df_depth is not None:
#         mae_d = df_depth["abs_error"].mean() if "abs_error" in df_depth.columns else None
#         rmse_d = None
#         if {"D_pred", "D_gt"}.issubset(df_depth.columns):
#             rmse_d = ((df_depth["D_pred"] - df_depth["D_gt"]) ** 2).mean() ** 0.5

#         rows.append({
#             "Model": "YOLO+Depth",
#             "Frames": len(df_depth),
#             "MAE": mae_d,
#             "RMSE": rmse_d
#         })

#     df_metrics = pd.DataFrame(rows)
#     st.dataframe(df_metrics, use_container_width=True)

#     # -----------------------------------
#     # CSV previews
#     # -----------------------------------
#     st.markdown("### CSV Preview")

#     c1, c2 = st.columns(2)

#     with c1:
#         st.markdown("#### YOLO-only")
#         st.dataframe(df_yolo.head(20), use_container_width=True)

#     with c2:
#         st.markdown("#### YOLO+Depth")
#         if df_depth is not None:
#             st.dataframe(df_depth.head(20), use_container_width=True)
#         else:
#             st.info("Depth comparison file not found.")

#     # -----------------------------------
#     # Interpretation
#     # -----------------------------------
#     st.markdown("### Interpretation")
#     st.markdown("""
# - **YOLO-only** uses bounding-box geometry and calibration, so it is faster and more deployment-friendly.
# - **YOLO+Depth** uses the uploaded precomputed `.npz` file, so it avoids heavy live depth inference while still showing the depth-based method.
# - Comparing **MAE** and **RMSE** helps evaluate whether adding depth improves camera-to-monkey distance estimation.
# """)

# # =========================================================
# # MAIN LAYOUT
# # =========================================================
# st.markdown('<div class="main-title">Monkey Intrusion Detection System</div>', unsafe_allow_html=True)
# st.markdown(
#     '<div class="sub-text">Upload a video, optionally upload a precomputed depth .npz file, then process and compare YOLO-only vs YOLO+Depth.</div>',
#     unsafe_allow_html=True
# )

# page = st.sidebar.radio("Navigate", ["Processing", "Comparison"])

# # =========================================================
# # PROCESSING PAGE
# # =========================================================
# if page == "Processing":
#     video_file = st.file_uploader("Upload Video", type=["mp4", "avi", "mov", "mkv"], key="video_upload")
#     depth_file = st.file_uploader("Upload Depth NPZ (optional)", type=["npz"], key="depth_upload")

#     if video_file is not None:
#         with open(INPUT_VIDEO, "wb") as f:
#             f.write(video_file.read())
#         st.success("Video uploaded successfully.")

#         left, center, right = st.columns([1.5, 2, 1.5])
#         with center:
#             st.subheader("Uploaded Video")
#             with open(INPUT_VIDEO, "rb") as vf:
#                 st.video(vf.read())

#     if depth_file is not None:
#         with open(INPUT_DEPTH, "wb") as f:
#             f.write(depth_file.read())
#         st.success("Depth NPZ uploaded successfully.")

#     c1, c2 = st.columns(2)

#     if c1.button("Run YOLO-only Pipeline", use_container_width=True):
#         if not os.path.exists(APP_YOLO):
#             st.error(f"{APP_YOLO} not found.")
#         elif not file_exists_nonempty(INPUT_VIDEO):
#             st.error("Please upload a video first.")
#         else:
#             with st.spinner("Running YOLO-only pipeline..."):
#                 result = run_python_script(APP_YOLO)

#             show_logs("YOLO-only Logs", result.stdout, result.stderr)

#             if result.returncode != 0:
#                 st.error("YOLO-only pipeline failed.")
#             else:
#                 st.session_state.yolo_done = True
#                 st.success("YOLO-only pipeline completed.")

#     if c2.button("Run YOLO+Depth Pipeline", use_container_width=True):
#         if not os.path.exists(APP_DEPTH):
#             st.error(f"{APP_DEPTH} not found.")
#         elif not file_exists_nonempty(INPUT_VIDEO):
#             st.error("Please upload a video first.")
#         elif not file_exists_nonempty(INPUT_DEPTH):
#             st.error("Please upload the depth .npz file first.")
#         else:
#             with st.spinner("Running YOLO+Depth pipeline..."):
#                 result = run_python_script(APP_DEPTH)

#             show_logs("YOLO+Depth Logs", result.stdout, result.stderr)

#             if result.returncode != 0:
#                 st.error("YOLO+Depth pipeline failed.")
#             else:
#                 st.session_state.depth_done = True
#                 st.success("YOLO+Depth pipeline completed.")

#     if st.session_state.yolo_done:
#         if not ffmpeg_available():
#             st.warning("ffmpeg not found. Processed videos may not play properly in browser. Install ffmpeg for reliable playback.")

#         show_processing_videos()
#         show_yolo_metrics()
#         show_yolo_graphs()
#         show_downloads()

#     st.write("---")
#     if st.button("Upload Another Video", use_container_width=True):
#         clear_outputs()
#         st.session_state.yolo_done = False
#         st.session_state.depth_done = False
#         st.rerun()

# # =========================================================
# # COMPARISON PAGE
# # =========================================================
# if page == "Comparison":
#     show_comparison_dashboard()
import os
import shutil
import subprocess
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="Monkey Intrusion Detection System",
    layout="wide"
)

# =========================================================
# STYLE
# =========================================================
st.markdown("""
<style>
    .main-title {
        font-size: 40px;
        font-weight: 700;
        color: #1f2937;
        margin-bottom: 8px;
    }
    .sub-text {
        font-size: 17px;
        color: #4b5563;
        margin-bottom: 18px;
    }
</style>
""", unsafe_allow_html=True)

# =========================================================
# CONFIG
# =========================================================
APP_YOLO = "app_full.py"
APP_DEPTH = "app2.py"

INPUT_VIDEO = "input_video.mp4"
INPUT_DEPTH = "depth_output.npz"

# YOLO-only videos
YOLO_MONKEY_VIDEO_RAW = "monkey_only_output.mp4"
YOLO_ALERT_VIDEO_RAW = "final_output.mp4"
YOLO_MONKEY_VIDEO_BROWSER = "monkey_only_browser.mp4"
YOLO_ALERT_VIDEO_BROWSER = "final_output_browser.mp4"

# YOLO+Depth videos
DEPTH_MONKEY_VIDEO_RAW = "monkey_only_depth_output.mp4"
DEPTH_ALERT_VIDEO_RAW = "final_output_depth.mp4"
DEPTH_HEATMAP_VIDEO_RAW = "depth_heatmap_output.mp4"

DEPTH_MONKEY_VIDEO_BROWSER = "monkey_only_depth_browser.mp4"
DEPTH_ALERT_VIDEO_BROWSER = "final_output_depth_browser.mp4"
DEPTH_HEATMAP_VIDEO_BROWSER = "depth_heatmap_browser.mp4"

# CSVs
YOLO_COMPARE_CSV = "D_compare.csv"
YOLO_DPRED_CSV = "D_pred.csv"
YOLO_DGT_CSV = "D_gt.csv"
DEPTH_COMPARE_CSV = "D_compare_depth.csv"

# graphs from YOLO-only app.py
GRAPH_FILES = [
    "compare.png",
    "Abs_Error.png",
    "Alert_Timeline.png",
    "Monkey_Human_Distance.png"
]

ALL_OUTPUT_FILES = [
    INPUT_VIDEO,
    INPUT_DEPTH,

    YOLO_MONKEY_VIDEO_RAW,
    YOLO_ALERT_VIDEO_RAW,
    YOLO_MONKEY_VIDEO_BROWSER,
    YOLO_ALERT_VIDEO_BROWSER,

    DEPTH_MONKEY_VIDEO_RAW,
    DEPTH_ALERT_VIDEO_RAW,
    DEPTH_HEATMAP_VIDEO_RAW,
    DEPTH_MONKEY_VIDEO_BROWSER,
    DEPTH_ALERT_VIDEO_BROWSER,
    DEPTH_HEATMAP_VIDEO_BROWSER,

    YOLO_COMPARE_CSV,
    YOLO_DPRED_CSV,
    YOLO_DGT_CSV,
    DEPTH_COMPARE_CSV,

    "detections.json",
    "detections_depth.json",
    "compare.png",
    "Abs_Error.png",
    "Alert_Timeline.png",
    "Monkey_Human_Distance.png"
]

# =========================================================
# SESSION STATE
# =========================================================
if "yolo_done" not in st.session_state:
    st.session_state.yolo_done = False

if "depth_done" not in st.session_state:
    st.session_state.depth_done = False

# =========================================================
# HELPERS
# =========================================================
def file_exists_nonempty(path: str) -> bool:
    return os.path.exists(path) and os.path.getsize(path) > 0

def ffmpeg_available():
    return shutil.which("ffmpeg") is not None

def make_browser_video(input_path: str, output_path: str, width=640):
    if not file_exists_nonempty(input_path):
        return None

    if not ffmpeg_available():
        return input_path

    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-vf", f"scale={width}:-2",
        "-vcodec", "libx264",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        output_path
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0 and file_exists_nonempty(output_path):
            return output_path
        return input_path
    except Exception:
        return input_path

def run_python_script(script_name):
    result = subprocess.run(
        ["python", script_name],
        capture_output=True,
        text=True
    )
    return result

def show_logs(title, stdout_text, stderr_text):
    with st.expander(title, expanded=False):
        st.text("STDOUT")
        st.code(stdout_text if stdout_text else "No stdout")
        st.text("STDERR")
        st.code(stderr_text if stderr_text else "No stderr")

def clear_outputs():
    for f in ALL_OUTPUT_FILES:
        if os.path.exists(f):
            try:
                os.remove(f)
            except Exception:
                pass

# =========================================================
# VIDEO SECTIONS
# =========================================================
def show_yolo_videos():
    st.subheader("YOLO-only Output Videos")

    monkey_video = None
    alert_video = None

    if file_exists_nonempty(YOLO_MONKEY_VIDEO_RAW):
        monkey_video = make_browser_video(
            YOLO_MONKEY_VIDEO_RAW,
            YOLO_MONKEY_VIDEO_BROWSER,
            width=640
        )

    if file_exists_nonempty(YOLO_ALERT_VIDEO_RAW):
        alert_video = make_browser_video(
            YOLO_ALERT_VIDEO_RAW,
            YOLO_ALERT_VIDEO_BROWSER,
            width=640
        )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Monkey Detection Only")
        if monkey_video and file_exists_nonempty(monkey_video):
            with open(monkey_video, "rb") as vf:
                st.video(vf.read())
        else:
            st.info("YOLO monkey-only video not found.")

    with col2:
        st.markdown("### Monkey-Human Alert Video")
        if alert_video and file_exists_nonempty(alert_video):
            with open(alert_video, "rb") as vf:
                st.video(vf.read())
        else:
            st.info("YOLO alert video not found.")

def show_depth_videos():
    st.subheader("YOLO+Depth Output Videos")

    monkey_video = None
    alert_video = None
    heatmap_video = None

    if file_exists_nonempty(DEPTH_MONKEY_VIDEO_RAW):
        monkey_video = make_browser_video(
            DEPTH_MONKEY_VIDEO_RAW,
            DEPTH_MONKEY_VIDEO_BROWSER,
            width=640
        )

    if file_exists_nonempty(DEPTH_ALERT_VIDEO_RAW):
        alert_video = make_browser_video(
            DEPTH_ALERT_VIDEO_RAW,
            DEPTH_ALERT_VIDEO_BROWSER,
            width=640
        )

    if file_exists_nonempty(DEPTH_HEATMAP_VIDEO_RAW):
        heatmap_video = make_browser_video(
            DEPTH_HEATMAP_VIDEO_RAW,
            DEPTH_HEATMAP_VIDEO_BROWSER,
            width=640
        )

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Depth Monkey Detection")
        if monkey_video and file_exists_nonempty(monkey_video):
            with open(monkey_video, "rb") as vf:
                st.video(vf.read())
        else:
            st.info("YOLO+Depth monkey-only video not found.")

    with col2:
        st.markdown("### Depth Alert Video")
        if alert_video and file_exists_nonempty(alert_video):
            with open(alert_video, "rb") as vf:
                st.video(vf.read())
        else:
            st.info("YOLO+Depth alert video not found.")

    st.markdown("### Depth Heatmap Video")
    if heatmap_video and file_exists_nonempty(heatmap_video):
        left, center, right = st.columns([1.5, 2, 1.5])
        with center:
            with open(heatmap_video, "rb") as vf:
                st.video(vf.read())
    else:
        st.info("Depth heatmap video not found.")

# =========================================================
# METRICS / GRAPHS
# =========================================================
def show_yolo_metrics():
    if not file_exists_nonempty(YOLO_COMPARE_CSV):
        st.info("YOLO-only metrics not found yet.")
        return

    df = pd.read_csv(YOLO_COMPARE_CSV)

    mae = df["abs_error"].mean() if "abs_error" in df.columns else None
    rmse = None
    if {"D_pred", "D_gt"}.issubset(df.columns):
        rmse = ((df["D_pred"] - df["D_gt"]) ** 2).mean() ** 0.5

    st.subheader("YOLO-only Metrics")
    c1, c2, c3 = st.columns(3)
    c1.metric("Matched Frames", len(df))
    c2.metric("MAE", f"{mae:.4f}" if mae is not None else "N/A")
    c3.metric("RMSE", f"{rmse:.4f}" if rmse is not None else "N/A")

def show_depth_metrics():
    if not file_exists_nonempty(DEPTH_COMPARE_CSV):
        st.info("YOLO+Depth metrics not found yet.")
        return

    df = pd.read_csv(DEPTH_COMPARE_CSV)

    mae = df["abs_error"].mean() if "abs_error" in df.columns else None
    rmse = None
    if {"D_pred", "D_gt"}.issubset(df.columns):
        rmse = ((df["D_pred"] - df["D_gt"]) ** 2).mean() ** 0.5

    st.subheader("YOLO+Depth Metrics")
    c1, c2, c3 = st.columns(3)
    c1.metric("Matched Frames", len(df))
    c2.metric("MAE", f"{mae:.4f}" if mae is not None else "N/A")
    c3.metric("RMSE", f"{rmse:.4f}" if rmse is not None else "N/A")

def show_yolo_graphs():
    existing = [g for g in GRAPH_FILES if file_exists_nonempty(g)]
    if not existing:
        st.info("YOLO-only graphs not found yet.")
        return

    st.subheader("YOLO-only Graphs")
    cols = st.columns(2)
    for i, g in enumerate(existing):
        with cols[i % 2]:
            st.image(g, caption=g, use_container_width=True)

def show_comparison_dashboard():
    st.subheader("YOLO-only vs YOLO+Depth Comparison")

    if not file_exists_nonempty(YOLO_COMPARE_CSV):
        st.error("YOLO-only comparison file not found. Run app.py first.")
        return

    df_yolo = pd.read_csv(YOLO_COMPARE_CSV)
    df_depth = None

    if file_exists_nonempty(DEPTH_COMPARE_CSV):
        df_depth = pd.read_csv(DEPTH_COMPARE_CSV)

    # -----------------------------------
    # Graph 1: D_pred comparison
    # -----------------------------------
    st.markdown("### Camera-to-Monkey Distance")

    fig1 = plt.figure(figsize=(10, 5))
    plt.plot(df_yolo["frame"], df_yolo["D_gt"], label="D_gt", linewidth=2)
    plt.plot(df_yolo["frame"], df_yolo["D_pred"], label="YOLO D_pred", linewidth=2)

    if df_depth is not None and {"frame", "D_pred"}.issubset(df_depth.columns):
        plt.plot(df_depth["frame"], df_depth["D_pred"], label="YOLO+Depth D_pred", linewidth=2)

    plt.xlabel("Frame")
    plt.ylabel("Distance")
    plt.title("D_pred vs D_gt")
    plt.legend()
    plt.grid(True)
    st.pyplot(fig1)
    plt.close(fig1)

    # -----------------------------------
    # Graph 2: Monkey-human distance
    # -----------------------------------
    if "D_mh" in df_yolo.columns:
        st.markdown("### Monkey-Human Distance")

        fig2 = plt.figure(figsize=(10, 5))
        plt.plot(df_yolo["frame"], df_yolo["D_mh"], label="YOLO D_mh", linewidth=2)

        if df_depth is not None and "D_mh" in df_depth.columns:
            plt.plot(df_depth["frame"], df_depth["D_mh"], label="YOLO+Depth D_mh", linewidth=2)

        plt.axhline(y=2.0, color='r', linestyle='--', label="Alert Threshold")
        plt.xlabel("Frame")
        plt.ylabel("Distance")
        plt.title("Monkey-Human Distance Comparison")
        plt.legend()
        plt.grid(True)
        st.pyplot(fig2)
        plt.close(fig2)

    # -----------------------------------
    # Metrics table
    # -----------------------------------
    st.markdown("### Metrics Comparison")

    rows = []

    mae_y = df_yolo["abs_error"].mean() if "abs_error" in df_yolo.columns else None
    rmse_y = ((df_yolo["D_pred"] - df_yolo["D_gt"]) ** 2).mean() ** 0.5 if {"D_pred", "D_gt"}.issubset(df_yolo.columns) else None

    rows.append({
        "Model": "YOLO-only",
        "Frames": len(df_yolo),
        "MAE": mae_y,
        "RMSE": rmse_y
    })

    if df_depth is not None:
        mae_d = df_depth["abs_error"].mean() if "abs_error" in df_depth.columns else None
        rmse_d = ((df_depth["D_pred"] - df_depth["D_gt"]) ** 2).mean() ** 0.5 if {"D_pred", "D_gt"}.issubset(df_depth.columns) else None

        rows.append({
            "Model": "YOLO+Depth",
            "Frames": len(df_depth),
            "MAE": mae_d,
            "RMSE": rmse_d
        })

    st.dataframe(pd.DataFrame(rows), use_container_width=True)

    # -----------------------------------
    # CSV previews
    # -----------------------------------
    st.markdown("### CSV Preview")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("#### YOLO-only")
        st.dataframe(df_yolo.head(20), use_container_width=True)

    with c2:
        st.markdown("#### YOLO+Depth")
        if df_depth is not None:
            st.dataframe(df_depth.head(20), use_container_width=True)
        else:
            st.info("Depth comparison file not found.")

# =========================================================
# DOWNLOADS
# =========================================================
def show_downloads():
    st.subheader("Downloads")
    cols = st.columns(7)

    if file_exists_nonempty(YOLO_MONKEY_VIDEO_RAW):
        with open(YOLO_MONKEY_VIDEO_RAW, "rb") as f:
            cols[0].download_button(
                "YOLO Monkey Video",
                f,
                file_name=YOLO_MONKEY_VIDEO_RAW,
                mime="video/mp4"
            )

    if file_exists_nonempty(YOLO_ALERT_VIDEO_RAW):
        with open(YOLO_ALERT_VIDEO_RAW, "rb") as f:
            cols[1].download_button(
                "YOLO Alert Video",
                f,
                file_name=YOLO_ALERT_VIDEO_RAW,
                mime="video/mp4"
            )

    if file_exists_nonempty(DEPTH_MONKEY_VIDEO_RAW):
        with open(DEPTH_MONKEY_VIDEO_RAW, "rb") as f:
            cols[2].download_button(
                "Depth Monkey Video",
                f,
                file_name=DEPTH_MONKEY_VIDEO_RAW,
                mime="video/mp4"
            )

    if file_exists_nonempty(DEPTH_ALERT_VIDEO_RAW):
        with open(DEPTH_ALERT_VIDEO_RAW, "rb") as f:
            cols[3].download_button(
                "Depth Alert Video",
                f,
                file_name=DEPTH_ALERT_VIDEO_RAW,
                mime="video/mp4"
            )

    if file_exists_nonempty(DEPTH_HEATMAP_VIDEO_RAW):
        with open(DEPTH_HEATMAP_VIDEO_RAW, "rb") as f:
            cols[4].download_button(
                "Depth Heatmap Video",
                f,
                file_name=DEPTH_HEATMAP_VIDEO_RAW,
                mime="video/mp4"
            )

    if file_exists_nonempty(YOLO_COMPARE_CSV):
        with open(YOLO_COMPARE_CSV, "rb") as f:
            cols[5].download_button(
                "YOLO CSV",
                f,
                file_name=YOLO_COMPARE_CSV,
                mime="text/csv"
            )

    if file_exists_nonempty(DEPTH_COMPARE_CSV):
        with open(DEPTH_COMPARE_CSV, "rb") as f:
            cols[6].download_button(
                "Depth CSV",
                f,
                file_name=DEPTH_COMPARE_CSV,
                mime="text/csv"
            )

# =========================================================
# MAIN LAYOUT
# =========================================================
st.markdown('<div class="main-title">Monkey Intrusion Detection System</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-text">Upload a video, optionally upload a precomputed depth .npz file, then process and compare YOLO-only vs YOLO+Depth.</div>',
    unsafe_allow_html=True
)

page = st.sidebar.radio("Navigate", ["Processing", "Comparison"])

# =========================================================
# PROCESSING PAGE
# =========================================================
if page == "Processing":
    video_file = st.file_uploader("Upload Video", type=["mp4", "avi", "mov", "mkv"], key="video_upload")
    depth_file = st.file_uploader("Upload Depth NPZ (optional)", type=["npz"], key="depth_upload")

    if video_file is not None:
        with open(INPUT_VIDEO, "wb") as f:
            f.write(video_file.read())
        st.success("Video uploaded successfully.")

        left, center, right = st.columns([1.5, 2, 1.5])
        with center:
            st.subheader("Uploaded Video")
            with open(INPUT_VIDEO, "rb") as vf:
                st.video(vf.read())

    if depth_file is not None:
        with open(INPUT_DEPTH, "wb") as f:
            f.write(depth_file.read())
        st.success("Depth NPZ uploaded successfully.")

    c1, c2 = st.columns(2)

    if c1.button("Run YOLO-only Pipeline", use_container_width=True):
        if not os.path.exists(APP_YOLO):
            st.error(f"{APP_YOLO} not found.")
        elif not file_exists_nonempty(INPUT_VIDEO):
            st.error("Please upload a video first.")
        else:
            with st.spinner("Running YOLO-only pipeline..."):
                result = run_python_script(APP_YOLO)

            show_logs("YOLO-only Logs", result.stdout, result.stderr)

            if result.returncode != 0:
                st.error("YOLO-only pipeline failed.")
            else:
                st.session_state.yolo_done = True
                st.success("YOLO-only pipeline completed.")

    if c2.button("Run YOLO+Depth Pipeline", use_container_width=True):
        if not os.path.exists(APP_DEPTH):
            st.error(f"{APP_DEPTH} not found.")
        elif not file_exists_nonempty(INPUT_VIDEO):
            st.error("Please upload a video first.")
        elif not file_exists_nonempty(INPUT_DEPTH):
            st.error("Please upload the depth .npz file first.")
        else:
            with st.spinner("Running YOLO+Depth pipeline..."):
                result = run_python_script(APP_DEPTH)

            show_logs("YOLO+Depth Logs", result.stdout, result.stderr)

            if result.returncode != 0:
                st.error("YOLO+Depth pipeline failed.")
            else:
                st.session_state.depth_done = True
                st.success("YOLO+Depth pipeline completed.")

    if not ffmpeg_available():
        st.warning("ffmpeg not found. Processed videos may not play properly in browser. Install ffmpeg for reliable playback.")

    if st.session_state.yolo_done:
        show_yolo_videos()
        show_yolo_metrics()
        show_yolo_graphs()

    if st.session_state.depth_done:
        show_depth_videos()
        show_depth_metrics()

    if st.session_state.yolo_done or st.session_state.depth_done:
        show_downloads()

    st.write("---")
    if st.button("Upload Another Video", use_container_width=True):
        clear_outputs()
        st.session_state.yolo_done = False
        st.session_state.depth_done = False
        st.rerun()

# =========================================================
# COMPARISON PAGE
# =========================================================
if page == "Comparison":
    show_comparison_dashboard()