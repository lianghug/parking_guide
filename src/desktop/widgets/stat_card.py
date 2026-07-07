# desktop/widgets/stat_card.py
"""单个统计卡片 — 参数化：标题 + 大数字 + 颜色。"""
from PyQt5.QtWidgets import QFrame, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt
from desktop.styles import COLOR_TEXT, COLOR_TEXT_SECONDARY, RADIUS_MD, FONT_SIZE_SM, FONT_SIZE_XL


class StatCard(QFrame):
    def __init__(self, title: str, value: str = "0", accent_color: str = COLOR_TEXT):
        super().__init__()
        self.title = title
        self.accent_color = accent_color
        self._setup_ui(value)

    def _setup_ui(self, value: str):
        self.setObjectName("StatCard")
        self.setStyleSheet(f"""
            #StatCard {{
                background: white;
                border: 1px solid #E5E6EB;
                border-radius: {RADIUS_MD};
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        self.title_label = QLabel(self.title)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet(
            f"font-size: {FONT_SIZE_SM}px; color: {COLOR_TEXT_SECONDARY}; border: none;"
        )

        self.value_label = QLabel(str(value))
        self.value_label.setAlignment(Qt.AlignCenter)
        self.value_label.setStyleSheet(
            f"font-size: {FONT_SIZE_XL}px; font-weight: bold; color: {self.accent_color}; border: none;"
        )

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value):
        self.value_label.setText(str(value))
