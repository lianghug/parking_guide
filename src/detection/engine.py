import logging, threading, time
from .video_reader import video_generator
from .car_detector import CarDetector
from .slot_logic import SlotManager
from .visualizer import draw_slots
from . import state

logger = logging.getLogger(__name__)


class DetectionEngine:
    def __init__(self, model_path, video_path, slot_config):
        self.model_path = model_path
        self.video_path = video_path
        self.slots = slot_config.get("slots", [])
        self._running = False
        self._thread = None
        self._detector = None
        self._slot_manager = SlotManager()

    def start(self) -> threading.Thread:
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        return self._thread

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def set_video_path(self, video_path: str):
        """更换视频路径，下次帧循环自动切换。"""
        self.video_path = video_path

    def set_slots(self, slots: list):
        """更新引擎内部槽位配置，重启后生效。"""
        self.slots = slots

    def is_running(self) -> bool:
        return self._running

    def _run_loop(self):
        # 模型降级：加载失败时跳过检测继续运行
        try:
            self._detector = CarDetector(self.model_path)
        except Exception as e:
            logger.error("模型加载失败: %s", e)
            self._detector = None

        state.set_slots(self.slots)
        video = None
        try:
            video = video_generator(self.video_path)
        except Exception as e:
            logger.error("视频加载失败: %s", e)

        while self._running:
            frame = None
            if video:
                try:
                    frame = next(video)
                except StopIteration:
                    try:
                        video = video_generator(self.video_path)
                        frame = next(video)
                    except Exception:
                        pass
                except Exception as e:
                    logger.warning("视频读取异常: %s", e)

            cars = []
            if self._detector and frame is not None:
                try:
                    cars = self._detector.detect(frame)
                except Exception as e:
                    logger.warning("检测失败: %s", e)
            state.set_cars(cars)

            if self.slots:
                try:
                    slot_status = self._slot_manager.compute_slot_status(self.slots, cars)
                    state.set_slot_status(slot_status)
                except Exception as e:
                    logger.warning("车位状态计算失败: %s", e)

            if frame is not None and self.slots:
                try:
                    s = state.get_state()
                    draw_slots(frame, self.slots, s["slot_status"])
                except Exception as e:
                    logger.warning("绘制失败: %s", e)

            if frame is not None:
                state.set_latest_frame(frame)

            time.sleep(0.03)
