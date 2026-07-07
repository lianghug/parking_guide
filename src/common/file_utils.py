import os, json, glob


def get_latest_json(dir_path: str) -> str:
    files = glob.glob(os.path.join(dir_path, "*.json"))
    if not files:
        raise FileNotFoundError(f"目录中无 JSON 文件: {dir_path}")
    return max(files, key=os.path.getmtime)


def load_json(file_path: str) -> dict:
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_latest_for_video(dir_path: str, video_name: str):
    """匹配 {video_name}_*.json 中最新文件，没匹配到返回 None。"""
    if not video_name:
        return None
    pattern = os.path.join(dir_path, f"{video_name}_*.json")
    files = glob.glob(pattern)
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def list_configs_for_video(dir_path: str, video_name: str):
    """列出 {video_name}_*.json 所有文件，按时间倒序。"""
    pattern = os.path.join(dir_path, f"{video_name}_*.json")
    return sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)


def scan_all_videos(slots_dir: str, graphs_dir: str):
    """扫描所有已配置的视频。

    返回: {video_name: {"slots_file": path, "slots_count": int, "graphs_file": path, "graph_nodes": int}}
    """
    import json as _json
    result = {}
    # 扫描 slots 目录
    for f in glob.glob(os.path.join(slots_dir, "*_slots_*.json")):
        name = os.path.basename(f)
        video_name = name.split("_slots_")[0]
        if video_name not in result:
            result[video_name] = {}
        try:
            with open(f, "r", encoding="utf-8") as fh:
                data = _json.load(fh)
            count = len(data.get("slots", []))
        except Exception:
            count = 0
        cur_best = result[video_name].get("slots_file", "")
        if not cur_best or os.path.getmtime(f) > os.path.getmtime(cur_best):
            result[video_name]["slots_file"] = f
            result[video_name]["slots_count"] = count

    # 扫描 graphs 目录
    for f in glob.glob(os.path.join(graphs_dir, "*_graph_*.json")):
        name = os.path.basename(f)
        video_name = name.split("_graph_")[0]
        if video_name not in result:
            result[video_name] = {}
        try:
            with open(f, "r", encoding="utf-8") as fh:
                data = _json.load(fh)
            count = len(data)
        except Exception:
            count = 0
        cur_best = result[video_name].get("graphs_file", "")
        if not cur_best or os.path.getmtime(f) > os.path.getmtime(cur_best):
            result[video_name]["graphs_file"] = f
            result[video_name]["graph_nodes"] = count

    return result
