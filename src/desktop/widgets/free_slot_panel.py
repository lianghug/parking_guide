# desktop/widgets/free_slot_panel.py
"""空闲车位清单面板。"""
from PyQt5.QtWidgets import QTextEdit, QVBoxLayout, QWidget, QLabel
from common.region import extract_region
from desktop.styles import COLOR_TEXT, FONT_SIZE_LG


class FreeSlotPanel(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("空闲车位清单")
        title.setStyleSheet(
            f"font-size: {FONT_SIZE_LG}px; font-weight: bold; color: {COLOR_TEXT};"
        )

        self.text = QTextEdit()
        self.text.setReadOnly(True)
        self.text.setPlaceholderText("空闲车位清单将在这里显示")

        layout.addWidget(title)
        layout.addWidget(self.text)

    def update(self, state_data: dict):
        slots = state_data.get("slots", [])
        status = state_data.get("slot_status", {})

        region_free: dict = {}
        for slot in slots:
            sid = slot.get("slot_id", "")
            if not status.get(sid, 0):
                region = extract_region(sid)
                region_free.setdefault(region, []).append(sid)

        lines = []
        for region in sorted(region_free.keys()):
            free_list = sorted(region_free[region])
            lines.append(f"{region}（{len(free_list)}个）：{'、'.join(free_list)}")
        self.text.setPlainText("\n\n".join(lines) if lines else "暂无空闲车位")
