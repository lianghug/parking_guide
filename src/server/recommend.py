import os
from collections import defaultdict
from common.file_utils import get_latest_json, load_json, get_latest_for_video
from common.graph import build_graph, dijkstra, find_nearest_node, find_entry_node
from common.region import extract_region

TOP_N = 3


def recommend_slots(car_position=(960, 1080), slot_status: dict = None,
                    target_region: str = None, graphs_dir: str = None, slots_dir: str = None,
                    video_name=None) -> dict:
    if graphs_dir is None:
        base = os.path.join(os.path.dirname(__file__), "..", "config")
        graphs_dir = os.path.join(base, "graphs")
    if slots_dir is None:
        base = os.path.join(os.path.dirname(__file__), "..", "config")
        slots_dir = os.path.join(base, "slots")
    if slot_status is None:
        slot_status = {}

    nodes_file = get_latest_for_video(graphs_dir, video_name) or get_latest_json(graphs_dir)
    slots_file = get_latest_for_video(slots_dir, video_name) or get_latest_json(slots_dir)
    nodes = load_json(nodes_file)
    slots = load_json(slots_file).get("slots", [])
    graph = build_graph(nodes)
    entry = find_entry_node(nodes)
    if not entry: return {"recommended_slots": {}}
    dist_map = dijkstra(graph, entry["id"])

    recs_by_zone = defaultdict(list)
    for slot in slots:
        slot_id = slot.get("slot_id")
        if not slot_id: continue
        if slot_status.get(slot_id, 0): continue
        region = extract_region(slot_id)
        if target_region and region != target_region: continue
        polygon = slot.get("polygon", [])
        if not polygon: continue
        cx = sum(p[0] for p in polygon) / len(polygon)
        cy = sum(p[1] for p in polygon) / len(polygon)
        nearest = find_nearest_node(nodes, cx, cy)
        if nearest is None:
            continue
        distance = dist_map.get(nearest["id"], float("inf"))
        recs_by_zone[region].append({"slot_id": slot_id, "distance": distance})

    result = {}
    for region, slot_list in recs_by_zone.items():
        slot_list.sort(key=lambda x: x["distance"])
        result[region] = [s["slot_id"] for s in slot_list[:TOP_N]]
    return {"recommended_slots": result}
