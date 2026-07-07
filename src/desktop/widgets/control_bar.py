# desktop/widgets/control_bar.py
"""底部控制按钮栏。"""
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QPushButton
from desktop.styles import FONT_SIZE_MD


class ControlBar(QWidget):
    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        self.pause_btn = QPushButton("暂停")
        self.resume_btn = QPushButton("继续")
        self.restart_btn = QPushButton("重播")
        self.reload_btn = QPushButton("重载配置")

        for btn in [self.pause_btn, self.resume_btn, self.restart_btn, self.reload_btn]:
            btn.setMinimumHeight(48)
            btn.setStyleSheet(f"""
                QPushButton {{
                    font-size: {FONT_SIZE_MD}px;
                    font-weight: bold;
                    padding: 10px 20px;
                    border: 1px solid #d0d0d0;
                    border-radius: 6px;
                    background: #ffffff;
                    color: #333333;
                }}
                QPushButton:hover {{
                    background: #e8e8e8;
                }}
                QPushButton:pressed {{
                    background: #d0d0d0;
                }}
            """)
            layout.addWidget(btn)
