import cv2, numpy as np

class SlotManager:
    def __init__(self, occupy_threshold=5, free_threshold=5):
        self.OCCUPY_THRESHOLD = occupy_threshold
        self.FREE_THRESHOLD = free_threshold
        self.slot_counters = {}

    def point_in_polygon(self, point, polygon):
        return cv2.pointPolygonTest(np.array(polygon, np.int32), point, False) >= 0

    def compute_slot_status(self, slots, cars):
        status = {}
        for slot in slots:
            slot_id = slot["slot_id"]
            if slot_id not in self.slot_counters:
                self.slot_counters[slot_id] = 0

            is_occupied_now = False
            for cx, cy, _ in cars:
                if self.point_in_polygon((cx, cy), slot["polygon"]):
                    is_occupied_now = True
                    break

            # 滞后滤波：连续 N 帧判定状态，防止闪烁
            if is_occupied_now:
                self.slot_counters[slot_id] = min(self.slot_counters[slot_id] + 1, self.OCCUPY_THRESHOLD)
            else:
                self.slot_counters[slot_id] = max(self.slot_counters[slot_id] - 1, -self.FREE_THRESHOLD)
            status[slot_id] = (self.slot_counters[slot_id] >= self.OCCUPY_THRESHOLD)
        return status
