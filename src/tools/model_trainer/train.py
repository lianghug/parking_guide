from ultralytics import YOLO
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
model_path = BASE_DIR / "models" / "yolov8s.pt"
data_path = BASE_DIR / "tools" / "model_trainer" / "data.yaml"

model = YOLO(str(model_path))
model.train(data=str(data_path), epochs=50, imgsz=640, batch=2, workers=0)
