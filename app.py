import base64
import os
import threading
import time

import cv2
from flask import Flask, jsonify, render_template
from flask_socketio import SocketIO

from config import (CORS_ORIGINS, FRAME_HEIGHT, FRAME_WIDTH, PORT,
                    RECORDINGS_DIR, TARGET_FPS, VIDEO_SOURCE)
from core.engine import CrowdEngine

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins=CORS_ORIGINS, async_mode="eventlet")

is_docker = (os.path.exists("/.dockerenv")
             or os.getenv("RUNNING_IN_DOCKER", "false").lower() == "true")
source = VIDEO_SOURCE or ("static/demo_video.mp4" if is_docker else 0)
if isinstance(source, str) and source.isdigit():
    source = int(source)
cap = cv2.VideoCapture(source)
engine = CrowdEngine()
os.makedirs(RECORDINGS_DIR, exist_ok=True)

_lock = threading.Lock()
_stream_started = False
_latest = {"status": "starting", "service": "neural-gate", "version": "4",
           "source": "demo" if is_docker else "webcam"}


def stream():
    recording, writer = False, None
    started = time.monotonic()
    interval = 1 / TARGET_FPS
    next_frame = time.monotonic()
    try:
        while True:
            now = time.monotonic()
            if now < next_frame:
                socketio.sleep(min(next_frame - now, 0.05))
                continue
            next_frame = now + interval
            ok, frame = cap.read()
            if not ok:
                if is_docker:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                socketio.sleep(0.25)
                continue
            frame, metrics = engine.process(frame)
            should_record = metrics["threat_state"] in {"HIGH", "CRITICAL"}
            if should_record and not recording:
                stamp = time.strftime("%Y%m%d_%H%M%S")
                writer = cv2.VideoWriter(
                    os.path.join(RECORDINGS_DIR, f"incident_{stamp}.mp4"),
                    cv2.VideoWriter_fourcc(*"mp4v"), TARGET_FPS,
                    (FRAME_WIDTH, FRAME_HEIGHT))
                recording = writer.isOpened()
                if not recording:
                    writer.release()
                    writer = None
            if recording and writer is not None:
                writer.write(frame)
            if not should_record and recording:
                recording = False
                writer.release()
                writer = None
            metrics.update({"recording": recording, "auto_mode": should_record,
                            "uptime": int(now - started), "fps": TARGET_FPS})
            _latest.update({"status": "ok", "metrics": metrics})
            ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 78])
            if ok:
                socketio.emit("frame", {
                    "image": base64.b64encode(buffer).decode("ascii"),
                    "metrics": metrics})
    finally:
        if writer is not None:
            writer.release()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify(_latest)


@socketio.on("connect")
def handle_connect():
    """One shared stream for every browser, never one loop per client."""
    global _stream_started
    with _lock:
        if not _stream_started:
            _stream_started = True
            socketio.start_background_task(stream)


if __name__ == "__main__":
    try:
        socketio.run(app, host="0.0.0.0", port=PORT, debug=False)
    finally:
        cap.release()
