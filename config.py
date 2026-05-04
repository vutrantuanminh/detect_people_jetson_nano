# config.py — People In/Out Counter Configuration

# ============================================================
# Camera / Video Source
# ============================================================
# 0 = USB webcam (default), hoặc path đến video file
CAMERA_SOURCE = 0
# VIDEO_SOURCE = "/home/oc/people_counter/test_video.mp4"

# Frame resize — lower = less RAM, higher FPS
FRAME_WIDTH = 416
FRAME_HEIGHT = 256

# ============================================================
# Detection Settings
# ============================================================
# YOLOv5 model path (nano model for Jetson Nano)
YOLOV5_DIR = "/home/oc/people_counter/yolov5"
MODEL_NAME = "/home/oc/people_counter/yolov5n.pt"  # nano — stable on Jetson 4GB

# Force CPU inference to prevent CUDA OOM crash
# CPU is ~3-5fps — fine for people counting at a door
DEVICE = "cpu"

# Lower threshold = catches more partial/occluded bodies (0.35-0.5 recommended)
CONFIDENCE_THRESHOLD = 0.35

# Only detect "person" class (COCO class id = 0)
PERSON_CLASS_ID = 0

# ============================================================
# Tracking Settings
# ============================================================
# Max distance (pixels) to match centroid between frames.
# Increase for wide-angle and low FPS to allow 150-250px jumps.
MAX_MATCH_DISTANCE = 250

# Number of missed detections before deregistering an ID.
# At ~1fps, 60 = 60 seconds of memory — allows re-matching after occlusion.
MAX_DISAPPEARED = 60

# ============================================================
# Counting Settings
# ============================================================
# LINE_AXIS:
#   'x' = VERTICAL line (for side-mounted camera, person walks left/right)
#   'y' = HORIZONTAL line (for overhead camera, person walks up/down)
LINE_AXIS = 'x'  # <-- side-mounted camera at door

# Line position as fraction of frame width (if axis='x') or height (if axis='y')
LINE_POSITION = 0.5  # middle of frame

# Line color (BGR)
LINE_COLOR = (0, 255, 255)  # Yellow

# Minimum displacement to count as crossing (pixels).
# 15px is a good balance for wide-angle cameras where people are smaller.
MIN_CROSSING_DISTANCE = 15

# Invert IN/OUT direction:
# For axis='x': False = left→right = IN, True = right→left = IN
INVERT_COUNTING = True

# ============================================================
# Dashboard Settings
# ============================================================
DASHBOARD_HOST = "0.0.0.0"
DASHBOARD_PORT = 5000

# ============================================================
# Database
# ============================================================
DB_PATH = "/home/oc/people_counter/counter.db"


