import os

# 项目根目录 (src/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ==== 网络 ====
API_HOST = "0.0.0.0"
API_PORT = 5000

# ==== 路径 ====
MODEL_PATH = os.path.join(BASE_DIR, "models", "best.pt")
VIDEO_PATH = os.path.join(BASE_DIR, "data", "videos", "parking1.mp4")
SLOTS_DIR = os.path.join(BASE_DIR, "config", "slots")
GRAPHS_DIR = os.path.join(BASE_DIR, "config", "graphs")
DEFAULT_VIDEO_NAME = "parking1"

# ==== 检测参数 ====
DETECT_CONFIDENCE = 0.25
OCCUPY_THRESHOLD = 5
FREE_THRESHOLD = 5

# ==== 推荐参数 ====
TOP_N_RECOMMEND = 3

# ==== 显示 ====
VIDEO_DISPLAY_SCALE = 0.6
