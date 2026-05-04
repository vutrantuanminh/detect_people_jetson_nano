# dashboard/app.py — Flask Web Dashboard
import sys
import json
import time
import cv2
from flask import Flask, Response, render_template, jsonify


def get_main():
    """Get the __main__ module (where latest_frame and counter_ref live)."""
    return sys.modules['__main__']


def create_app():
    """Create and configure Flask app."""
    app = Flask(__name__, template_folder="templates")

    @app.route("/")
    def index():
        """Dashboard page."""
        return render_template("index.html")

    @app.route("/video_feed")
    def video_feed():
        """MJPEG video stream — capped at 12 fps."""
        def generate():
            interval = 1.0 / 12  # 12 fps cap
            while True:
                t0 = time.time()
                m = get_main()
                lock = getattr(m, 'frame_lock', None)
                frame = None
                if lock:
                    with lock:
                        raw = getattr(m, 'latest_frame', None)
                        if raw is not None:
                            frame = raw.copy()
                if frame is not None:
                    ret, buffer = cv2.imencode(
                        '.jpg', frame,
                        [cv2.IMWRITE_JPEG_QUALITY, 45]  # reduced quality to fix 2s delay
                    )
                    if ret:
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n'
                               + buffer.tobytes() + b'\r\n')
                # Sleep remaining time to hit FPS cap
                elapsed = time.time() - t0
                sleep_t = max(0.0, interval - elapsed)
                time.sleep(sleep_t)

        return Response(generate(),
                        mimetype='multipart/x-mixed-replace; boundary=frame')

    @app.route("/api/stats")
    def api_stats():
        """Get current stats."""
        m = get_main()
        c = getattr(m, 'counter_ref', None)
        if c is not None:
            return jsonify({
                "total_in": c.total_in,
                "total_out": c.total_out,
                "current_inside": c.current_inside
            })
        return jsonify({"total_in": 0, "total_out": 0, "current_inside": 0})

    @app.route("/api/history")
    def api_history():
        """Get today's hourly history."""
        from database import Database
        from config import DB_PATH
        db = Database(DB_PATH)
        stats = db.get_today_stats()
        return jsonify(stats)

    @app.route("/api/events")
    def api_events():
        """Get recent events."""
        from database import Database
        from config import DB_PATH
        db = Database(DB_PATH)
        events = db.get_recent_events(100)
        return jsonify(events)

    return app
