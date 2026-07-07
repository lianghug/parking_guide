# desktop/widgets/trend_chart.py
"""占用率趋势柱状图 — 用 QPainter 绘制简易柱状图。"""
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QColor, QPen, QFont
from PyQt5.QtCore import Qt
from desktop.styles import COLOR_PRIMARY, COLOR_TEXT


class TrendChart(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(200)
        self._data: list = []  # list of (label, value) tuples

    def update_data(self, history: list):
        """
        history: list of (hour_label, occupancy_rate_0_to_1)
        """
        self._data = history[-24:]
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._data:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        margin_left, margin_right = 40, 20
        margin_top, margin_bottom = 20, 40
        chart_w = w - margin_left - margin_right
        chart_h = h - margin_top - margin_bottom
        bar_count = len(self._data)
        if bar_count == 0 or chart_w <= 0:
            painter.end()
            return

        bar_width = max(4, chart_w // bar_count - 4)
        bar_gap = 2

        # 坐标轴
        painter.setPen(QPen(QColor("#E5E6EB"), 1))
        painter.drawLine(margin_left, margin_top, margin_left, h - margin_bottom)
        painter.drawLine(margin_left, h - margin_bottom, w - margin_right, h - margin_bottom)

        axis_font = QFont("Microsoft YaHei", 18)
        painter.setFont(axis_font)

        for i, (label, value) in enumerate(self._data):
            x = margin_left + i * (chart_w // bar_count) + bar_gap
            bar_h = int(value * chart_h)
            bar_y = h - margin_bottom - bar_h

            painter.setBrush(QColor(COLOR_PRIMARY))
            painter.setPen(Qt.NoPen)
            painter.drawRect(x, bar_y, bar_width, max(bar_h, 1))

            if i % 4 == 0:
                painter.setPen(QColor(COLOR_TEXT))
                painter.drawText(x - 10, h - margin_bottom + 16, str(label))

        painter.end()
