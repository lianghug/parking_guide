import cv2, logging

logger = logging.getLogger(__name__)


def video_generator(video_path):
    logger.info("加载视频: %s", video_path)
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"无法打开视频: {video_path}")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        yield frame
    cap.release()
