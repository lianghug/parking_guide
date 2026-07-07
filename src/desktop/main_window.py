from collections import deque
from datetime import datetime, timedelta
import logging, os

import cv2
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QPushButton, QLabel, QSizePolicy,
    QComboBox, QMessageBox,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap, QFont

from detection import state
from detection.engine import DetectionEngine
from common.file_utils import get_latest_json, load_json
from config.settings import SLOTS_DIR, GRAPHS_DIR, API_HOST, API_PORT, MODEL_PATH, VIDEO_PATH, OCCUPY_THRESHOLD, TOP_N_RECOMMEND
from desktop.styles import (
    COLOR_BG, COLOR_TEXT, COLOR_TEXT_SECONDARY,
    NAV_WIDTH, NAV_BG, NAV_BUTTON_HEIGHT,
    NAV_BUTTON_TEXT_COLOR, NAV_BUTTON_TEXT_ACTIVE, NAV_BUTTON_ACTIVE_BG,
    TITLE_BAR_HEIGHT, TITLE_BAR_BG, TITLE_BAR_TEXT_COLOR,
    STATUS_BAR_HEIGHT, STATUS_BAR_BG, STATUS_BAR_TEXT_COLOR,
    MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT,
    FONT_SIZE_XL, FONT_SIZE_LG, FONT_SIZE_MD, FONT_SIZE_SM,
)
from desktop.widgets.stat_card_group import StatCardGroup
from desktop.widgets.video_panel import VideoPanel
from desktop.widgets.region_table import RegionTable
from desktop.widgets.free_slot_panel import FreeSlotPanel
from desktop.widgets.event_log import EventLog
from desktop.widgets.control_bar import ControlBar
from desktop.widgets.trend_chart import TrendChart

from desktop.widgets.slot_config import SlotConfigWidget
from desktop.widgets.graph_config import GraphConfigWidget

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):

    def __init__(self, engine=None):
        super().__init__()
        self.engine = engine
        self.setWindowTitle("智行泊导智能停车管理系统 V1.0")
        self.setMinimumSize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        self._nav_buttons = []
        self._trend_history = deque(maxlen=24)
        self._trend_frame_counter = 0
        self._paused = False

        self._build_ui()
        self._wire_control_buttons()
        self._init_slot_editor()
        self._init_trend_chart()
        self._start_refresh_timer()

    @property
    def current_video_name(self) -> str:
        """当前引擎视频的文件名（不含扩展名）。"""
        path = self.engine.video_path if self.engine else VIDEO_PATH
        return os.path.splitext(os.path.basename(path))[0]

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        title_bar = QWidget()
        title_bar.setFixedHeight(TITLE_BAR_HEIGHT)
        title_bar.setStyleSheet(f"background: {TITLE_BAR_BG};")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(20, 0, 20, 0)
        title_label = QLabel("智行泊导智能停车管理系统 V1.0")
        title_label.setFont(QFont("Microsoft YaHei", FONT_SIZE_LG, QFont.Bold))
        title_label.setStyleSheet(f"color: {TITLE_BAR_TEXT_COLOR};")
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        root.addWidget(title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_nav())

        self.stack = QStackedWidget()
        self.stack.setStyleSheet(f"background: {COLOR_BG};")
        self.monitor_page = self._create_monitor_page()
        self.stats_page = self._create_stats_page()
        self.slot_mgmt_page = self._create_slot_mgmt_page()
        self.graph_page = self._create_graph_page()
        self.settings_page = self._create_settings_page()
        self.stack.addWidget(self.monitor_page)
        self.stack.addWidget(self.stats_page)
        self.stack.addWidget(self.slot_mgmt_page)
        self.stack.addWidget(self.graph_page)
        self.stack.addWidget(self.settings_page)
        body.addWidget(self.stack, stretch=1)
        root.addLayout(body, stretch=1)

        self.status_bar_widget = QLabel("系统就绪")
        self.status_bar_widget.setFixedHeight(STATUS_BAR_HEIGHT)
        self.status_bar_widget.setStyleSheet(
            f"font-size: {FONT_SIZE_SM}px; color: {STATUS_BAR_TEXT_COLOR};"
            f"background: {STATUS_BAR_BG}; padding: 0 16px;"
        )
        root.addWidget(self.status_bar_widget)

    def _build_nav(self) -> QWidget:
        nav = QWidget()
        nav.setFixedWidth(NAV_WIDTH)
        nav.setStyleSheet(f"background: {NAV_BG};")
        nav_layout = QVBoxLayout(nav)
        nav_layout.setContentsMargins(0, 8, 0, 0)
        nav_layout.setSpacing(2)

        nav_items = [("实时监控", 0), ("数据统计", 1), ("车位管理", 2), ("路线设置", 3), ("系统设置", 4)]
        for text, idx in nav_items:
            btn = QPushButton(text)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFont(QFont("Microsoft YaHei", FONT_SIZE_MD))
            btn.setFixedHeight(NAV_BUTTON_HEIGHT)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: none; color: {NAV_BUTTON_TEXT_COLOR};
                    font-size: {FONT_SIZE_MD}px; background: transparent;
                    text-align: left; padding-left: 24px;
                }}
                QPushButton:hover {{ background: rgba(255,255,255,0.08); color: {NAV_BUTTON_TEXT_ACTIVE}; }}
            """)
            btn.clicked.connect(lambda checked, i=idx: self._switch_page(i))
            nav_layout.addWidget(btn)
            self._nav_buttons.append(btn)

        self._set_nav_active(0)
        nav_layout.addStretch()
        return nav

    def _set_nav_active(self, active_idx: int):
        for i, btn in enumerate(self._nav_buttons):
            active = (i == active_idx)
            left_border = f"border-left: 4px solid {NAV_BUTTON_ACTIVE_BG};" if active else ""
            btn.setStyleSheet(f"""
                QPushButton {{
                    border: none; {left_border}
                    color: {NAV_BUTTON_TEXT_ACTIVE if active else NAV_BUTTON_TEXT_COLOR};
                    font-size: {FONT_SIZE_MD}px;
                    background: {NAV_BUTTON_ACTIVE_BG if active else 'transparent'};
                    text-align: left; padding-left: {'20px' if active else '24px'};
                }}
                QPushButton:hover {{ background: rgba(255,255,255,0.08); color: {NAV_BUTTON_TEXT_ACTIVE}; }}
            """)

    def _create_monitor_page(self) -> QWidget:
        page = QWidget()
        layout = QHBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(8)
        self.video_panel = VideoPanel()
        left.addWidget(self.video_panel, stretch=1)
        self.control_bar = ControlBar()
        left.addWidget(self.control_bar)

        right = QVBoxLayout()
        right.setSpacing(10)
        self.stat_cards = StatCardGroup()
        right.addWidget(self.stat_cards)
        self.region_table = RegionTable()
        right.addWidget(self.region_table, stretch=1)
        self.free_slot_panel = FreeSlotPanel()
        right.addWidget(self.free_slot_panel, stretch=1)
        self.event_log = EventLog()
        right.addWidget(self.event_log, stretch=1)

        left_w = QWidget()
        left_w.setLayout(left)
        right_w = QWidget()
        right_w.setLayout(right)
        right_w.setMinimumWidth(520)
        right_w.setMaximumWidth(750)
        layout.addWidget(left_w, stretch=3)
        layout.addWidget(right_w, stretch=2)
        return page

    def _create_stats_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel("占用率趋势")
        title.setStyleSheet(f"font-size: {FONT_SIZE_XL}px; font-weight: bold; color: {COLOR_TEXT};")
        layout.addWidget(title)
        self.trend_chart = TrendChart()
        layout.addWidget(self.trend_chart, stretch=1)
        self.stats_detail = QLabel("等待数据累积...")
        self.stats_detail.setStyleSheet(f"font-size: {FONT_SIZE_MD}px; color: {COLOR_TEXT_SECONDARY}; padding: 8px;")
        layout.addWidget(self.stats_detail)
        return page

    def _create_slot_mgmt_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        video_path = self.engine.video_path if self.engine else VIDEO_PATH
        self.slot_config = SlotConfigWidget(video_path=video_path)
        self.slot_config.screenshot_captured.connect(self._on_screenshot_captured)
        self.slot_config.video_changed.connect(self._on_video_changed)
        layout.addWidget(self.slot_config)
        return page

    def _create_graph_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        self.graph_config = GraphConfigWidget()
        layout.addWidget(self.graph_config)
        return page

    def _create_settings_page(self) -> QWidget:
        from PyQt5.QtWidgets import QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("系统设置 — 配置管理")
        title.setStyleSheet(f"font-size: {FONT_SIZE_XL}px; font-weight: bold; color: {COLOR_TEXT};")
        layout.addWidget(title)

        # ---- 当前配置概览 ----
        overview_group = QGroupBox("当前配置概览")
        overview_group.setStyleSheet("QGroupBox { font-weight: bold; font-size: 24px; padding-top: 22px; }")
        overview_layout = QVBoxLayout(overview_group)
        self.settings_overview = QLabel("加载中...")
        self.settings_overview.setStyleSheet(
            f"font-size: {FONT_SIZE_MD}px; color: {COLOR_TEXT};"
            f"padding: 16px; background: white; border-radius: 8px;"
        )
        self.settings_overview.setWordWrap(True)
        overview_layout.addWidget(self.settings_overview)
        layout.addWidget(overview_group)

        # ---- 切换配置 ----
        switch_group = QGroupBox("切换配置")
        switch_group.setStyleSheet("QGroupBox { font-weight: bold; font-size: 24px; padding-top: 22px; }")
        switch_layout = QVBoxLayout(switch_group)

        video_row = QHBoxLayout()
        video_row.addWidget(QLabel("选择视频:"))
        self.settings_video_combo = QComboBox()
        self.settings_video_combo.setMinimumHeight(40)
        self.settings_video_combo.setStyleSheet(f"font-size: {FONT_SIZE_MD}px; padding: 4px 8px;")
        self.settings_video_combo.currentTextChanged.connect(self._on_settings_video_changed)
        video_row.addWidget(self.settings_video_combo)
        switch_layout.addLayout(video_row)

        slot_row = QHBoxLayout()
        slot_row.addWidget(QLabel("选择车位:"))
        self.settings_slot_combo = QComboBox()
        self.settings_slot_combo.setMinimumHeight(40)
        self.settings_slot_combo.setStyleSheet(f"font-size: {FONT_SIZE_MD}px; padding: 4px 8px;")
        slot_row.addWidget(self.settings_slot_combo)
        switch_layout.addLayout(slot_row)

        graph_row = QHBoxLayout()
        graph_row.addWidget(QLabel("选择路线:"))
        self.settings_graph_combo = QComboBox()
        self.settings_graph_combo.setMinimumHeight(40)
        self.settings_graph_combo.setStyleSheet(f"font-size: {FONT_SIZE_MD}px; padding: 4px 8px;")
        graph_row.addWidget(self.settings_graph_combo)
        switch_layout.addLayout(graph_row)

        apply_btn = QPushButton("应用此配置")
        apply_btn.setMinimumHeight(54)
        apply_btn.setMinimumWidth(260)
        apply_btn.setStyleSheet(
            "QPushButton { font-size: 26px; font-weight: bold;"
            "background: #165DFF; color: white;"
            "border: none; border-radius: 6px; padding: 12px 32px; }"
            "QPushButton:hover { background: #0e42d6; }"
        )
        apply_btn.clicked.connect(self._on_apply_settings_config)
        switch_layout.addWidget(apply_btn)
        layout.addWidget(switch_group)

        # ---- 已有配置列表 ----
        list_group = QGroupBox("所有已配置视频")
        list_group.setStyleSheet("QGroupBox { font-weight: bold; font-size: 24px; padding-top: 22px; }")
        list_layout = QVBoxLayout(list_group)

        self.config_table = QTableWidget(0, 4)
        self.config_table.setHorizontalHeaderLabels(["视频", "车位数", "路线节点数", "最近修改"])
        self.config_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.config_table.verticalHeader().setVisible(False)
        self.config_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.config_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.config_table.cellDoubleClicked.connect(self._on_config_table_double_click)
        list_layout.addWidget(self.config_table)

        sys_row = QHBoxLayout()
        model_exists = "存在" if os.path.exists(MODEL_PATH) else "缺失"
        sys_row.addWidget(QLabel(f"模型: {MODEL_PATH} ({model_exists})"))
        sys_row.addWidget(QLabel(f"占用阈值: {OCCUPY_THRESHOLD}帧"))
        sys_row.addWidget(QLabel(f"推荐: TOP{TOP_N_RECOMMEND}"))
        list_layout.addLayout(sys_row)

        layout.addWidget(list_group, stretch=1)
        layout.addStretch()
        return page

    def _on_screenshot_captured(self, frame):
        if hasattr(self, 'graph_config') and self.graph_config is not None:
            self.graph_config.load_screenshot(frame, video_name=self.current_video_name)
        self.status_bar_widget.setText("截图已就绪，可在 [车位管理] 和 [路线设置] 中共用")

    def _switch_page(self, index: int):
        self.stack.setCurrentIndex(index)
        self._set_nav_active(index)
        if index == 3:
            frame = state.get_config_screenshot()
            if frame is not None and hasattr(self, 'graph_config'):
                self.graph_config.load_screenshot(frame)
        elif index == 4:
            self._refresh_settings_page()

    def _wire_control_buttons(self):
        bar = self.control_bar
        bar.pause_btn.clicked.connect(self._on_pause)
        bar.resume_btn.clicked.connect(self._on_resume)
        bar.restart_btn.clicked.connect(self._on_restart)
        bar.reload_btn.clicked.connect(self._on_reload_config)

    def _init_slot_editor(self):
        try:
            get_latest_json(SLOTS_DIR)
        except Exception as e:
            logger.error("车位配置加载失败: %s", e)

    def _init_trend_chart(self):
        now = datetime.now()
        empty_data = [((now - timedelta(minutes=23 - i)).strftime("%H:%M"), 0.0) for i in range(24)]
        self._trend_history = deque(empty_data, maxlen=24)
        self.trend_chart.update_data(list(empty_data))

    def _on_pause(self):
        self._paused = True
        self.video_panel.set_status("视频已暂停")

    def _on_resume(self):
        self._paused = False
        self.video_panel.set_status("视频继续播放中")

    def _on_restart(self):
        if self.engine:
            self.engine.stop()
            self.engine.start()
        self._paused = False
        self.video_panel.set_status("视频已重新播放")

    def _on_video_changed(self, video_path: str):
        """车位管理页面更换视频时，同步更新引擎视频路径并自动匹配配置。"""
        from common.file_utils import get_latest_for_video
        if self.engine:
            self.engine.set_video_path(video_path)

            video_name = self.current_video_name
            # 先加载对应配置，再重启引擎（避免引擎用旧 slots 覆盖）
            slots_file = get_latest_for_video(SLOTS_DIR, video_name)
            if slots_file:
                config = load_json(slots_file)
                slots = config.get("slots", [])
                self.engine.set_slots(slots)
                state.set_slots(slots)
                self.status_bar_widget.setText(
                    f"视频已切换：{video_path} | 自动加载车位配置：{len(slots)} 个"
                )
                logger.info("自动加载车位配置: %s (%d 个)", slots_file, len(slots))
            else:
                self.engine.set_slots([])
                state.set_slots([])
                logger.info("无匹配车位配置，使用空配置")

            self.engine.stop()
            self.engine.start()
            self._paused = False
            self.video_panel.set_status(f"视频已切换：{os.path.basename(video_path)}")
            self._refresh_settings_page()
            logger.info("视频已同步切换: %s", video_path)

    def _on_reload_config(self):
        try:
            config_path = get_latest_json(SLOTS_DIR)
            config = load_json(config_path)
            slots = config.get("slots", [])
            if self.engine:
                self.engine.set_slots(slots)
            state.set_slots(slots)
            self.video_panel.set_status(f"配置已重载：{len(slots)} 个车位")
            self.status_bar_widget.setText(f"配置已重载：{len(slots)} 个车位")
        except Exception as e:
            self.video_panel.set_status(f"配置重载失败：{e}")

    def _start_refresh_timer(self):
        self._timer = QTimer()
        self._timer.timeout.connect(self._refresh_dashboard)
        self._timer.start(33)

    def _refresh_dashboard(self):
        if self._paused:
            return
        s = state.get_state()
        summary = state.get_summary()
        self.stat_cards.update(summary)
        self.region_table.update(s)
        self.free_slot_panel.update(s)
        self.event_log.update(s.get("events", []))
        frame = state.get_latest_frame()
        if frame is not None:
            self._display_frame(frame)
        engine_status = "运行中"
        if self._paused:
            engine_status = "已暂停"
        elif self.engine and not self.engine.is_running():
            engine_status = "已停止"
        status_text = (
            f"系统{engine_status} | 车位总数：{summary['total_slots']}"
            f" | 已占用：{summary['occupied_slots']}"
            f" | 空闲：{summary['free_slots']}"
            f" | 检测车辆：{summary['detected_cars']}"
        )
        self.video_panel.set_status(status_text)
        self.status_bar_widget.setText(status_text)
        self._trend_frame_counter += 1
        if self._trend_frame_counter >= 300:
            self._trend_frame_counter = 0
            total = summary.get("total_slots", 1) or 1
            rate = summary.get("occupied_slots", 0) / total
            label = datetime.now().strftime("%H:%M")
            self._trend_history.append((label, rate))
            self.trend_chart.update_data(list(self._trend_history))
            self.stats_detail.setText(
                f"当前占用率：{rate:.1%} | 总车位：{total}"
                f" | 已占用：{summary['occupied_slots']} | 空闲：{summary['free_slots']}"
            )

    def _display_frame(self, frame):
        h, w, ch = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        bytes_per_line = ch * w
        qt_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        self.video_panel.set_pixmap(QPixmap.fromImage(qt_img))

    def _on_settings_video_changed(self, text: str):
        """设置页面视频下拉框变化时，联动过滤车位和路线下拉框。"""
        if not text:
            return
        from common.file_utils import list_configs_for_video
        video_name = os.path.splitext(text)[0] if text.endswith('.mp4') else text

        self.settings_slot_combo.blockSignals(True)
        self.settings_slot_combo.clear()
        slots_list = list_configs_for_video(SLOTS_DIR, video_name)
        if slots_list:
            for f in slots_list:
                self.settings_slot_combo.addItem(os.path.basename(f), f)
            self.settings_slot_combo.setCurrentIndex(0)
        else:
            self.settings_slot_combo.addItem("（无车位配置）")
        self.settings_slot_combo.blockSignals(False)

        self.settings_graph_combo.blockSignals(True)
        self.settings_graph_combo.clear()
        graphs_list = list_configs_for_video(GRAPHS_DIR, video_name)
        if graphs_list:
            for f in graphs_list:
                self.settings_graph_combo.addItem(os.path.basename(f), f)
            self.settings_graph_combo.setCurrentIndex(0)
        else:
            self.settings_graph_combo.addItem("（无路线配置）")
        self.settings_graph_combo.blockSignals(False)

    def _on_apply_settings_config(self):
        """应用设置页面选中的配置。"""
        from common.file_utils import load_json
        video_text = self.settings_video_combo.currentText()
        if not video_text:
            QMessageBox.warning(self, "提示", "请先选择视频")
            return

        video_name = os.path.splitext(video_text)[0]
        full_video_path = os.path.join(os.path.dirname(VIDEO_PATH), video_text)

        if self.engine and os.path.exists(full_video_path):
            self.engine.set_video_path(full_video_path)

        slot_file = self.settings_slot_combo.currentData()
        if slot_file:
            config = load_json(slot_file)
            slots = config.get("slots", [])
            if self.engine:
                self.engine.set_slots(slots)
            state.set_slots(slots)
            logger.info("手动加载车位配置: %s", slot_file)

        if self.engine and os.path.exists(full_video_path):
            self.engine.stop()
            self.engine.start()

        self.video_panel.set_status(f"配置已应用：{video_text}")
        self.status_bar_widget.setText(f"配置已切换到：{video_text}")
        self._refresh_settings_page()

    def _on_config_table_double_click(self, row: int, col: int):
        """双击配置列表行快速切换。"""
        video_name = self.config_table.item(row, 0).text()
        if video_name:
            for i in range(self.settings_video_combo.count()):
                if self.settings_video_combo.itemText(i).startswith(video_name):
                    self.settings_video_combo.setCurrentIndex(i)
                    break
            self.stack.setCurrentIndex(4)
            self._on_apply_settings_config()

    def _refresh_settings_page(self):
        """刷新设置页面的当前配置概览、下拉框和配置列表。"""
        from common.file_utils import scan_all_videos, get_latest_for_video
        from PyQt5.QtWidgets import QTableWidgetItem
        import glob as _glob

        video_name = self.current_video_name
        active_video_path = self.engine.video_path if self.engine else VIDEO_PATH
        video_exists = "存在" if os.path.exists(active_video_path) else "缺失"

        slots_file = get_latest_for_video(SLOTS_DIR, video_name)
        graphs_file = get_latest_for_video(GRAPHS_DIR, video_name)
        slots_info = f"{os.path.basename(slots_file)}" if slots_file else "无关联车位配置"
        graphs_info = f"{os.path.basename(graphs_file)}" if graphs_file else "无关联路线配置"

        self.settings_overview.setText(
            f"视频：{active_video_path}  ({video_exists})\n\n"
            f"车位配置：{slots_info}\n"
            f"路线配置：{graphs_info}\n\n"
            f"API 地址：{API_HOST}:{API_PORT}"
        )

        video_dir = os.path.dirname(active_video_path) or os.path.dirname(VIDEO_PATH)
        all_videos = sorted(_glob.glob(os.path.join(video_dir, "*.mp4")))
        self.settings_video_combo.blockSignals(True)
        self.settings_video_combo.clear()
        for v in all_videos:
            self.settings_video_combo.addItem(os.path.basename(v))
        current_video_file = os.path.basename(active_video_path)
        if current_video_file:
            idx = self.settings_video_combo.findText(current_video_file)
            if idx >= 0:
                self.settings_video_combo.setCurrentIndex(idx)
        self.settings_video_combo.blockSignals(False)

        self._on_settings_video_changed(self.settings_video_combo.currentText())

        all_configs = scan_all_videos(SLOTS_DIR, GRAPHS_DIR)
        self.config_table.setRowCount(len(all_configs))
        for row, (vname, info) in enumerate(sorted(all_configs.items())):
            self.config_table.setItem(row, 0, QTableWidgetItem(vname))
            self.config_table.setItem(row, 1, QTableWidgetItem(str(info.get("slots_count", "-"))))
            self.config_table.setItem(row, 2, QTableWidgetItem(str(info.get("graph_nodes", "-"))))
            f = info.get("slots_file") or info.get("graphs_file", "")
            mtime = datetime.fromtimestamp(os.path.getmtime(f)).strftime("%m-%d %H:%M") if f and os.path.exists(f) else "-"
            self.config_table.setItem(row, 3, QTableWidgetItem(mtime))

    def closeEvent(self, event):
        if self.engine:
            self.engine.stop()
        super().closeEvent(event)
