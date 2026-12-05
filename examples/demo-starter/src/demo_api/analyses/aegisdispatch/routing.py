from collections import defaultdict
from heapq import heappop, heappush
from math import asin, cos, floor, radians, sin, sqrt

from .models import DispatchMap, DispatchRoad, DispatchRoute


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    a = (
        sin(radians(lat2 - lat1) / 2) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1) / 2) ** 2
    )
    return 12_742_000 * asin(sqrt(min(1, a)))


def find_route(graph: DispatchMap, blocked: set[int]) -> DispatchRoute | None:
    nodes = {node.id: node for node in graph.nodes}
    goal = nodes[graph.hospital]
    neighbors: dict[str, list[tuple[str, DispatchRoad]]] = defaultdict(list)
    for road in graph.roads:
        if road.id not in blocked:
            neighbors[road.start].append((road.end, road))
            if road.two_way:
                neighbors[road.end].append((road.start, road))

    def estimate(node_id: str) -> int:
        node = nodes[node_id]
        # Straight-line time at the fastest edge speed is a lower bound.
        return floor(distance_m(node.lat, node.lon, goal.lat, goal.lon) / graph.max_speed_mps)

    queue = [(estimate(graph.origin), 0, graph.origin)]
    best = {graph.origin: 0}
    previous: dict[str, tuple[str, int]] = {}
    while queue:
        _, seconds, current = heappop(queue)
        if seconds != best[current]:
            continue
        if current == graph.hospital:
            path, roads = [current], []
            while current in previous:
                current, road_id = previous[current]
                path.append(current)
                roads.append(road_id)
            return DispatchRoute(nodes=path[::-1], road_ids=roads[::-1], seconds=seconds)
        for target, road in neighbors[current]:
            arrival = seconds + road.seconds
            if target not in best or arrival < best[target]:
                best[target] = arrival
                previous[target] = current, road.id
                heappush(queue, (arrival + estimate(target), arrival, target))
    return None
