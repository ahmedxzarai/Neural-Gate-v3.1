import time
from collections import defaultdict, deque

import cv2
import numpy as np
from ultralytics import YOLO

from config import (CONFIDENCE, FRAME_HEIGHT, FRAME_WIDTH, HEATMAP_DECAY,
                    MODEL_PATH, TRAJECTORY_LENGTH)
from core.metrics import (classify_threat, compute_density,
                          compute_flow_coherence, compute_instability,
                          compute_spread)


class CrowdEngine:
    """YOLO person tracking plus transparent crowd-motion analytics."""

    def __init__(self, model_path=MODEL_PATH):
        # Default "yolov8n.pt" lets Ultralytics fetch/cache the nano model on
        # first run; no missing models/ folder is required.
        self.model = YOLO(model_path)
        self.track_history = defaultdict(lambda: deque(maxlen=TRAJECTORY_LENGTH))
        self.heatmap = np.zeros((FRAME_HEIGHT, FRAME_WIDTH), dtype=np.float32)
        self.prev_speed = 0.0
        self.prev_time = None
        self.smoothed_score = 0.0

    def process(self, frame, now=None):
        now = time.monotonic() if now is None else now
        dt = 1 / 15 if self.prev_time is None else max(now - self.prev_time, 1e-3)
        self.prev_time = now
        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        results = self.model.track(frame, persist=True, classes=[0],
                                   conf=CONFIDENCE, verbose=False)

        centers, speeds, flow_vectors, seen = [], [], [], set()
        if results and results[0].boxes.id is not None:
            boxes = results[0].boxes.xywh.cpu().numpy()
            ids = results[0].boxes.id.cpu().numpy()
            for box, raw_id in zip(boxes, ids):
                track_id = int(raw_id)
                seen.add(track_id)
                x, y, bw, bh = box
                center = (int(x), int(y))
                centers.append(center)
                cv2.circle(self.heatmap, center, 18, 1.0, -1)
                x1, y1 = int(x - bw / 2), int(y - bh / 2)
                x2, y2 = int(x + bw / 2), int(y + bh / 2)
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 180), 2)
                cv2.putText(frame, f"ID {track_id}", (x1, max(18, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 180), 2)
                history = self.track_history[track_id]
                if history:
                    dx = center[0] - history[-1][0]
                    dy = center[1] - history[-1][1]
                    distance = float(np.hypot(dx, dy))
                    speeds.append(distance / dt)  # px/second, frame-rate aware
                    if distance > 1:
                        flow_vectors.append([dx / distance, dy / distance])
                history.append(center)
                if len(history) > 1:
                    pts = np.asarray(history, dtype=np.int32).reshape(-1, 1, 2)
                    cv2.polylines(frame, [pts], False, (255, 210, 0), 2)

        for track_id in list(self.track_history):
            if track_id not in seen:
                del self.track_history[track_id]

        speed = float(np.mean(speeds)) if speeds else 0.0
        acceleration = (speed - self.prev_speed) / dt
        self.prev_speed = speed
        coherence = compute_flow_coherence(flow_vectors)
        density = compute_density(centers, FRAME_WIDTH, FRAME_HEIGHT)
        raw_score, components = compute_instability(
            speed, acceleration, coherence, density, len(centers))
        self.smoothed_score = (0.72 * self.smoothed_score + 0.28 * raw_score
                               if centers else 0.0)

        self.heatmap *= HEATMAP_DECAY
        blurred = cv2.GaussianBlur(self.heatmap, (31, 31), 0)
        if blurred.max() > 0:
            heat = cv2.applyColorMap(
                (blurred / blurred.max() * 255).astype(np.uint8), cv2.COLORMAP_JET)
            frame = cv2.addWeighted(frame, 0.72, heat, 0.28, 0)

        score = round(float(self.smoothed_score), 1)
        metrics = {
            "people": len(centers),
            "velocity": round(speed, 1),
            "acceleration": round(float(acceleration), 1),
            "coherence": round(coherence, 3),
            "disorder": round(1 - coherence, 3),
            "density": round(density, 3),
            "spread": round(compute_spread(centers), 1),
            "panic": score,  # legacy key kept for older clients
            "instability": score,
            "components": {k: round(float(v), 3) for k, v in components.items()},
            "threat_state": classify_threat(score),
        }
        return frame, metrics
