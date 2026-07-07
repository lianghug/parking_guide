import threading
from collections import deque
from datetime import datetime

_lock = threading.Lock()
_slots: list = []
_slot_status: dict = {}
_cars: list = []
_events: deque = deque(maxlen=100)
_latest_frame = None
_config_screenshot = None


def set_slots(slots: list) -> None:
    global _slots
    with _lock:
        _slots = slots


def set_slot_status(status: dict) -> None:
    global _slot_status, _events
    with _lock:
        for slot_id, is_occupied in status.items():
            old = _slot_status.get(slot_id, 0)
            if old != is_occupied:
                _events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "slot_id": slot_id,
                    "from_status": old,
                    "to_status": is_occupied,
                })
        _slot_status = dict(status)


def set_cars(cars: list) -> None:
    global _cars
    with _lock:
        _cars = list(cars)


def get_state() -> dict:
    with _lock:
        return {
            "slots": list(_slots),
            "slot_status": dict(_slot_status),
            "cars": list(_cars),
            "events": list(_events),
        }


def get_summary() -> dict:
    with _lock:
        total = len(_slots)
        occupied = sum(1 for s in _slots if _slot_status.get(s.get("slot_id"), 0))
        return {
            "total_slots": total,
            "occupied_slots": occupied,
            "free_slots": total - occupied,
            "detected_cars": len(_cars),
        }


def get_events(count: int = 20) -> list:
    with _lock:
        events = list(_events)
        return events[-count:][::-1]


def set_latest_frame(frame) -> None:
    global _latest_frame
    with _lock:
        _latest_frame = frame.copy() if frame is not None else None


def get_latest_frame():
    with _lock:
        return _latest_frame


def set_config_screenshot(frame) -> None:
    global _config_screenshot
    with _lock:
        _config_screenshot = frame.copy() if frame is not None else None


def get_config_screenshot():
    with _lock:
        return _config_screenshot
