import os, json, logging
from datetime import datetime

import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QInputDialog, QMessageBox,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap

from config.settings import GRAPHS_DIR
from detection import state
from desktop.styles import (
    COLOR_TEXT, COLOR_TEXT_SECONDARY, COLOR_BG,
    FONT_SIZE_MD, FONT_SIZE_SM,
)

logger = logging.getLogger(__name__)

NODE_COLORS = {
    "entry": (0, 255, 0),
    "exit": (0, 0, 255),
    "road": (255, 0, 0),
    "turn": (0, 255, 255),
}

NODE_TYPE_LABELS = {
    "entry": "入口", "exit": "出口",
    "road": "道路", "turn": "转弯",
}


class GraphConfigWidget(QWidget):

    def __init__(self):
        super().__init__()
        self._nodes: list = []
        self._edges: list = []
        self._base_image = None
        self._scale = 1.0
        self._offset_x = 0
        self._offset_y = 0
        self._node_type = "road"
        self._edge_direction = "both"
        self._selected_node = None
        self._node_counter = 0
        self._video_name: str = ""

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

        self.source_label = QLabel("底图来源：等待车位管理页面截图")
        self.source_label.setStyleSheet(
            f"font-size: {FONT_SIZE_SM}px; color: {COLOR_TEXT_SECONDARY};"
            f"padding: 6px 10px; border: 1px solid #ddd; border-radius: 4px;"
        )

        reuse_btn = QPushButton("使用车位管理截图")
        reuse_btn.setMinimumHeight(48)
        reuse_btn.setMinimumWidth(240)
        reuse_btn.setStyleSheet(self._accent_btn_style())
        reuse_btn.clicked.connect(self._on_reuse_screenshot)

        step1_layout.addWidget(self.source_label, stretch=1)
        step1_layout.addWidget(reuse_btn)
        main_layout.addWidget(step1_group)

        step2_layout = QHBoxLayout()
        step2_layout.setSpacing(12)

        self.map_label = QLabel("请先从车位管理页面截取底图")
        self.map_label.setAlignment(Qt.AlignCenter)
        self.map_label.setMinimumSize(640, 480)
        self.map_label.setStyleSheet(
            "background: #1a1a1a; color: #888; border: 1px solid #444;"
        )
        self.map_label.setMouseTracking(True)
        self.map_label.mousePressEvent = self._on_map_click
        step2_layout.addWidget(self.map_label, stretch=4)

        tool_panel = QVBoxLayout()
        tool_panel.setSpacing(8)

        node_group = QGroupBox("添加节点")
        node_group.setStyleSheet(self._group_style())
        node_layout = QVBoxLayout(node_group)
        self.node_btns = {}
        for ntype, label in [("entry", "入口"), ("exit", "出口"),
                              ("road", "道路"), ("turn", "转弯")]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setMinimumHeight(48)
            btn.clicked.connect(lambda checked, t=ntype: self._set_node_type(t))
            self.node_btns[ntype] = btn
            node_layout.addWidget(btn)
        self.node_btns["road"].setChecked(True)
        self._update_node_type_styles()
        tool_panel.addWidget(node_group)

        edge_group = QGroupBox("连线方向")
        edge_group.setStyleSheet(self._group_style())
        edge_layout = QVBoxLayout(edge_group)
        self.both_btn = QPushButton("双向")
        self.both_btn.setCheckable(True)
        self.both_btn.setChecked(True)
        self.both_btn.setMinimumHeight(48)
        self.fwd_btn = QPushButton("单向")
        self.fwd_btn.setCheckable(True)
        self.fwd_btn.setMinimumHeight(48)
        self.both_btn.clicked.connect(lambda: self._set_edge_dir("both"))
        self.fwd_btn.clicked.connect(lambda: self._set_edge_dir("forward"))
        edge_layout.addWidget(self.both_btn)
        edge_layout.addWidget(self.fwd_btn)
        self._update_edge_dir_styles()
        tool_panel.addWidget(edge_group)

        info_group = QGroupBox("图状态")
        info_group.setStyleSheet(self._group_style())
        info_layout = QVBoxLayout(info_group)
        self.node_count_label = QLabel("节点：0")
        self.node_count_label.setStyleSheet(f"font-size: {FONT_SIZE_MD}px;")
        self.edge_count_label = QLabel("连线：0")
        self.edge_count_label.setStyleSheet(f"font-size: {FONT_SIZE_MD}px;")
        self.connect_hint_label = QLabel("连线状态：未选择起点")
        self.connect_hint_label.setStyleSheet(f"font-size: {FONT_SIZE_SM}px; color: {COLOR_TEXT_SECONDARY};")
        self.connect_hint_label.setWordWrap(True)
        info_layout.addWidget(self.node_count_label)
        info_layout.addWidget(self.edge_count_label)
        info_layout.addWidget(self.connect_hint_label)
        tool_panel.addWidget(info_group)

        op_group = QGroupBox("操作")
        op_group.setStyleSheet(self._group_style())
        op_layout = QVBoxLayout(op_group)
        for label, slot in [("撤销", self._undo), ("删除选中节点", self._delete_selected_node),
                             ("清除所有连线", self._clear_edges), ("取消连线选择", self._cancel_selection)]:
            btn = QPushButton(label)
            btn.setMinimumHeight(44)
            btn.setStyleSheet(self._btn_style())
            btn.clicked.connect(slot)
            op_layout.addWidget(btn)
        tool_panel.addWidget(op_group)
        tool_panel.addStretch()

        tool_widget = QWidget()
        tool_widget.setLayout(tool_panel)
        tool_widget.setFixedWidth(420)
        step2_layout.addWidget(tool_widget)
        main_layout.addLayout(step2_layout, stretch=1)

        step3_layout = QHBoxLayout()
        step3_layout.addStretch()
        save_btn = QPushButton("保存路线配置到系统")
        save_btn.setMinimumHeight(54)
        save_btn.setMinimumWidth(260)
        save_btn.setStyleSheet(self._save_btn_style())
        save_btn.clicked.connect(self._save_to_file)
        step3_layout.addWidget(save_btn)
        step3_layout.addStretch()
        main_layout.addLayout(step3_layout)

        hint = QLabel(
            "操作提示：先选择节点类型（入口/出口/道路/转弯），再在地图上点击放置节点。"
            "点击已有节点选中为连线起点，再点击另一个节点完成连线并输入距离（米）。"
            "点击空白区域取消连线选择。所有坐标与监控视频画面一一对应。"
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
            "QPushButton { font-size: 22px; padding: 8px 14px; border: 1px solid #d0d0d0;"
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

    def _update_node_type_styles(self):
        for ntype, btn in self.node_btns.items():
            active = btn.isChecked()
            btn.setStyleSheet(
                f"QPushButton {{ font-size: 22px; font-weight: bold; padding: 10px 14px;"
                f"border: {'none' if active else '1px solid #d0d0d0'}; border-radius: 4px;"
                f"background: {'#165DFF' if active else '#ffffff'};"
                f"color: {'#ffffff' if active else '#333333'}; }}"
                f"QPushButton:hover {{ background: {'#0e42d6' if active else '#e8e8e8'}; }}"
            )

    def _update_edge_dir_styles(self):
        for btn in [self.both_btn, self.fwd_btn]:
            active = btn.isChecked()
            btn.setStyleSheet(
                f"QPushButton {{ font-size: 22px; font-weight: bold; padding: 10px 14px;"
                f"border: {'none' if active else '1px solid #d0d0d0'}; border-radius: 4px;"
                f"background: {'#165DFF' if active else '#ffffff'};"
                f"color: {'#ffffff' if active else '#333333'}; }}"
                f"QPushButton:hover {{ background: {'#0e42d6' if active else '#e8e8e8'}; }}"
            )

    def _on_reuse_screenshot(self):
        frame = state.get_config_screenshot()
        if frame is None:
            QMessageBox.warning(self, "提示",
                "暂无截图，请先在 [车位管理] 页面选择视频截取底图")
            return
        self._base_image = frame
        self.source_label.setText("底图来源：从车位管理页面共用截图")
        self._redraw()

    def load_screenshot(self, frame, video_name: str = None):
        self._base_image = frame
        if video_name:
            self._video_name = video_name
        self.source_label.setText(
            f"底图来源：从车位管理页面共用截图（{self._video_name or '未知视频'}）"
        )
        self._redraw()

    # PIL 中文绘制（cv2.putText 不支持中文）
    @staticmethod
    def _put_cn_text(img: np.ndarray, text: str, pos: tuple, color=(255, 255, 255), size=14):
        if not text:
            return
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)
        draw = ImageDraw.Draw(img_pil)
        font_paths = [
            "simhei.ttf", "msyh.ttc", "Microsoft YaHei.ttf",
            "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/msyh.ttc",
        ]
        font = None
        for fp in font_paths:
            try:
                font = ImageFont.truetype(fp, size)
                break
            except (IOError, OSError):
                continue
        if font is None:
            font = ImageFont.load_default()
        draw.text(pos, text, font=font, fill=color[::-1])
        rgb = np.array(img_pil)
        img[:] = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    # 画布重绘：label 尺寸画布 → 缩放底图居中 → 叠加标注（无二次缩放）
    def _redraw(self):
        if self._base_image is None:
            return
        h, w = self._base_image.shape[:2]
        lw = max(self.map_label.width() - 4, 640)
        lh = max(self.map_label.height() - 4, 480)
        scale = min(lw / w, lh / h) if w > 0 and h > 0 else 1.0
        self._scale = scale
        disp_w = int(w * scale)
        disp_h = int(h * scale)
        self._offset_x = int((lw - disp_w) / 2)
        self._offset_y = int((lh - disp_h) / 2)

        canvas = np.zeros((lh, lw, 3), dtype=np.uint8)
        canvas[:] = (30, 30, 30)
        scaled_img = cv2.resize(self._base_image, (disp_w, disp_h))
        canvas[self._offset_y:self._offset_y + disp_h,
               self._offset_x:self._offset_x + disp_w] = scaled_img

        for e in self._edges:
            n1_idx = self._find_node_by_id(e["from"])
            n2_idx = self._find_node_by_id(e["to"])
            if n1_idx is None or n2_idx is None:
                continue
            n1 = self._nodes[n1_idx]
            n2 = self._nodes[n2_idx]
            x1 = int(self._offset_x + n1["x"] * scale)
            y1 = int(self._offset_y + n1["y"] * scale)
            x2 = int(self._offset_x + n2["x"] * scale)
            y2 = int(self._offset_y + n2["y"] * scale)
            color = (0, 255, 255) if e.get("direction") == "forward" else (255, 255, 255)
            cv2.line(canvas, (x1, y1), (x2, y2), color, 2)
            mx, my = (x1 + x2) // 2, (y1 + y2) // 2
            cv2.putText(canvas, f"{e.get('weight', 1):.0f}",
                        (mx, my - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)

        for i, node in enumerate(self._nodes):
            cx = int(self._offset_x + node["x"] * scale)
            cy = int(self._offset_y + node["y"] * scale)
            color = NODE_COLORS.get(node["type"], (255, 255, 255))
            is_selected = (i == self._selected_node)
            radius = 8 if is_selected else 6
            cv2.circle(canvas, (cx, cy), radius, color, -1)
            if is_selected:
                cv2.circle(canvas, (cx, cy), 11, (255, 255, 255), 2)
            nlabel = f"{node['id']}({NODE_TYPE_LABELS.get(node['type'], node['type'])})"
            self._put_cn_text(canvas, nlabel, (cx + 10, cy + 4), (255, 255, 255), 12)

        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        bytes_per_line = 3 * lw
        qt_img = QImage(rgb.data, lw, lh, bytes_per_line, QImage.Format_RGB888)
        self.map_label.setPixmap(QPixmap.fromImage(qt_img))

    def _on_map_click(self, event):
        if self._base_image is None:
            return
        x, y = event.pos().x(), event.pos().y()
        ox = int((x - self._offset_x) / self._scale)
        oy = int((y - self._offset_y) / self._scale)

        if event.button() == Qt.LeftButton:
            hit = self._find_nearest_node(ox, oy, threshold=15)
            if hit is not None and self._selected_node is not None:
                self._connect_nodes(self._selected_node, hit)
                self._selected_node = None
                self.connect_hint_label.setText("连线状态：未选择起点")
            elif hit is not None:
                self._selected_node = hit
                node = self._nodes[hit]
                type_cn = NODE_TYPE_LABELS.get(node["type"], node["type"])
                self.connect_hint_label.setText(
                    f"连线起点已选中：节点 {node['id']}({type_cn})，再点击目标节点即可连线"
                )
            else:
                if ox < 0 or oy < 0:
                    return
                node = {"id": self._node_counter, "x": ox, "y": oy, "type": self._node_type}
                self._nodes.append(node)
                self._node_counter += 1
                self._selected_node = None
                self.connect_hint_label.setText("连线状态：未选择起点")
            self._update_status()
            self._redraw()

    def _find_node_by_id(self, nid):
        """根据 node id 查找在 self._nodes 中的列表索引，找不到返回 None。"""
        for i, n in enumerate(self._nodes):
            if n["id"] == nid:
                return i
        return None

    def _find_nearest_node(self, ox: int, oy: int, threshold: int = 15):
        """返回最近节点的列表索引，找不到返回 None。"""
        best = None
        best_dist = threshold * threshold + 1
        for i, node in enumerate(self._nodes):
            dx = node["x"] - ox
            dy = node["y"] - oy
            dist = dx * dx + dy * dy
            if dist < best_dist:
                best_dist = dist
                best = i
        return best

    def _connect_nodes(self, from_idx: int, to_idx: int):
        if from_idx == to_idx:
            QMessageBox.information(self, "提示", "不能连接自身")
            return
        from_id = self._nodes[from_idx]["id"]
        to_id = self._nodes[to_idx]["id"]
        for e in self._edges:
            if e["from"] == from_id and e["to"] == to_id:
                QMessageBox.information(self, "提示", "这两个节点已经连接")
                return
        from_type = NODE_TYPE_LABELS.get(self._nodes[from_idx]["type"], "")
        to_type = NODE_TYPE_LABELS.get(self._nodes[to_idx]["type"], "")
        weight, ok = QInputDialog.getDouble(
            self, "输入距离权重",
            f"节点 {from_id} ({from_type}) -> "
            f"节点 {to_id} ({to_type}) 的距离（米）:",
            50.0, 0.1, 9999.0, 1
        )
        if not ok:
            return
        self._edges.append({
            "from": from_id, "to": to_id,
            "direction": self._edge_direction, "weight": weight,
        })
        if self._edge_direction == "both":
            self._edges.append({
                "from": to_id, "to": from_id,
                "direction": "both", "weight": weight,
            })

    def _set_node_type(self, ntype: str):
        self._node_type = ntype
        for t, btn in self.node_btns.items():
            btn.setChecked(t == ntype)
        self._update_node_type_styles()

    def _set_edge_dir(self, direction: str):
        self._edge_direction = direction
        self.both_btn.setChecked(direction == "both")
        self.fwd_btn.setChecked(direction == "forward")
        self._update_edge_dir_styles()

    def _undo(self):
        if self._edges:
            last = self._edges.pop()
            if last.get("direction") == "both":
                for i in range(len(self._edges) - 1, -1, -1):
                    if (self._edges[i]["from"] == last["to"] and
                        self._edges[i]["to"] == last["from"] and
                        self._edges[i].get("direction") == "both"):
                        self._edges.pop(i)
                        break
        elif self._nodes:
            removed = self._nodes.pop()
            # Clean up orphaned edges referencing the removed node
            self._edges = [e for e in self._edges
                           if e["from"] != removed["id"] and e["to"] != removed["id"]]
            # 根据剩余节点重新计算 _node_counter（最大 id + 1）
            if self._nodes:
                self._node_counter = max(n["id"] for n in self._nodes) + 1
            else:
                self._node_counter = 0
        self._selected_node = None
        self.connect_hint_label.setText("连线状态：未选择起点")
        self._update_status()
        self._redraw()

    def _delete_selected_node(self):
        if self._selected_node is None:
            QMessageBox.information(self, "提示", "请先在画布上点击选中一个节点")
            return
        nid = self._nodes[self._selected_node]["id"]
        reply = QMessageBox.question(
            self, "确认删除", f"确认删除节点 {nid} 及其所有关联连线？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        self._nodes = [n for n in self._nodes if n["id"] != nid]
        self._edges = [e for e in self._edges if e["from"] != nid and e["to"] != nid]
        # Recalculate counter after deletion
        if self._nodes:
            self._node_counter = max(n["id"] for n in self._nodes) + 1
        else:
            self._node_counter = 0
        self._selected_node = None
        self.connect_hint_label.setText("连线状态：未选择起点")
        self._update_status()
        self._redraw()

    def _clear_edges(self):
        reply = QMessageBox.question(
            self, "确认", "确认清除所有连线？", QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self._edges.clear()
            self._selected_node = None
            self.connect_hint_label.setText("连线状态：未选择起点")
            self._update_status()
            self._redraw()

    def _cancel_selection(self):
        self._selected_node = None
        self.connect_hint_label.setText("连线状态：未选择起点")
        self._redraw()

    def _update_status(self):
        self.node_count_label.setText(f"节点：{len(self._nodes)}")
        self.edge_count_label.setText(f"连线：{len(self._edges)}")

    def _save_to_file(self):
        if not self._nodes:
            QMessageBox.warning(self, "提示", "没有路网节点可保存")
            return
        os.makedirs(GRAPHS_DIR, exist_ok=True)
        graph = []
        for node in self._nodes:
            node_entry = {
                "id": node["id"], "x": node["x"], "y": node["y"],
                "type": node["type"],
                "edges": [
                    {"to": e["to"], "direction": e["direction"],
                     "weight": e.get("weight", 1.0)}
                    for e in self._edges if e["from"] == node["id"]
                ],
            }
            graph.append(node_entry)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        prefix = self._video_name or "graph"
        save_path = os.path.join(GRAPHS_DIR, f"{prefix}_graph_{timestamp}.json")
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(graph, f, indent=2, ensure_ascii=False)
        logger.info("路网配置已保存: %s (%d 节点, %d 连线)",
                     save_path, len(self._nodes), len(self._edges))
        QMessageBox.information(
            self, "保存成功",
            f"已保存 {len(self._nodes)} 个节点、{len(self._edges)} 条连线的路网图到：\n{save_path}"
        )
