import cv2, numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont

FONT_SIZE = 20

def get_resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

font_path = get_resource_path("assets/fonts/msyh.ttc")
try:
    font = ImageFont.truetype(font_path, FONT_SIZE)
except Exception:
    font = ImageFont.load_default()


def draw_slots(frame, slots, status):
    for slot in slots:
        slot_id = slot["slot_id"]
        polygon = slot["polygon"]
        occupied = status.get(slot_id, False)
        color = (0, 0, 255) if occupied else (0, 255, 0)
        pts = np.array(polygon, np.int32)
        cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=2)

    # OpenCV → PIL 以支持中文状态标签
    img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img_pil)
    for slot in slots:
        slot_id = slot["slot_id"]
        polygon = slot["polygon"]
        occupied = status.get(slot_id, False)
        text = f"{slot_id}：{'已占用' if occupied else '空闲'}"
        color = (255, 0, 0) if occupied else (0, 255, 0)
        x, y = polygon[0]
        draw.text((x, y - 22), text, font=font, fill=color)
    frame[:] = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
