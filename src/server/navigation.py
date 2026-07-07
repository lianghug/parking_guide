import os
from common.file_utils import get_latest_json, load_json, get_latest_for_video
from common.graph import build_graph, dijkstra_path, astar, find_entry_node, find_nearest_node


def plan_path(slot_id: str, mode: str = "astar", graphs_dir: str = None, slots_dir: str = None,
              video_name=None):
    if graphs_dir is None:
        base = os.path.join(os.path.dirname(__file__), "..", "config")
        graphs_dir = os.path.join(base, "graphs")
    if slots_dir is None:
        base = os.path.join(os.path.dirname(__file__), "..", "config")
        slots_dir = os.path.join(base, "slots")

    nodes_file = get_latest_for_video(graphs_dir, video_name) or get_latest_json(graphs_dir)
    slots_file = get_latest_for_video(slots_dir, video_name) or get_latest_json(slots_dir)
    nodes = load_json(nodes_file)
    slot_data = load_json(slots_file)
    slots = slot_data.get("slots", [])

    entry = find_entry_node(nodes)
    if not entry: return None, "entry not found"

    center = None
    for s in slots:
        if s.get("slot_id") == slot_id:
            poly = s.get("polygon", [])
            if poly:
                cx = sum(p[0] for p in poly) / len(poly)
                cy = sum(p[1] for p in poly) / len(poly)
                center = (cx, cy)
            break
    if not center: return None, "slot not found"

    end_node = find_nearest_node(nodes, center[0], center[1])
    if not end_node:
        return None, "no nearest node found"
    start = entry["id"]
    end = end_node["id"]

    graph = build_graph(nodes)
    if mode == "dijkstra":
        path, dist = dijkstra_path(graph, start, end)
    else:
        path, dist = astar(nodes, start, end)

    node_map = {n["id"]: n for n in nodes}
    path_xy = [{"id": nid, "x": node_map[nid]["x"], "y": node_map[nid]["y"]} for nid in path if nid in node_map]

    return {
        "slotId": slot_id, "start": start, "end": end,
        "start_point": {"x": entry["x"], "y": entry["y"]},
        "end_point": {"x": center[0], "y": center[1]},
        "distance": round(dist, 2), "path": path_xy,
        "instructions": ["从入口出发", f"途经 {len(path)} 个节点", f"总行驶约 {int(dist)} 米", "到达车位"],
    }, None
