"""Layer 4: 3-zone, time-aware A* with vehicle profiles (reference for `web/src/sdk/router.ts`).

Each edge (u, v) is judged at the arrival time at u (decision horizon + travel so far):

- BLOCKED (zone 3): requires a positive P50 river rise (stage_cm is not None and w50_m > 0) and
  either depth_p50 >= d_crit, or p_flood >= p_block while terrain lets water reach the edge at P90
  (depth_p90 > 0). A static prior alone (ISOK) or missing/below-reference gauge can never block.
- CAUTION (zone 2): depth_p90 >= d_crit, or p_flood >= p_warn; travel time x `penalty`.
- CLEAR (zone 1): plain travel time. CLEAR means "no signal in our data", never "safe".

- Bridges ignore the cells under the deck until the P50 water height above the river exceeds
  `bridge_reserve_m` (BLOCKED), and enter CAUTION when `w90_m > bridge_reserve_m` or stage status
  is UNCERTAIN.
- Heuristic: haversine / v_max (admissible when edge lengths use haversine and `penalty >= 1.0`).
  On time-varying flood waves, single-label A* with permanent node closure (`closed.add(n)`) acts
  as a fast greedy time-dependent heuristic rather than an exact multi-label shortest-path solver.
  Ties break on node index, so Python and TypeScript return identical paths.
"""

from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass, field
from typing import Literal

from engine.flood import UNCERTAIN, FloodInput, Model, Stage, Terrain, cell_state, stage_at
from engine.pack import Pack

CLEAR, CAUTION, BLOCKED = 0, 1, 2
ZONE_NAMES = ("CLEAR", "CAUTION", "BLOCKED")
EARTH_R = 6_371_008.8
PROFILES = {"car": 0.15, "van": 0.30, "truck": 0.45}

type Status = Literal["OK", "NO_SAFE_ROUTE"]


@dataclass(frozen=True)
class RouteRequest:
    start: tuple[float, float]  # lon, lat
    goal: tuple[float, float]
    d_crit_m: float = 0.15
    penalty: float = 4.0
    bridge_reserve_m: float = 5.0
    flood_aware: bool = True


@dataclass
class RouteResult:
    status: Status
    flood_status: str
    start_node: int
    goal_node: int
    nodes: list[int] = field(default_factory=list)
    edges: list[int] = field(default_factory=list)
    zones: list[int] = field(default_factory=list)  # zone of each edge at its arrival time
    distance_m: float = 0.0
    time_s: float = 0.0
    cost: float = 0.0
    caution_m: float = 0.0
    blocked_m: float = 0.0  # metres on edges the flood-aware router would block (naive only)
    expanded: int = 0
    compute_ms: float = 0.0


def haversine(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * EARTH_R * math.asin(math.sqrt(min(1.0, a)))


def snap(pack: Pack, lon: float, lat: float) -> int:
    """Nearest graph node with at least one edge (equirectangular metres, ties → lowest index)."""
    g = pack.graph
    kx, ky = pack.kx, pack.ky
    best, best_d = -1, math.inf
    for i in range(g.n_nodes):
        if g.adj_off[i + 1] == g.adj_off[i]:
            continue
        dx = (float(g.lon[i]) - lon) * kx
        dy = (float(g.lat[i]) - lat) * ky
        d = dx * dx + dy * dy
        if d < best_d:
            best, best_d = i, d
    return best


class EdgeJudge:
    """Evaluates edge zones at a given time; caches the stage per quarter-hour bucket."""

    def __init__(self, pack: Pack, terrain: Terrain, model: Model, inp: FloodInput) -> None:
        self.pack = pack
        self.terrain = terrain
        self.model = model
        self.inp = inp
        self._stages: dict[int, Stage] = {}

    def stage(self, t_h: float) -> Stage:
        # Quarter-hour buckets relative to `inp.horizon_h` keep departure aligned with
        # `predict_field` for any horizon while remaining piecewise constant and port-identical.
        bucket = math.floor(max(0.0, t_h - self.inp.horizon_h) * 4.0)
        st = self._stages.get(bucket)
        if st is None:
            st = stage_at(
                self.inp, self.model, self.terrain.gauge, self.inp.horizon_h + bucket / 4.0
            )
            self._stages[bucket] = st
        return st

    def edge(self, e: int, t_h: float, req: RouteRequest) -> tuple[int, float, float, float]:
        """Return (zone, depth50, depth90, p) for edge e at time t_h."""
        g = self.pack.graph
        st = self.stage(t_h)
        # Without a gauge reading or at/below reference river level (w50_m <= 0), never hard-block;
        # plausible exposure stays CAUTION / CLEAR (with UNCERTAIN status when applicable).
        can_block = self.inp.stage_cm is not None and st.w50_m > 0.0
        if g.bridge[e]:
            if can_block and st.w50_m > req.bridge_reserve_m:
                return BLOCKED, 0.0, 0.0, 1.0
            if st.w90_m > req.bridge_reserve_m or st.status == UNCERTAIN:
                return CAUTION, 0.0, 0.0, 0.0
            return CLEAR, 0.0, 0.0, 0.0
        start_k, end_k = int(g.sample_off[e]), int(g.sample_off[e + 1])
        if start_k == end_k:
            # Edge without grid samples has unknown terrain exposure: flag CAUTION, never CLEAR.
            return CAUTION, 0.0, 0.0, 0.0
        d50 = d90 = p = 0.0
        for k in range(start_k, end_k):
            _, c50, c90, cp = cell_state(self.terrain, self.model, self.inp, st, int(g.samples[k]))
            d50 = max(d50, c50)
            d90 = max(d90, c90)
            p = max(p, cp)
        if can_block and (d50 >= req.d_crit_m or (p >= self.model.p_block and d90 > 0.0)):
            return BLOCKED, d50, d90, p
        if d90 >= req.d_crit_m or p >= self.model.p_warn:
            return CAUTION, d50, d90, p
        return CLEAR, d50, d90, p


def route(
    pack: Pack, terrain: Terrain, model: Model, inp: FloodInput, req: RouteRequest
) -> RouteResult:
    if not math.isfinite(req.penalty) or req.penalty < 1.0:
        raise ValueError(f"penalty must be >= 1.0, got {req.penalty!r}")
    if not math.isfinite(req.d_crit_m) or req.d_crit_m <= 0.0:
        raise ValueError(f"d_crit_m must be > 0, got {req.d_crit_m!r}")
    t0 = time.perf_counter()
    g = pack.graph
    judge = EdgeJudge(pack, terrain, model, inp)
    start = snap(pack, *req.start)
    goal = snap(pack, *req.goal)
    flood_status = judge.stage(inp.horizon_h).status
    res = RouteResult("NO_SAFE_ROUTE", flood_status, start, goal)
    if start < 0 or goal < 0:
        res.compute_ms = (time.perf_counter() - t0) * 1000.0
        return res
    v_max = max(float(s) for s in g.speed_kmh) / 3.6
    glon, glat = float(g.lon[goal]), float(g.lat[goal])

    def h(n: int) -> float:
        return haversine(float(g.lon[n]), float(g.lat[n]), glon, glat) / v_max

    best = {start: 0.0}
    arrival = {start: 0.0}
    prev: dict[int, tuple[int, int, int]] = {}  # node -> (prev node, edge, zone)
    closed: set[int] = set()
    heap: list[tuple[float, int]] = [(h(start), start)]
    while heap:
        _, n = heapq.heappop(heap)
        if n in closed:
            continue
        closed.add(n)
        res.expanded += 1
        if n == goal:
            break
        t_h = inp.horizon_h + arrival[n] / 3600.0
        if req.flood_aware and judge.stage(t_h).status == UNCERTAIN:
            res.flood_status = UNCERTAIN
        for k in range(int(g.adj_off[n]), int(g.adj_off[n + 1])):
            e = int(g.adj[k])
            m = int(g.v[e]) if int(g.u[e]) == n else int(g.u[e])
            if m in closed:
                continue
            travel = float(g.length_m[e]) / (float(g.speed_kmh[e]) / 3.6)
            zone = CLEAR
            if req.flood_aware:
                zone = judge.edge(e, t_h, req)[0]
                if zone == BLOCKED:
                    continue
            cost = best[n] + (travel * req.penalty if zone == CAUTION else travel)
            if cost < best.get(m, math.inf):
                best[m] = cost
                arrival[m] = arrival[n] + travel
                prev[m] = (n, e, zone)
                heapq.heappush(heap, (cost + h(m), m))
    if goal in closed:
        nodes, edges = [goal], []
        cur = goal
        while cur != start:
            p, e, _ = prev[cur]
            nodes.append(p)
            edges.append(e)
            cur = p
        nodes.reverse()
        edges.reverse()
        res.status = "OK"
        res.nodes, res.edges = nodes, edges
        res.cost = best[goal]
        # Annotate every edge with its zone at the actual arrival time (also for the naive route),
        # and propagate worst flood_status across departure, every traversed edge, and goal arrival.
        res.flood_status = judge.stage(inp.horizon_h).status
        t_s = 0.0
        for e in edges:
            travel = float(g.length_m[e]) / (float(g.speed_kmh[e]) / 3.6)
            t_edge = inp.horizon_h + t_s / 3600.0
            if judge.stage(t_edge).status == UNCERTAIN:
                res.flood_status = UNCERTAIN
            zone = judge.edge(e, t_edge, req)[0]
            res.zones.append(zone)
            res.distance_m += float(g.length_m[e])
            if zone == CAUTION:
                res.caution_m += float(g.length_m[e])
            elif zone == BLOCKED:
                res.blocked_m += float(g.length_m[e])
            t_s += travel
        if judge.stage(inp.horizon_h + t_s / 3600.0).status == UNCERTAIN:
            res.flood_status = UNCERTAIN
        res.time_s = t_s
    res.compute_ms = (time.perf_counter() - t0) * 1000.0
    return res


@dataclass
class Comparison:
    naive: RouteResult
    aware: RouteResult
    extra_distance_m: float
    extra_time_s: float
    avoided_wet_m: float  # naive metres in CAUTION/BLOCKED minus flood-aware metres in CAUTION


def compare_with_naive(
    pack: Pack, terrain: Terrain, model: Model, inp: FloodInput, req: RouteRequest
) -> Comparison:
    naive = route(pack, terrain, model, inp, _replace(req, flood_aware=False))
    aware = route(pack, terrain, model, inp, _replace(req, flood_aware=True))
    ok = naive.status == "OK" and aware.status == "OK"
    return Comparison(
        naive=naive,
        aware=aware,
        extra_distance_m=aware.distance_m - naive.distance_m if ok else 0.0,
        extra_time_s=aware.time_s - naive.time_s if ok else 0.0,
        avoided_wet_m=(naive.caution_m + naive.blocked_m) - (aware.caution_m + aware.blocked_m),
    )


def _replace(req: RouteRequest, **changes: object) -> RouteRequest:
    from dataclasses import replace

    return replace(req, **changes)
