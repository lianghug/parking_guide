from __future__ import annotations
import heapq, math


def build_graph(nodes: list[dict]) -> dict:
    graph = {}
    for node in nodes:
        graph[node["id"]] = []
        for edge in node.get("edges", []):
            graph[node["id"]].append((edge["to"], float(edge.get("weight", 1))))
    return graph


def dijkstra(graph: dict, start: str) -> dict:
    dist = {node: float("inf") for node in graph}
    dist[start] = 0
    pq = [(0, start)]
    while pq:
        cur_dist, u = heapq.heappop(pq)
        if cur_dist > dist[u]: continue
        for v, w in graph[u]:
            new_dist = cur_dist + w
            if new_dist < dist[v]:
                dist[v] = new_dist
                heapq.heappush(pq, (new_dist, v))
    return dist


def dijkstra_path(graph: dict, start: str, end: str) -> tuple[list, float]:
    dist = {node: float("inf") for node in graph}
    prev = {}
    dist[start] = 0
    pq = [(0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == end: break
        if d > dist[u]: continue
        for v, w in graph[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    if dist.get(end, float("inf")) == float("inf"):
        return [start], 0
    path = []
    cur = end
    while cur in prev:
        path.append(cur)
        cur = prev[cur]
    path.append(start)
    path.reverse()
    return path, dist[end]


def astar(nodes: list[dict], start: str, end: str) -> tuple[list, float]:
    graph = {n["id"]: n.get("edges", []) for n in nodes}
    pos = {n["id"]: (n["x"], n["y"]) for n in nodes}

    def h(a: str, b: str) -> float:
        ax, ay = pos[a]
        bx, by = pos[b]
        return math.hypot(ax - bx, ay - by)

    g = {start: 0.0}
    prev = {}
    pq = [(0.0, start)]
    while pq:
        _, u = heapq.heappop(pq)
        if u == end: break
        for edge in graph.get(u, []):
            v = edge["to"]
            w = float(edge.get("weight", 1))
            ng = g[u] + w
            if v not in g or ng < g[v]:
                g[v] = ng
                prev[v] = u
                heapq.heappush(pq, (ng + h(v, end), v))
    if end not in g:
        return [start], 0.0
    path = []
    cur = end
    while cur in prev:
        path.append(cur)
        cur = prev[cur]
    path.append(start)
    path.reverse()
    return path, g[end]


def find_nearest_node(nodes: list[dict], x: float, y: float) -> dict | None:
    if not nodes: return None
    return min(nodes, key=lambda n: (n["x"] - x) ** 2 + (n["y"] - y) ** 2)


def find_entry_node(nodes: list[dict]) -> dict | None:
    for n in nodes:
        if n.get("type") == "entry":
            return n
    return None
