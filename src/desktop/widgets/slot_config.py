import os, json, logging
from datetime import datetime

import cv2, numpy as np
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QDoubleSpinBox, QGroupBox, QFileDialog, QMessageBox, QLineEdit,
    QComboBox, QInputDialog,
)
from PyQt5.QtCore import Qt, pyqtSignal, QPoint
from PyQt5.QtGui import QImage, QPixmap

from config.settings import SLOTS_DIR, VIDEO_PATH
from detection import state
from desktop.styles import (
    COLOR_TEXT, COLOR_TEXT_SECONDARY, COLOR_BG,
    FONT_SIZE_MD, FONT_SIZE_SM,
)

from tools.slot_annotator.id_manager import IdManager

logger = logging.getLogger(__name__)


class SlotConfigWidget(QWidget):
    screenshot_captured = pyqtSignal(object)
    video_changed = pyqtSignal(str)

    def __init__(self, video_path: str = None):
        super().__init__()
        self._slots: list = []
        self._id_manager = IdManager(default_prefix="A")
        self._selected_idx = -1
        self._drawing = False
        self._drag_start = None
        self._drag_end = None
        self._mode: str = "click"
        self._click_points: list = []
        self._cursor_pos = None
        self._base_image = None
        self._scale = 1.0
        self._offset_x = 0
        self._offset_y = 0
        self._display_w = 0
        self._display_h = 0
        self._video_path = video_path or VIDEO_PATH

        self._build_ui()
        existing = state.get_config_screenshot()
        if existing is not None:
            self._base_image = existing
            self._redraw()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 12, 16, 8)
        main_layout.setSpacing(10)

        step1_group = QGroupBox()
        step1_group.setStyleSheet(self._group_style())
        step1_layout = QHBoxLayout(step1_group)
        step1_layout.setSpacing(12)

        self.video_path_label = QLabel(self._video_path)
        self.video_path_label.setStyleSheet(
            f"font-size: {FONT_SIZE_SM}px; color: {COLOR_TEXT_SECONDARY};"
            f"padding: 6px 10px; border: 1px solid #ddd; border-radius: 4px;"
        )
        self.video_path_label.setWordWrap(True)

        capture_btn = QPushButton("选择视频并截取底图")
        capture_btn.setMinimumHeight(48)
        capture_btn.setMinimumWidth(240)
        capture_btn.setStyleSheet(self._accent_btn_style())
        capture_btn.clicked.connect(self._on_select_and_capture)

        step1_layout.addWidget(QLabel("视频:"))
        step1_layout.addWidget(self.video_path_label, stretch=1)
        step1_layout.addWidget(capture_btn)
        main_layout.addWidget(step1_group)

        step2_layout = QHBoxLayout()
        step2_layout.setSpacing(12)

        self.image_label = QLabel("请先选择视频并截取底图")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumSize(640, 480)
        self.image_label.setStyleSheet(
            "background: #1a1a1a; color: #888; border: 1px solid #444;"
        )
        self.image_label.setMouseTracking(True)
        self.image_label.mousePressEvent = self._on_mouse_press
        self.image_label.mouseMoveEvent = self._on_mouse_move
        self.image_label.mouseReleaseEvent = self._on_mouse_release
        step2_layout.addWidget(self.image_label, stretch=4)

        tool_panel = QVBoxLayout()
        tool_panel.setSpacing(8)

        mode_group = QGroupBox("操作模式")
        mode_group.setStyleSheet(self._group_style())
        mode_layout = QVBoxLayout(mode_group)
        self.click_mode_btn = QPushButton("[点击画框] 点击四点标注车位")
        self.click_mode_btn.setCheckable(True)
        self.click_mode_btn.setChecked(True)
        self.click_mode_btn.setMinimumHeight(50)
        self.click_mode_btn.setStyleSheet(self._mode_btn_style(True))
        self.click_mode_btn.clicked.connect(lambda: self._set_mode("click"))

        self.drag_mode_btn = QPushButton("[拖拽画框] 按住拖拽矩形标注车位")
        self.drag_mode_btn.setCheckable(True)
        self.drag_mode_btn.setMinimumHeight(50)
        self.drag_mode_btn.setStyleSheet(self._mode_btn_style(False))
        self.drag_mode_btn.clicked.connect(lambda: self._set_mode("drag"))

        self.edit_mode_btn = QPushButton("[编辑模式] 点击选中/修改/删除车位")
        self.edit_mode_btn.setCheckable(True)
        self.edit_mode_btn.setMinimumHeight(50)
        self.edit_mode_btn.setStyleSheet(self._mode_btn_style(False))
        self.edit_mode_btn.clicked.connect(lambda: self._set_mode("edit"))

        mode_layout.addWidget(self.click_mode_btn)
        mode_layout.addWidget(self.drag_mode_btn)
        mode_layout.addWidget(self.edit_mode_btn)
        tool_panel.addWidget(mode_group)

        info_group = QGroupBox("标注状态")
        info_group.setStyleSheet(self._group_style())
        info_layout = QVBoxLayout(info_group)
        partition_row = QHBoxLayout()
        partition_row.addWidget(QLabel("分区字母:"))
        self.prefix_combo = QComboBox()
        self.prefix_combo.setMinimumHeight(40)
        self.prefix_combo.setStyleSheet(
            f"font-size: {FONT_SIZE_MD}px; padding: 4px 8px;"
        )
        self.prefix_combo.currentTextChanged.connect(self._on_prefix_changed)
        partition_row.addWidget(self.prefix_combo)
        info_layout.addLayout(partition_row)

        self.slot_count_label = QLabel("已标注：0 个")
        self.slot_count_label.setStyleSheet(f"font-size: {FONT_SIZE_MD}px;")
        self.next_id_label = QLabel("下一编号：A01")
        self.next_id_label.setStyleSheet(f"font-size: {FONT_SIZE_MD}px;")
        info_layout.addWidget(self.slot_count_label)
        info_layout.addWidget(self.next_id_label)

        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet(
            f"font-size: {FONT_SIZE_SM}px; color: {COLOR_TEXT_SECONDARY};"
        )
        info_layout.addWidget(self.stats_label)

        tool_panel.addWidget(info_group)

        batch_group = QGroupBox("批量自动生成")
        batch_group.setStyleSheet(self._group_style())
        batch_layout = QVBoxLayout(batch_group)
        batch_layout.addWidget(QLabel("一行车位数量:"))
        self.batch_cols = QSpinBox()
        self.batch_cols.setRange(1, 50)
        self.batch_cols.setValue(6)
        self.batch_cols.setMinimumHeight(40)
        batch_layout.addWidget(self.batch_cols)

        batch_layout.addWidget(QLabel("总行数:"))
        self.batch_rows = QSpinBox()
        self.batch_rows.setRange(1, 50)
        self.batch_rows.setValue(4)
        self.batch_rows.setMinimumHeight(40)
        batch_layout.addWidget(self.batch_rows)

        batch_layout.addWidget(QLabel("间距比例 (>=1.0):"))
        self.batch_gap = QDoubleSpinBox()
        self.batch_gap.setRange(1.0, 2.0)
        self.batch_gap.setSingleStep(0.05)
        self.batch_gap.setValue(1.1)
        self.batch_gap.setMinimumHeight(40)
        batch_layout.addWidget(self.batch_gap)

        auto_gen_btn = QPushButton("自动生成")
        auto_gen_btn.setMinimumHeight(48)
        auto_gen_btn.setStyleSheet(self._accent_btn_style())
        auto_gen_btn.clicked.connect(self._auto_generate)
        batch_layout.addWidget(auto_gen_btn)
        tool_panel.addWidget(batch_group)

        undo_group = QGroupBox("撤销与清理")
        undo_group.setStyleSheet(self._group_style())
        undo_layout = QVBoxLayout(undo_group)
        for label, slot in [("撤销", self._undo), ("删除选中", self._delete_selected), ("清空全部", self._clear_all)]:
            btn = QPushButton(label)
            btn.setMinimumHeight(44)
            btn.setStyleSheet(self._btn_style())
            btn.clicked.connect(slot)
            undo_layout.addWidget(btn)
        tool_panel.addWidget(undo_group)

        edit_id_group = QGroupBox("修改选中车位编号")
        edit_id_group.setStyleSheet(self._group_style())
        edit_id_layout = QVBoxLayout(edit_id_group)
        self.selected_label = QLabel("未选中")
        self.selected_label.setStyleSheet(f"font-size: {FONT_SIZE_MD}px; color: {COLOR_TEXT_SECONDARY};")
        self.selected_label.setWordWrap(True)
        edit_id_layout.addWidget(self.selected_label)
        id_row = QHBoxLayout()
        self.slot_id_edit = QLineEdit()
        self.slot_id_edit.setPlaceholderText("输入新车位编号")
        self.slot_id_edit.setMinimumHeight(44)
        self.slot_id_edit.setStyleSheet(f"font-size: {FONT_SIZE_MD}px; padding: 6px 10px;")
        id_row.addWidget(self.slot_id_edit)
        apply_id_btn = QPushButton("应用")
        apply_id_btn.setMinimumHeight(44)
        apply_id_btn.setMinimumWidth(80)
        apply_id_btn.setStyleSheet(self._accent_btn_style())
        apply_id_btn.clicked.connect(self._apply_slot_id)
        id_row.addWidget(apply_id_btn)
        edit_id_layout.addLayout(id_row)
        tool_panel.addWidget(edit_id_group)
        tool_panel.addStretch()

        tool_widget = QWidget()
        tool_widget.setLayout(tool_panel)
        tool_widget.setFixedWidth(420)
        step2_layout.addWidget(tool_widget)
        main_layout.addLayout(step2_layout, stretch=1)

        step3_layout = QHBoxLayout()
        step3_layout.addStretch()
        save_btn = QPushButton("保存车位配置到系统")
        save_btn.setMinimumHeight(54)
        save_btn.setMinimumWidth(260)
        save_btn.setStyleSheet(self._save_btn_style())
        save_btn.clicked.connect(self._save_to_file)
        step3_layout.addWidget(save_btn)
        step3_layout.addStretch()
        main_layout.addLayout(step3_layout)

        hint = QLabel(
            "操作提示：[点击画框]模式下左键点击4个点自动闭合生成一个车位（右键撤销上一个点）。"
            "[拖拽画框]模式下按住鼠标左键拖拽矩形框标注车位。"
            "[编辑]模式下点击已有车位可选中后删除或修改编号。"
            "通过分区下拉框切换字母前缀（A区/B区/C区），每个分区独立编号。"
            "保存后的配置坐标与监控视频画面一一对应。"
        )
        hint.setStyleSheet(
            f"font-size: {FONT_SIZE_MD}px; color: {COLOR_TEXT_SECONDARY};"
            f"padding: 10px 14px; background: {COLOR_BG}; border-radius: 4px;"
        )
        hint.setWordWrap(True)
        hint.setMinimumHeight(36)
        main_layout.addWidget(hint)

    @staticmethod
    def _group_style():
        return (
            "QGroupBox { font-weight: bold; font-size: 24px; padding-top: 22px; }"
            "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }"
        )

    @staticmethod
    def _btn_style():
        return (
            "QPushButton { font-size: 22px; padding: 8px 16px; border: 1px solid #d0d0d0;"
            "border-radius: 4px; background: #ffffff; color: #333333; }"
            "QPushButton:hover { background: #e8e8e8; }"
        )

    @staticmethod
    def _accent_btn_style():
        return (
            "QPushButton { font-size: 22px; font-weight: bold; padding: 10px 22px;"
            "border: none; border-radius: 4px; background: #165DFF; color: white; }"
            "QPushButton:hover { background: #0e42d6; }"
        )

    @staticmethod
    def _save_btn_style():
        return (
            "QPushButton { font-size: 26px; font-weight: bold;"
            "background: #165DFF; color: white;"
            "border: none; border-radius: 6px; padding: 12px 32px; }"
            "QPushButton:hover { background: #0e42d6; }"
        )

    def _mode_btn_style(self, active: bool):
        color = "#165DFF" if active else "#ffffff"
        text_color = "#ffffff" if active else "#333333"
        border = "none" if active else "1px solid #d0d0d0"
        return (
            f"QPushButton {{ font-size: 22px; font-weight: bold; padding: 10px 14px;"
            f"border: {border}; border-radius: 4px;"
            f"background: {color}; color: {text_color}; }}"
            f"QPushButton:hover {{ background: {'#0e42d6' if active else '#e8e8e8'}; }}"
        )

    def _on_select_and_capture(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择监控视频", "",
            "视频文件 (*.mp4 *.avi *.mov *.mkv);;所有文件 (*)"
        )
        if not path:
            return
        if not os.path.isfile(path):
            QMessageBox.warning(self, "错误", f"视频文件不存在：{path}")
            return
        self._video_path = path
        self.video_path_label.setText(path)
        self.video_changed.emit(path)
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            QMessageBox.warning(self, "错误", "无法打开视频文件")
            return
        ret, frame = cap.read()
        cap.release()
        if not ret:
            QMessageBox.warning(self, "错误", "无法读取视频帧")
            return
        self._base_image = frame
        state.set_config_screenshot(frame)
        self.screenshot_captured.emit(frame)
        self._slots.clear()
        self._id_manager.reset()
        self._update_prefix_combo()
        self._selected_idx = -1
        self._update_status()
        self._redraw()
        logger.info("截图底图已就绪: %dx%d", frame.shape[1], frame.shape[0])

    # 图像重绘：创建 label 尺寸画布 → 缩放底图居中 → 叠加标注（无二次缩放）
    def _redraw(self):
        if self._base_image is None:
            return
        h, w = self._base_image.shape[:2]
        lw = max(self.image_label.width() - 4, 640)
        lh = max(self.image_label.height() - 4, 480)
        scale = min(lw / w, lh / h) if w > 0 and h > 0 else 1.0
        self._scale = scale
        disp_w = int(w * scale)
        disp_h = int(h * scale)
        self._offset_x = int((lw - disp_w) / 2)
        self._offset_y = int((lh - disp_h) / 2)
        self._display_w = lw
        self._display_h = lh

        canvas = np.zeros((lh, lw, 3), dtype=np.uint8)
        canvas[:] = (30, 30, 30)
        scaled_img = cv2.resize(self._base_image, (disp_w, disp_h))
        canvas[self._offset_y:self._offset_y + disp_h,
               self._offset_x:self._offset_x + disp_w] = scaled_img

        for i, slot in enumerate(self._slots):
            pts = np.array([
                [int(self._offset_x + p[0] * scale),
                 int(self._offset_y + p[1] * scale)]
                for p in slot["polygon"]
            ], np.int32)
            color = (0, 255, 255) if i == self._selected_idx else (0, 255, 0)
            thickness = 3 if i == self._selected_idx else 2
            cv2.polylines(canvas, [pts], True, color, thickness)
            tx, ty = pts[0][0], max(pts[0][1] - 6, 12)
            cv2.putText(canvas, slot["slot_id"], (int(tx), int(ty)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

        if self._mode == "click" and self._click_points:
            # _click_points 已经是 widget 坐标，直接使用，不需要变换
            pts_display = [(int(px), int(py)) for px, py in self._click_points]
            for i, pt in enumerate(pts_display):
                cv2.circle(canvas, pt, 5, (0, 0, 255), -1)
                cv2.putText(canvas, str(i + 1),
                            (pt[0] + 8, pt[1] - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
            for i in range(len(pts_display) - 1):
                cv2.line(canvas, pts_display[i], pts_display[i + 1],
                         (0, 0, 255), 2)
            if (self._cursor_pos is not None and
                    self._cursor_pos[0] >= 0 and self._cursor_pos[1] >= 0):
                cv2.line(canvas, pts_display[-1],
                         (int(self._cursor_pos[0]), int(self._cursor_pos[1])),
                         (0, 100, 255), 1, cv2.LINE_AA)

        if self._drawing and self._drag_start and self._drag_end:
            cv2.rectangle(canvas,
                          (self._drag_start.x(), self._drag_start.y()),
                          (self._drag_end.x(), self._drag_end.y()),
                          (0, 0, 255), 2)

        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        bytes_per_line = 3 * lw
        qt_img = QImage(rgb.data, lw, lh, bytes_per_line, QImage.Format_RGB888)
        self.image_label.setPixmap(QPixmap.fromImage(qt_img))

    # 显示坐标 → 原图坐标
    def _display_to_original(self, x: int, y: int) -> list:
        ox = int((x - self._offset_x) / self._scale)
        oy = int((y - self._offset_y) / self._scale)
        return [max(0, ox), max(0, oy)]

    def _on_mouse_press(self, event):
        if self._base_image is None:
            return
        x, y = event.pos().x(), event.pos().y()
        if event.button() == Qt.LeftButton:
            if self._mode == "click":
                self._click_points.append((x, y))
                if len(self._click_points) == 4:
                    poly = [self._display_to_original(px, py)
                            for px, py in self._click_points]
                    slot_id = self._id_manager.next_id()
                    self._slots.append({
                        "slot_id": slot_id, "type": "custom", "polygon": poly,
                    })
                    self._click_points.clear()
                    self._update_status()
                self._redraw()
            elif self._mode == "drag":
                self._drawing = True
                self._drag_start = QPoint(x, y)
                self._drag_end = QPoint(x, y)
            elif self._mode == "edit":
                self._selected_idx = -1
                self.selected_label.setText("未选中")
                self.slot_id_edit.clear()
                for i, slot in enumerate(self._slots):
                    pts = np.array([
                        [int(self._offset_x + p[0] * self._scale),
                         int(self._offset_y + p[1] * self._scale)]
                        for p in slot["polygon"]
                    ], np.int32)
                    if cv2.pointPolygonTest(pts, (float(x), float(y)), False) >= 0:
                        self._selected_idx = i
                        self.selected_label.setText(f"已选中：{slot['slot_id']}")
                        self.slot_id_edit.setText(slot["slot_id"])
                        break
                self._update_status()
                self._redraw()
        elif event.button() == Qt.RightButton:
            if self._mode == "click" and self._click_points:
                self._click_points.pop()
                self._redraw()
            elif self._mode == "edit" and self._selected_idx >= 0:
                removed = self._slots.pop(self._selected_idx)
                self._id_manager.undo(removed["slot_id"])
                self._selected_idx = -1
                self.selected_label.setText("未选中")
                self.slot_id_edit.clear()
                self._update_status()
                self._redraw()

    def _on_mouse_move(self, event):
        x, y = event.pos().x(), event.pos().y()
        self._cursor_pos = (x, y)
        if self._drawing:
            self._drag_end = QPoint(x, y)
            self._redraw()
        elif self._mode == "click" and self._click_points:
            self._redraw()

    def _on_mouse_release(self, event):
        if event.button() == Qt.LeftButton and self._mode == "drag" and self._drawing:
            self._drawing = False
            ex, ey = event.pos().x(), event.pos().y()
            x1 = min(self._drag_start.x(), ex)
            y1 = min(self._drag_start.y(), ey)
            x2 = max(self._drag_start.x(), ex)
            y2 = max(self._drag_start.y(), ey)
            if abs(x2 - x1) < 10 or abs(y2 - y1) < 10:
                self._drag_start = None
                self._drag_end = None
                self._redraw()
                return
            p1 = self._display_to_original(x1, y1)
            p2 = self._display_to_original(x2, y1)
            p3 = self._display_to_original(x2, y2)
            p4 = self._display_to_original(x1, y2)
            slot_id = self._id_manager.next_id()
            self._slots.append({
                "slot_id": slot_id, "type": "custom",
                "polygon": [p1, p2, p3, p4],
            })
            self._drag_start = None
            self._drag_end = None
            self._update_status()
            self._redraw()

    def _set_mode(self, mode: str):
        """切换操作模式。click / drag / edit 三者互斥。"""
        self._mode = mode
        self._click_points.clear()
        self._drawing = False
        self._drag_start = None
        self._drag_end = None
        self._selected_idx = -1
        self.selected_label.setText("未选中")
        self.slot_id_edit.clear()

        self.click_mode_btn.setChecked(mode == "click")
        self.click_mode_btn.setStyleSheet(self._mode_btn_style(mode == "click"))
        self.drag_mode_btn.setChecked(mode == "drag")
        self.drag_mode_btn.setStyleSheet(self._mode_btn_style(mode == "drag"))
        self.edit_mode_btn.setChecked(mode == "edit")
        self.edit_mode_btn.setStyleSheet(self._mode_btn_style(mode == "edit"))
        self._redraw()

    def _on_prefix_changed(self, text: str):
        if not text:
            return
        if text == "新建分区...":
            new_prefix, ok = QInputDialog.getText(
                self, "新建分区", "输入分区字母（如 A、B、C）："
            )
            if ok and new_prefix.strip().isalpha():
                p = new_prefix.strip().upper()
                hint = self._id_manager.switch_prefix(p)
                self._update_prefix_combo()
                self._update_status()
            else:
                self.prefix_combo.blockSignals(True)
                self.prefix_combo.setCurrentText(self._id_manager.current_prefix())
                self.prefix_combo.blockSignals(False)
        elif text.isalpha():
            self._id_manager.switch_prefix(text)
            self._update_status()

    def _update_prefix_combo(self):
        self.prefix_combo.blockSignals(True)
        self.prefix_combo.clear()
        for p in self._id_manager.all_prefixes():
            self.prefix_combo.addItem(p)
        self.prefix_combo.addItem("新建分区...")
        self.prefix_combo.setCurrentText(self._id_manager.current_prefix())
        self.prefix_combo.blockSignals(False)

    # 按行列参数在图像中央区域均匀生成车位矩形
    def _auto_generate(self):
        if self._base_image is None:
            QMessageBox.warning(self, "提示", "请先选择视频截取底图")
            return
        cols = self.batch_cols.value()
        rows = self.batch_rows.value()
        gap = self.batch_gap.value()
        h, w = self._base_image.shape[:2]
        margin_x = w * 0.05
        margin_y = h * 0.05
        avail_w = w - 2 * margin_x
        avail_h = h - 2 * margin_y
        cell_w = avail_w / cols
        cell_h = avail_h / rows
        slot_w = cell_w / gap
        slot_h = cell_h / gap
        for r in range(rows):
            for c in range(cols):
                cx = margin_x + c * cell_w + (cell_w - slot_w) / 2
                cy = margin_y + r * cell_h + (cell_h - slot_h) / 2
                p1 = [int(cx), int(cy)]
                p2 = [int(cx + slot_w), int(cy)]
                p3 = [int(cx + slot_w), int(cy + slot_h)]
                p4 = [int(cx), int(cy + slot_h)]
                slot_id = self._id_manager.next_id()
                self._slots.append({
                    "slot_id": slot_id, "type": "auto",
                    "polygon": [p1, p2, p3, p4],
                })
        self._update_status()
        self._redraw()

    def _undo(self):
        if self._slots:
            removed = self._slots.pop()
            self._id_manager.undo(removed["slot_id"])
        elif self._mode == "click" and self._click_points:
            self._click_points.pop()
        self._selected_idx = -1
        self.selected_label.setText("未选中")
        self.slot_id_edit.clear()
        self._update_status()
        self._redraw()

    def _delete_selected(self):
        if self._selected_idx >= 0 and self._selected_idx < len(self._slots):
            removed = self._slots.pop(self._selected_idx)
            self._id_manager.undo(removed["slot_id"])
            self._selected_idx = -1
            self.selected_label.setText("未选中")
            self.slot_id_edit.clear()
            self._update_status()
            self._redraw()

    def _clear_all(self):
        reply = QMessageBox.question(
            self, "确认清空", "确认清空所有车位标注？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._slots.clear()
            self._id_manager.reset()
            self._update_prefix_combo()
            self._selected_idx = -1
            self.selected_label.setText("未选中")
            self.slot_id_edit.clear()
            self._update_status()
            self._redraw()

    def _apply_slot_id(self):
        if self._selected_idx < 0 or self._selected_idx >= len(self._slots):
            QMessageBox.information(self, "提示", "请先在编辑模式下点击选中一个车位")
            return
        new_id = self.slot_id_edit.text().strip()
        if not new_id:
            QMessageBox.warning(self, "提示", "编号不能为空")
            return
        for i, slot in enumerate(self._slots):
            if i != self._selected_idx and slot["slot_id"] == new_id:
                QMessageBox.warning(self, "提示", f"编号 {new_id} 已存在，请使用其他编号")
                return
        old_id = self._slots[self._selected_idx]["slot_id"]
        self._slots[self._selected_idx]["slot_id"] = new_id
        self.selected_label.setText(f"已选中：{new_id}")
        logger.info("车位编号已修改: %s -> %s", old_id, new_id)
        self._redraw()

    def _update_status(self):
        self.slot_count_label.setText(f"已标注：{len(self._slots)} 个")
        self.next_id_label.setText(f"下一编号：{self._id_manager.peek_next()}")
        stats = self._id_manager.stats()
        if stats:
            parts = [f"{p}区 {n}个" for p, n in sorted(stats.items())]
            if hasattr(self, 'stats_label'):
                self.stats_label.setText(" | ".join(parts))
        self._update_prefix_combo()

    def load_slots_from_frame(self, frame):
        self._base_image = frame
        self._slots.clear()
        self._id_manager.reset()
        self._update_prefix_combo()
        self._selected_idx = -1
        self._update_status()
        self._redraw()

    def _save_to_file(self):
        if not self._slots:
            QMessageBox.warning(self, "提示", "没有车位标注数据可保存")
            return
        os.makedirs(SLOTS_DIR, exist_ok=True)
        # 用视频文件名作为前缀，与视频路径同步
        video_name = os.path.splitext(os.path.basename(self._video_path))[0]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = os.path.join(SLOTS_DIR, f"{video_name}_slots_{timestamp}.json")
        h, w = self._base_image.shape[:2] if self._base_image is not None else (0, 0)
        data = {
            "camera_id": video_name,
            "image_size": {"width": w, "height": h},
            "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "slots": self._slots,
        }
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info("车位配置已保存: %s (%d 个车位)", save_path, len(self._slots))
        QMessageBox.information(
            self, "保存成功",
            f"已保存 {len(self._slots)} 个车位配置到：\n{save_path}"
        )
