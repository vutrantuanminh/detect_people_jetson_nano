
import sys
import os
import time
import threading
import argparse
import cv2
import torch

# ── Project path setup ────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from config import (
    CAMERA_SOURCE, FRAME_WIDTH, FRAME_HEIGHT,
    YOLOV5_DIR, MODEL_NAME, CONFIDENCE_THRESHOLD, DEVICE,
    MAX_MATCH_DISTANCE, MAX_DISAPPEARED,
    LINE_AXIS, LINE_POSITION, LINE_COLOR, MIN_CROSSING_DISTANCE, INVERT_COUNTING,
    DASHBOARD_HOST, DASHBOARD_PORT, DB_PATH
)
from detector import PersonDetector
from tracker import CentroidTracker
from counter import PeopleCounter
from database import Database
from telegram_alert import TelegramAlert

# ── Shared globals (written by inference thread, read by Flask) ───
latest_frame = None          # annotated frame for MJPEG stream
counter_ref  = None          # PeopleCounter instance for /api/stats
frame_lock   = threading.Lock()

# ── CONFIG ────────────────────────────────────────────────────────
INFERENCE_EVERY_N_FRAMES = 1   # run inference every frame — don't miss crossings
MJPEG_FPS_CAP = 8              # max FPS sent to browser


# ─────────────────────────────────────────────────────────────────
# Thread 1: Camera capture
# Keeps a ring-buffer of 1 frame so inference always gets the latest
# ─────────────────────────────────────────────────────────────────
class CameraCapture:
    def __init__(self, source, width, height):
        self._source = source
        self._width  = width
        self._height = height
        self.cap = cv2.VideoCapture(source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # don't buffer old frames
        self.frame   = None
        self.lock    = threading.Lock()
        self.running = True
        self.thread  = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        consecutive_errors = 0
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                consecutive_errors = 0
                with self.lock:
                    self.frame = frame
            else:
                consecutive_errors += 1
                # Brief sleep to avoid 100% CPU spin on USB disconnect
                sleep_t = min(0.5, 0.05 * consecutive_errors)
                time.sleep(sleep_t)

                # After 10 consecutive failures, try to reopen camera
                if consecutive_errors == 10:
                    print(f"[Camera] Read errors — attempting reconnect...")
                    self.cap.release()
                    time.sleep(2.0)
                    self.cap = cv2.VideoCapture(self._source)
                    self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  self._width)
                    self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
                    self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    consecutive_errors = 0
                    print("[Camera] Reconnect attempt done.")


    def read(self):
        with self.lock:
            return self.frame.copy() if self.frame is not None else None

    def stop(self):
        self.running = False
        self.cap.release()


# ─────────────────────────────────────────────────────────────────
# Draw overlays on frame
# ─────────────────────────────────────────────────────────────────
def draw_overlay(frame, detections, tracked, counter, line_pos):
    h, w = frame.shape[:2]

    # Draw virtual line (vertical or horizontal based on LINE_AXIS)
    if LINE_AXIS == 'x':
        cv2.line(frame, (line_pos, 0), (line_pos, h), LINE_COLOR, 2)
    else:
        cv2.line(frame, (0, line_pos), (w, line_pos), LINE_COLOR, 2)

    # Detection boxes
    for (x1, y1, x2, y2, conf) in detections:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

     # Tracked centroids + IDs
    for obj_id, (cx, cy) in tracked.items():
        cv2.circle(frame, (cx, cy), 5, (255, 0, 0), -1)
        cv2.putText(frame, f"ID:{obj_id}", (cx - 20, cy - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

    return frame


# ─────────────────────────────────────────────────────────────────
# Main inference loop (runs in main thread)
# ─────────────────────────────────────────────────────────────────
def main():
    global latest_frame, counter_ref

    events_img_dir = os.path.join(BASE_DIR, "dashboard", "static", "images", "events")
    os.makedirs(events_img_dir, exist_ok=True)

    parser = argparse.ArgumentParser()
    parser.add_argument("--source",     default=str(CAMERA_SOURCE))
    parser.add_argument("--no-display", action="store_true")
    parser.add_argument("--dashboard",  action="store_true")
    parser.add_argument("--initial-in", type=int, default=0, help="Initial number of people inside")
    args = parser.parse_args()

    # Parse source (int for camera, str for file)
    try:
        source = int(args.source)
    except ValueError:
        source = args.source

    print("=" * 60)
    print("  PEOPLE IN/OUT COUNTER — Jetson Nano (optimized)")
    print("=" * 60)

    # ── Start Flask dashboard in background thread ─────────────────
    if args.dashboard:
        from dashboard.app import create_app
        flask_app = create_app()
        dashboard_thread = threading.Thread(
            target=lambda: flask_app.run(
                host=DASHBOARD_HOST,
                port=DASHBOARD_PORT,
                debug=False,
                use_reloader=False,
                threaded=True
            ),
            daemon=True
        )
        dashboard_thread.start()
        print(f"[Main] Dashboard: http://{DASHBOARD_HOST}:{DASHBOARD_PORT}")
        print("[Main] Waiting for detector to load (approx. 20-30s)...")

    # ── Init detector ─────────────────────────────────────────────
    detector = PersonDetector(
        yolov5_dir=YOLOV5_DIR,
        model_name=MODEL_NAME,
        confidence=CONFIDENCE_THRESHOLD,
        device=DEVICE,
    )

    # ── Init camera ───────────────────────────────────────────────
    print(f"[Main] Opening video source: {source}")
    cam = CameraCapture(source, FRAME_WIDTH, FRAME_HEIGHT)
    time.sleep(1.0)  # let camera stabilize

    # Grab one frame to get actual dimensions
    test_frame = None
    for _ in range(30):
        test_frame = cam.read()
        if test_frame is not None:
            break
        time.sleep(0.1)

    if test_frame is None:
        print("[FATAL] Cannot read from camera/video source. Exiting.")
        cam.stop()
        return

    frame_h, frame_w = test_frame.shape[:2]
    # Compute line position in pixels from LINE_POSITION fraction
    if LINE_AXIS == 'x':
        line_pos = int(frame_w * LINE_POSITION)  # vertical line
    else:
        line_pos = int(frame_h * LINE_POSITION)  # horizontal line
    print(f"[Main] Frame size: {frame_w}x{frame_h}, "
          f"{'vertical' if LINE_AXIS=='x' else 'horizontal'} line at {'X' if LINE_AXIS=='x' else 'Y'}={line_pos}")

    # ── Init tracker + counter + db ───────────────────────────────
    tracker = CentroidTracker(
        max_disappeared=MAX_DISAPPEARED,
        max_distance=MAX_MATCH_DISTANCE
    )
    
    db = Database(DB_PATH)
    db_in, db_out = db.get_latest_counts()
    
    # If user provided a positive initial-in, use it (override). 
    # Otherwise (if 0 or negative), resume from DB.
    initial_in = args.initial_in if args.initial_in > 0 else db_in
    initial_out = db_out if args.initial_in <= 0 else 0
    
    print(f"[Main] Initializing counts: IN={initial_in}, OUT={initial_out} "
          f"({'Resumed from DB' if args.initial_in <= 0 else 'Manual override'})")

    people_counter = PeopleCounter(
        line_pos=line_pos,
        axis=LINE_AXIS,
        min_crossing_distance=MIN_CROSSING_DISTANCE,
        invert=INVERT_COUNTING
    )
    people_counter.total_in = initial_in
    people_counter.total_out = initial_out
    counter_ref = people_counter

    try:
        alert = TelegramAlert()
    except Exception:
        alert = None  # Telegram not configured — skip alerts

    detector.warmup()


    # ── Inference loop ────────────────────────────────────────────
    print("[Main] Starting detection loop. Press Q to quit.")
    frame_count   = 0
    last_dets     = []
    last_tracked  = {}

    while True:
        frame = cam.read()
        if frame is None:
            time.sleep(0.01)
            continue

        frame_count += 1

        # Run inference only every N frames (reduces CPU/GPU load)
        if frame_count % INFERENCE_EVERY_N_FRAMES == 0:
            detections   = detector.detect(frame)
            last_dets    = detections
            tracked      = tracker.update(detections)
            last_tracked = tracked

            # Count crossings — returns (total_in, total_out, events_list)
            _, _, events = people_counter.update(tracked)
            for event in events:
                direction = event["direction"]
                
                # Prepare snapshot and encode to JPEG in main thread to avoid frame corruption
                # and to keep the background thread strictly for I/O
                snapshot_to_save = draw_overlay(frame.copy(), last_dets, last_tracked, people_counter, line_pos)
                ret, bgr_buf = cv2.imencode('.jpg', snapshot_to_save, [cv2.IMWRITE_JPEG_QUALITY, 85])
                
                if ret:
                    def save_and_log_bytes(dir_str, in_c, out_c, ins_c, buf):
                        img_name = f"event_{int(time.time()*1000)}_{dir_str}.jpg"
                        rel_img_path = f"/static/images/events/{img_name}"
                        full_img_p = os.path.join(BASE_DIR, "dashboard", "static", "images", "events", img_name)
                        
                        # Just write bytes to disk - very fast
                        with open(full_img_p, "wb") as f:
                            f.write(buf)
                            
                        db.log_event(
                            direction=dir_str,
                            total_in=in_c,
                            total_out=out_c,
                            current_inside=ins_c,
                            image_path=rel_img_path
                        )
                    
                    threading.Thread(
                        target=save_and_log_bytes, 
                        args=(direction, people_counter.total_in, people_counter.total_out, people_counter.current_inside, bgr_buf),
                        daemon=True
                    ).start()
                if alert:
                    alert.check_and_alert(
                        people_counter.total_in,
                        people_counter.total_out,
                        people_counter.current_inside
                    )

        # Always draw overlay on every frame for smooth video
        annotated = draw_overlay(
            frame.copy(), last_dets, last_tracked, people_counter, line_pos
        )

        # Update shared frame (thread-safe)
        with frame_lock:
            latest_frame = annotated

        # Display locally if requested
        if not args.no_display:
            cv2.imshow("People Counter", annotated)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cam.stop()
    if not args.no_display:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
