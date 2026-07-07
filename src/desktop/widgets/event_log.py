# desktop/widgets/event_log.py
"""事件日志面板 — 最近 N 条车位变化。"""
from PyQt5.QtWidgets import QListWidget, QVBoxLayout, QWidget, QLabel
from desktop.styles import COLOR_TEXT, FONT_SIZE_LG


class EventLog(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("事件日志")
        title.setStyleSheet(
            f"font-size: {FONT_SIZE_LG}px; font-weight: bold; color: {COLOR_TEXT};"
        )

        self.list_widget = QListWidget()
        layout.addWidget(title)
        layout.addWidget(self.list_widget)

    def update(self, events: list):
        self.list_widget.clear()
        for e in events[:50]:
            status_text = "占用" if e["to_status"] else "空闲"
            self.list_widget.addItem(
                f"{e['time']}  {e['slot_id']} → {status_text}"
            )
