# desktop/widgets/region_table.py
"""分区统计表格。"""
from PyQt5.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView,
    QVBoxLayout, QWidget, QLabel,
)
from common.region import extract_region
from desktop.styles import COLOR_TEXT, FONT_SIZE_LG


class RegionTable(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("分区统计")
        title.setStyleSheet(
            f"font-size: {FONT_SIZE_LG}px; font-weight: bold; color: {COLOR_TEXT};"
        )

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["区域", "总数", "占用", "空闲"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(title)
        layout.addWidget(self.table)

    def update(self, state_data: dict):
        slots = state_data.get("slots", [])
        status = state_data.get("slot_status", {})

        region_map: dict = {}
        for slot in slots:
            sid = slot.get("slot_id", "")
            region = extract_region(sid)
            region_map.setdefault(region, []).append(sid)

        self.table.setRowCount(len(region_map))
        for row, (region, slot_ids) in enumerate(sorted(region_map.items())):
            total = len(slot_ids)
            occupied = sum(1 for s in slot_ids if status.get(s, 0))
            free = total - occupied
            self.table.setItem(row, 0, QTableWidgetItem(str(region)))
            self.table.setItem(row, 1, QTableWidgetItem(str(total)))
            self.table.setItem(row, 2, QTableWidgetItem(str(occupied)))
            self.table.setItem(row, 3, QTableWidgetItem(str(free)))
