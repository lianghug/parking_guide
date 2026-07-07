import os
from collections import defaultdict
from common.file_utils import get_latest_json, load_json, get_latest_for_video
from common.region import extract_region


def build_map(graphs_dir: str = None, slots_dir: str = None, video_name=None) -> dict:
    if graphs_dir is None:
        base = os.path.join(os.path.dirname(__file__), "..", "config")
        graphs_dir = os.path.join(base, "graphs")
    if slots_dir is None:
        base = os.path.join(os.path.dirname(__file__), "..", "config")
        slots_dir = os.path.join(base, "slots")

    slots_file = get_latest_for_video(slots_dir, video_name) or get_latest_json(slots_dir)
    graphs_file = get_latest_for_video(graphs_dir, video_name) or get_latest_json(graphs_dir)
    nodes = load_json(graphs_file)
    slot_data = load_json(slots_file)
    slots = slot_data.get("slots", [])
    image_size = slot_data.get("image_size", {})

    region_points = defaultdict(list)
    region_slot_ids = defaultdict(list)
    for slot in slots:
        slot_id = slot.get("slot_id", "")
        region = extract_region(slot_id)
        region_slot_ids[region].append(slot_id)
        for p in slot.get("polygon", []):
            region_points[region].append(p)

    regions_data = []
    for region_name, points in region_points.items():
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        if not xs or not ys: continue
        polygon = [[min(xs), min(ys)], [max(xs), min(ys)], [max(xs), max(ys)], [min(xs), max(ys)]]
        regions_data.append({
            "region": region_name, "polygon": polygon, "slots": region_slot_ids[region_name],
        })

    return {"image_size": image_size, "nodes": nodes, "regions": regions_data}
