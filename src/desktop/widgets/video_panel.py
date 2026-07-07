# desktop/widgets/video_panel.py
"""视频监控面板 — QLabel 显示画面 + 底部状态栏。"""
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from desktop.styles import COLOR_BG, COLOR_TEXT_SECONDARY, FONT_SIZE_MD


class VideoPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(640, 480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.image_label = QLabel("视频区域")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet(
            "background: #111; color: #ddd; border: 1px solid #444;"
        )
        self.image_label.setMinimumSize(640, 480)

        self.status_label = QLabel("系统初始化中...")
        self.status_label.setStyleSheet(
            f"font-size: {FONT_SIZE_MD}px; padding: 10px 16px;"
            f"background: {COLOR_BG}; color: {COLOR_TEXT_SECONDARY};"
        )

        layout.addWidget(self.image_label, stretch=1)
        layout.addWidget(self.status_label)

    def set_pixmap(self, pixmap: QPixmap):
        scaled = pixmap.scaled(
            self.image_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.image_label.setPixmap(scaled)

    def set_status(self, text: str):
        self.status_label.setText(text)
