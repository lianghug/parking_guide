import argparse, logging, os, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import MODEL_PATH, VIDEO_PATH, SLOTS_DIR, DEFAULT_VIDEO_NAME, API_HOST, API_PORT
from detection.engine import DetectionEngine
from detection import state
from common.file_utils import get_latest_json, get_latest_for_video, load_json

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("run")


def main():
    parser = argparse.ArgumentParser(description="智行泊导系统")
    parser.add_argument("--no-gui", action="store_true", help="不启动桌面 GUI")
    parser.add_argument("--no-api", action="store_true", help="不启动 Flask API")
    parser.add_argument("--video", type=str, default=VIDEO_PATH, help="视频文件路径")
    parser.add_argument("--config", type=str, default=None, help="车位配置文件")
    args = parser.parse_args()

    # 从 --video 参数推断视频名，优先匹配对应配置
    if args.video:
        video_name = os.path.splitext(os.path.basename(args.video))[0]
    else:
        video_name = DEFAULT_VIDEO_NAME
    slot_config_path = args.config or get_latest_for_video(SLOTS_DIR, video_name) or get_latest_json(SLOTS_DIR)
    slot_config = load_json(slot_config_path)
    logger.info("车位配置: %s (%d 个车位)", slot_config_path, len(slot_config.get("slots", [])))

    engine = DetectionEngine(model_path=MODEL_PATH, video_path=args.video, slot_config=slot_config)
    engine.start()
    logger.info("检测引擎已启动")

    if not args.no_api:
        from server.app import create_app
        api_app = create_app()
        api_thread = threading.Thread(
            target=lambda: api_app.run(host=API_HOST, port=API_PORT, debug=False, use_reloader=False),
            daemon=True,
        )
        api_thread.start()
        logger.info("API 已启动: http://127.0.0.1:%d", API_PORT)

    if not args.no_gui:
        from PyQt5.QtWidgets import QApplication
        from desktop.main_window import MainWindow
        app = QApplication(sys.argv)
        window = MainWindow(engine=engine)
        window.show()
        logger.info("管理端 GUI 已启动")
        sys.exit(app.exec_())
    else:
        logger.info("GUI 已禁用，后台运行中")
        try:
            while engine.is_running():
                time.sleep(5)
        except KeyboardInterrupt:
            logger.info("正在退出...")
            engine.stop()


if __name__ == "__main__":
    main()
