# desktop/widgets/stat_card_group.py
"""统计卡片组 — 4 个 StatCard 水平排列。"""
from PyQt5.QtWidgets import QWidget, QHBoxLayout
from desktop.styles import COLOR_PRIMARY, COLOR_DANGER, COLOR_SUCCESS, COLOR_WARNING
from .stat_card import StatCard


class StatCardGroup(QWidget):
    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.total_card = StatCard("车位总数", "0", COLOR_PRIMARY)
        self.occupied_card = StatCard("占用车位", "0", COLOR_DANGER)
        self.free_card = StatCard("空闲车位", "0", COLOR_SUCCESS)
        self.car_card = StatCard("检测车辆", "0", COLOR_WARNING)

        for card in [self.total_card, self.occupied_card, self.free_card, self.car_card]:
            layout.addWidget(card)

    def update(self, state_data: dict):
        total = state_data.get("total_slots", 0)
        occupied = state_data.get("occupied_slots", 0)
        free = state_data.get("free_slots", total - occupied)
        cars = state_data.get("detected_cars", 0)
        self.total_card.set_value(total)
        self.occupied_card.set_value(occupied)
        self.free_card.set_value(free)
        self.car_card.set_value(cars)
