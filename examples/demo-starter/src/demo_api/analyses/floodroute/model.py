"""Segment labels for four methods, routing around closed segments, and backtest metrics.

Each edge carries flag bits from preparation: observed flood (truth) and the ISOK hazard zones it
touches. A method closes edges; "risky" and "flooded" both close (asymmetric cost: a needless
detour is cheaper than a car in the water). Nothing here ever says "safe": open means "no
signal in our data".
"""

import heapq
from collections.abc import Callable, Sequence
from dataclasses import dataclass

TRUTH = 1  # observed flood extent (EMS) at image time
Q10 = 2  # ISOK hazard zone p = 10 %
Q1 = 4  # ISOK p = 1 %
Q02 = 8  # ISOK p = 0.2 %
BREACH = 16  # ISOK: total embankment failure at Q1 % (zone behind the levees)
DAM = 32  # ISOK: dam failure (extreme scenario, no probability); never used to close
BRIDGE = 64  # OSM bridge=*: carries the road over the zone, so zone rules leave it open
ISOK_ANY = Q10 | Q1 | Q02


@dataclass(frozen=True)
class Gauge:
    name: str
    warning_cm: int
    alarm_cm: int


@dataclass(frozen=True)
class PreparedEdge:
    u: int
    v: int
    length_m: float
    segment: int
    flags: int


def gauge_zones(level_cm: int | None, gauge: Gauge, high_margin_cm: int = 100) -> int:
    """Pre-registered rule: which ISOK zones a gauge reading activates.

    < warning: none; warning..alarm: Q10 %; alarm..alarm+margin: Q10 % + Q1 %; above: + Q0.2 %.
    A missing reading activates everything (no reading is not a low reading).
    """
    if level_cm is None:
        return ISOK_ANY
    if level_cm < gauge.warning_cm:
        return 0
    if level_cm < gauge.alarm_cm:
        return Q10
    if level_cm < gauge.alarm_cm + high_margin_cm:
        return Q10 | Q1
    return ISOK_ANY


type Closer = Callable[[int], bool]


def naive() -> Closer:
    return lambda flags: False


def static_isok() -> Closer:
    """Baseline: any edge in the Q1 % or Q0.2 % zone is risky, whatever the river does."""
    return lambda flags: bool(flags & (Q1 | Q02))


def gauge_candidate(level_cm: int | None, gauge: Gauge) -> Closer:
    zones = gauge_zones(level_cm, gauge)
    return lambda flags: bool(flags & zones)


def static_isok_breach() -> Closer:
    """Wider static variant: also close the embankment-failure zones."""
    return lambda flags: bool(flags & (Q1 | Q02 | BREACH))


def bridges_open(close: Closer) -> Closer:
    """Same rule, but bridges stay open (a hazard zone always covers the channel they span)."""
    return lambda flags: not flags & BRIDGE and close(flags)


def observed_extent() -> Closer:
    """Upper bound: close exactly what the satellite saw (an observed extent map, if it arrived in time)."""
    return lambda flags: bool(flags & TRUTH)


@dataclass(frozen=True)
class SegmentScore:
    segments: int
    flooded: int
    closed: int
    false_passable: int
    true_closed: int
    over_closed: int
    network_km: float
    over_closed_km: float

    @property
    def recall(self) -> float:
        return self.true_closed / self.flooded if self.flooded else 0.0

    @property
    def precision(self) -> float:
        return self.true_closed / self.closed if self.closed else 0.0

    @property
    def false_passable_rate(self) -> float:
        return self.false_passable / self.flooded if self.flooded else 0.0

    @property
    def over_closure(self) -> float:
        """Share of network length closed although the satellite saw it dry."""
        return self.over_closed_km / self.network_km if self.network_km else 0.0


def score_segments(edges: Sequence[PreparedEdge], close: Closer) -> SegmentScore:
    truth: dict[int, bool] = {}
    closed: dict[int, bool] = {}
    length: dict[int, float] = {}
    for e in edges:
        truth[e.segment] = truth.get(e.segment, False) or bool(e.flags & TRUTH)
        closed[e.segment] = closed.get(e.segment, False) or close(e.flags)
        length[e.segment] = length.get(e.segment, 0.0) + e.length_m
    fp = sum(1 for s in truth if truth[s] and not closed[s])
    tc = sum(1 for s in truth if truth[s] and closed[s])
    oc = [s for s in truth if closed[s] and not truth[s]]
    return SegmentScore(
        segments=len(truth),
        flooded=sum(truth.values()),
        closed=sum(closed.values()),
        false_passable=fp,
        true_closed=tc,
        over_closed=len(oc),
        network_km=sum(length.values()) / 1000,
        over_closed_km=sum(length[s] for s in oc) / 1000,
    )


type Graph = dict[int, list[tuple[int, float, int]]]


def build_graph(edges: Sequence[PreparedEdge], close: Closer) -> Graph:
    """Undirected graph over open edges; values are (neighbour, metres, edge flags)."""
    graph: Graph = {}
    for e in edges:
        if close(e.flags):
            continue
        graph.setdefault(e.u, []).append((e.v, e.length_m, e.flags))
        graph.setdefault(e.v, []).append((e.u, e.length_m, e.flags))
    return graph


@dataclass(frozen=True)
class Route:
    length_m: float
    flooded_m: float  # metres of the route on truth-flooded edges


def shortest(graph: Graph, source: int, target: int) -> Route | None:
    """Dijkstra; ties broken by node id so runs are deterministic."""
    best: dict[int, float] = {source: 0.0}
    wet: dict[int, float] = {source: 0.0}
    heap: list[tuple[float, int]] = [(0.0, source)]
    done: set[int] = set()
    while heap:
        d, n = heapq.heappop(heap)
        if n in done:
            continue
        if n == target:
            return Route(d, wet[n])
        done.add(n)
        for m, w, flags in graph.get(n, ()):
            nd = d + w
            if nd < best.get(m, float("inf")):
                best[m] = nd
                wet[m] = wet[n] + (w if flags & TRUTH else 0.0)
                heapq.heappush(heap, (nd, m))
    return None
