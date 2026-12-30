import os

FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", "640"))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", "480"))
TRAJECTORY_LENGTH = int(os.getenv("TRAJECTORY_LENGTH", "30"))
HEATMAP_DECAY = float(os.getenv("HEATMAP_DECAY", "0.94"))
TARGET_FPS = float(os.getenv("TARGET_FPS", "15"))
MODEL_PATH = os.getenv("MODEL_PATH", "yolov8n.pt")
CONFIDENCE = float(os.getenv("CONFIDENCE", "0.45"))
PORT = int(os.getenv("PORT", "5000"))
VIDEO_SOURCE = os.getenv("VIDEO_SOURCE", "")
RECORDINGS_DIR = os.getenv("RECORDINGS_DIR", "recordings")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
ELEVATED_THRESHOLD = 30.0
HIGH_THRESHOLD = 55.0
CRITICAL_THRESHOLD = 75.0
