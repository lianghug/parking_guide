from ultralytics import YOLO
import logging

logger = logging.getLogger(__name__)


class CarDetector:
    def __init__(self, model_path):
        logger.info("加载模型: %s", model_path)
        self.model = YOLO(model_path)

    def detect(self, frame):
        results = self.model(frame, conf=0.25, verbose=False)
        cars = []
        for r in results:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                cars.append((cx, cy, (x1, y1, x2, y2)))
        return cars
