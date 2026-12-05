"""Deterministic PulseGrid domain engine (stdlib only).

1. Survival: affine Willans-line diesel model -> Time-to-Zero; greedy load shedding that never
   touches PN-HD 60364-7-710 group 2 loads, followed by a restore pass to keep shedding minimal.
2. Trust: spatio-temporal clustering of field reports, role-weighted distinct-device score,
   bot-burst cap; verified clusters block the nearest road edge.
3. Routing: A* over the bounded Powiśle graph with an admissible straight-line heuristic.
4. Sync: op-based CRDT (LWW registers, PN-counter, priority-aware fuel allocator) carried in
   bit-packed binary packets with CRC-16 and Base45 (QR alphanumeric) text encoding.
"""

from __future__ import annotations

import hashlib
import heapq
import itertools
import json
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from demo_api.analyses.pulsegrid.models import (
    ConflictKind,
    FieldReport,
    Load,
    Replica,
    ReporterRole,
    ReportKind,
)
from demo_api.analyses.pulsegrid.scenarios import EDGES, NODES

# --- Survival ---------------------------------------------------------------------------------

IDLE_L_PER_KWH_RATED = 0.07
LOAD_L_PER_KWH = 0.20


def fuel_rate_lph(load_kw: float, rated_kw: float) -> float:
    """Willans line: idle burn scales with rated size, the rest with delivered load."""
    return IDLE_L_PER_KWH_RATED * rated_kw + LOAD_L_PER_KWH * load_kw


def time_to_zero_min(fuel_l: float, load_kw: float, rated_kw: float) -> float:
    return fuel_l / fuel_rate_lph(load_kw, rated_kw) * 60 if fuel_l > 0 else 0.0


def load_kw(loads: Sequence[Load], on: set[str]) -> float:
    return sum(ld.kw for ld in loads if ld.name in on)


def plan_shedding(
    loads: Sequence[Load],
    on: set[str],
    fuel_l: float,
    rated_kw: float,
    target_min: float | None,
    locked: frozenset[str] = frozenset(),
) -> set[str]:
    """Return the loads left ON. Sheds group 0 before group 1 (largest first), never group 2 or
    `locked` loads, stops once TTZ >= target, then restores loads that are no longer needed.
    `target_min=None` (no convoy route) sheds everything sheddable."""
    goal = math.inf if target_min is None else target_min
    keep = set(on)

    def ttz() -> float:
        return time_to_zero_min(fuel_l, load_kw(loads, keep), rated_kw)

    candidates = sorted(
        (ld for ld in loads if ld.name in keep and ld.group < 2 and ld.name not in locked),
        key=lambda ld: (ld.group, -ld.kw, ld.name),
    )
    shed: list[Load] = []
    for ld in candidates:
        if ttz() >= goal:
            break
        keep.discard(ld.name)
        shed.append(ld)
    if math.isfinite(goal):
        for ld in sorted(shed, key=lambda x: (-x.group, x.kw, x.name)):
            keep.add(ld.name)
            if ttz() < goal:
                keep.discard(ld.name)
    return keep


# --- Geometry ---------------------------------------------------------------------------------

EARTH_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_M * math.asin(math.sqrt(a))


def point_segment_m(lat: float, lon: float, edge_id: int) -> float:
    a, b, _ = EDGES[edge_id]
    k = math.cos(math.radians(lat)) * EARTH_M * math.pi / 180
    m = EARTH_M * math.pi / 180

    def xy(la: float, lo: float) -> tuple[float, float]:
        return (lo - lon) * k, (la - lat) * m

    ax, ay = xy(NODES[a][1], NODES[a][2])
    bx, by = xy(NODES[b][1], NODES[b][2])
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
    return math.hypot(ax + t * dx, ay + t * dy)


ROAD_FACTOR = 1.25
"""Road length / straight-line length for the bounded extract (keeps A* heuristic admissible)."""


def edge_km(edge_id: int) -> float:
    a, b, _ = EDGES[edge_id]
    return haversine_m(*NODES[a][1:], *NODES[b][1:]) * ROAD_FACTOR / 1000


# --- Trust engine -----------------------------------------------------------------------------

ROLE_WEIGHT: dict[str, float] = {
    "sensor": 1.0,
    "fire_brigade": 1.0,
    "police": 0.9,
    "utility": 0.8,
    "citizen": 0.25,
}
CLUSTER_RADIUS_M = 250.0
CLUSTER_GAP_S = 1800
BURST_MIN_REPORTS = 5
BURST_WINDOW_S = 120
BURST_CITIZEN_CAP = 0.5
EDGE_MATCH_M = 120.0
NAIVE_MIN_REPORTS = 3


@dataclass
class Cluster:
    id: str
    reports: list[FieldReport] = field(default_factory=list)

    @property
    def lat(self) -> float:
        return sum(r.lat for r in self.reports) / len(self.reports)

    @property
    def lon(self) -> float:
        return sum(r.lon for r in self.reports) / len(self.reports)

    @property
    def kind(self) -> ReportKind:
        kinds = [r.kind for r in self.reports]
        return max(sorted(set(kinds)), key=kinds.count)

    @property
    def roles(self) -> list[ReporterRole]:
        return sorted({r.role for r in self.reports})

    @property
    def distinct_devices(self) -> int:
        return len({r.device for r in self.reports})

    @property
    def burst(self) -> bool:
        times = sorted(r.t_s for r in self.reports)
        dense = any(
            times[i + BURST_MIN_REPORTS - 1] - times[i] <= BURST_WINDOW_S
            for i in range(len(times) - BURST_MIN_REPORTS + 1)
        )
        return dense and all(r.role == "citizen" for r in self.reports)

    @property
    def score(self) -> float:
        per_device: dict[str, float] = {}
        for r in self.reports:
            per_device[r.device] = max(per_device.get(r.device, 0.0), ROLE_WEIGHT[r.role])
        official = sum(w for w in per_device.values() if w > ROLE_WEIGHT["citizen"])
        citizen = sum(w for w in per_device.values() if w <= ROLE_WEIGHT["citizen"])
        if self.burst:
            citizen = min(citizen, BURST_CITIZEN_CAP)
        return round(official + citizen, 3)

    @property
    def edge(self) -> int | None:
        dists = [(point_segment_m(self.lat, self.lon, e), e) for e in range(len(EDGES))]
        d, e = min(dists)
        return e if d <= EDGE_MATCH_M else None


def cluster_reports(reports: Iterable[FieldReport]) -> list[Cluster]:
    clusters: list[Cluster] = []
    for r in sorted(reports, key=lambda x: (x.t_s, x.id)):
        for c in clusters:
            last = max(x.t_s for x in c.reports)
            near = haversine_m(r.lat, r.lon, c.lat, c.lon) <= CLUSTER_RADIUS_M
            if near and r.t_s - last <= CLUSTER_GAP_S:
                c.reports.append(r)
                break
        else:
            clusters.append(Cluster(id=f"A{len(clusters) + 1}", reports=[r]))
    return clusters


def trusted_blocks(clusters: Iterable[Cluster], threshold: float) -> set[int]:
    return {c.edge for c in clusters if c.edge is not None and c.score >= threshold}


def naive_blocks(clusters: Iterable[Cluster]) -> set[int]:
    return {c.edge for c in clusters if c.edge is not None and len(c.reports) >= NAIVE_MIN_REPORTS}


# --- Routing ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Route:
    nodes: list[int]
    edges: list[int]
    km: float
    expanded: int

    @property
    def found(self) -> bool:
        return bool(self.nodes)


def astar(start: int, goal: int, blocked: set[int]) -> Route:
    adj: dict[int, list[tuple[int, int]]] = {}
    for eid, (a, b, _) in enumerate(EDGES):
        if eid in blocked:
            continue
        adj.setdefault(a, []).append((b, eid))
        adj.setdefault(b, []).append((a, eid))

    def h(n: int) -> float:
        return haversine_m(*NODES[n][1:], *NODES[goal][1:]) / 1000

    best: dict[int, float] = {start: 0.0}
    prev: dict[int, tuple[int, int]] = {}
    heap: list[tuple[float, int, float]] = [(h(start), start, 0.0)]
    closed: set[int] = set()
    while heap:
        _, node, g = heapq.heappop(heap)
        if node in closed:
            continue
        closed.add(node)
        if node == goal:
            nodes, edges = [goal], []
            while nodes[-1] != start:
                p, e = prev[nodes[-1]]
                nodes.append(p)
                edges.append(e)
            return Route(nodes[::-1], edges[::-1], round(g, 3), len(closed))
        for nxt, eid in sorted(adj.get(node, [])):
            ng = g + edge_km(eid)
            if ng < best.get(nxt, math.inf) - 1e-12:
                best[nxt] = ng
                prev[nxt] = (node, eid)
                heapq.heappush(heap, (ng + h(nxt), nxt, ng))
    return Route([], [], 0.0, len(closed))


def drive_minutes(km: float, speed_kmh: float) -> float:
    return km / speed_kmh * 60


# --- Compact binary sync packets -------------------------------------------------------------

MAGIC = 0xA1
REPLICAS: list[Replica] = ["hq", "maszynownia", "oiom"]
OP_KINDS = ["load_off", "load_on", "edge_block", "edge_open", "reserve", "stock", "eta", "route"]


@dataclass(frozen=True, order=True)
class Op:
    t_s: int
    replica: int
    seq: int
    kind: str
    target: int = 0
    value: int = 0
    path: tuple[int, ...] = ()


def _varint(n: int) -> bytes:
    if n < 0:
        raise ValueError("varint must be non-negative")
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _read_varint(data: bytes, i: int) -> tuple[int, int]:
    n = shift = 0
    while True:
        if i >= len(data):
            raise ValueError("truncated packet")
        b = data[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n, i


def _zigzag(n: int) -> int:
    return (n << 1) ^ (n >> 63)


def _unzigzag(n: int) -> int:
    return (n >> 1) ^ -(n & 1)


def crc16(data: bytes) -> int:
    """CRC-16/CCITT-FALSE."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return crc


def encode_packet(replica: int, ops: Sequence[Op]) -> bytes:
    """Header: magic, replica, first seq, base time, op count. Each op: 1 byte kind(3b)|target(5b),
    varint time delta, then a kind-specific value. Trailer: CRC-16."""
    if not ops:
        raise ValueError("empty packet")
    ops = sorted(ops, key=lambda o: o.seq)
    seqs = [o.seq for o in ops]
    if seqs != list(range(seqs[0], seqs[0] + len(ops))):
        raise ValueError("packet ops must have consecutive seq numbers")
    out = bytearray([MAGIC, replica])
    out += _varint(ops[0].seq) + _varint(ops[0].t_s) + _varint(len(ops))
    prev_t = ops[0].t_s
    for op in ops:
        if op.replica != replica or not 0 <= op.target < 32 or op.t_s < prev_t:
            raise ValueError("op does not fit packet")
        k = OP_KINDS.index(op.kind)
        out.append(k << 5 | op.target)
        out += _varint(op.t_s - prev_t)
        prev_t = op.t_s
        if op.kind in ("reserve", "eta"):
            out += _varint(op.value)
        elif op.kind == "stock":
            out += _varint(_zigzag(op.value))
        elif op.kind == "route":
            out += _varint(len(op.path)) + bytes(op.path)
    c = crc16(bytes(out))
    return bytes(out) + bytes([c >> 8, c & 0xFF])


def decode_packet(data: bytes) -> list[Op]:
    if len(data) < 7 or data[0] != MAGIC:
        raise ValueError("not a PulseGrid packet")
    body, crc = data[:-2], data[-2] << 8 | data[-1]
    if crc16(body) != crc:
        raise ValueError("CRC mismatch")
    replica = body[1]
    seq, i = _read_varint(body, 2)
    t, i = _read_varint(body, i)
    count, i = _read_varint(body, i)
    ops = []
    for n in range(count):
        head = body[i]
        i += 1
        kind, target = OP_KINDS[head >> 5], head & 0x1F
        dt, i = _read_varint(body, i)
        t += dt
        value, path = 0, ()
        if kind in ("reserve", "eta"):
            value, i = _read_varint(body, i)
        elif kind == "stock":
            raw, i = _read_varint(body, i)
            value = _unzigzag(raw)
        elif kind == "route":
            length, i = _read_varint(body, i)
            path = tuple(body[i : i + length])
            i += length
        ops.append(Op(t, replica, seq + n, kind, target, value, path))
    if i != len(body):
        raise ValueError("trailing bytes")
    return ops


def json_packet(ops: Sequence[Op], load_names: Sequence[str]) -> bytes:
    """Equivalent compact JSON (the REST baseline), with human-readable names."""

    def target(op: Op) -> str:
        if op.kind.startswith("load") or op.kind == "reserve":
            return load_names[op.target]
        if op.kind.startswith("edge"):
            return EDGES[op.target][2]
        return ""

    rows = [
        {
            "replica": REPLICAS[o.replica],
            "seq": o.seq,
            "t_s": o.t_s,
            "kind": o.kind,
            "target": target(o),
            "value": list(o.path) if o.kind == "route" else o.value,
        }
        for o in ops
    ]
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()


B45 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"


def base45(data: bytes) -> str:
    """RFC 9285 Base45 — maps onto the QR alphanumeric mode."""
    out = []
    for i in range(0, len(data), 2):
        chunk = data[i : i + 2]
        if len(chunk) == 2:
            n = chunk[0] * 256 + chunk[1]
            c, n = n % 45, n // 45
            d, e = n % 45, n // 45
            out += [B45[c], B45[d], B45[e]]
        else:
            n = chunk[0]
            out += [B45[n % 45], B45[n // 45]]
    return "".join(out)


def unbase45(text: str) -> bytes:
    vals = [B45.index(ch) for ch in text]
    out = bytearray()
    for i in range(0, len(vals), 3):
        chunk = vals[i : i + 3]
        if len(chunk) == 3:
            n = chunk[0] + chunk[1] * 45 + chunk[2] * 45 * 45
            out += bytes([n >> 8, n & 0xFF])
        else:
            out.append(chunk[0] + chunk[1] * 45)
    return bytes(out)


# Alphanumeric-mode capacity at error-correction level M, QR versions 1..20.
QR_ALNUM_M = [20, 38, 61, 90, 122, 154, 178, 221, 262, 311]
QR_ALNUM_M += [366, 419, 483, 528, 600, 656, 734, 816, 909, 970]


def qr_version(chars: int) -> int:
    for v, cap in enumerate(QR_ALNUM_M, start=1):
        if chars <= cap:
            return v
    return 0


# --- CRDT merge -------------------------------------------------------------------------------


@dataclass
class MergedState:
    loads_on: dict[str, bool]
    load_writer: dict[str, Op]
    edges_blocked: dict[int, bool]
    claims: dict[tuple[int, str], Op]
    stock_p: dict[int, int]
    stock_n: dict[int, int]
    eta: Op | None
    route: Op | None
    conflicts: list[tuple[ConflictKind, str, str]]

    def canonical(self) -> str:
        return json.dumps(
            {
                "loads": sorted(self.loads_on.items()),
                "edges": sorted(self.edges_blocked.items()),
                "claims": sorted((k[0], k[1], v.value) for k, v in self.claims.items()),
                "p": sorted(self.stock_p.items()),
                "n": sorted(self.stock_n.items()),
                "eta": self.eta.value if self.eta else None,
                "route": list(self.route.path) if self.route else None,
            }
        )

    def hash(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()[:12]

    def stock_delta(self) -> int:
        return sum(self.stock_p.values()) - sum(self.stock_n.values())


def merge(packets: Iterable[Sequence[Op]], loads: Sequence[Load]) -> MergedState:
    """Op-based CRDT fold: dedup by (replica, seq), apply in (time, replica, seq) order.
    Load/edge registers are last-writer-wins, except that switching a group 2 load off is
    rejected (domain guard). Stock is a PN-counter; fuel claims are per-(replica, target) LWW."""
    unique: dict[tuple[int, int], Op] = {}
    for packet in packets:
        for op in packet:
            unique[(op.replica, op.seq)] = op
    groups = {ld.name: ld.group for ld in loads}
    names = [ld.name for ld in loads]
    st = MergedState(
        loads_on={ld.name: True for ld in loads},
        load_writer={},
        edges_blocked={},
        claims={},
        stock_p={},
        stock_n={},
        eta=None,
        route=None,
        conflicts=[],
    )
    for op in sorted(unique.values()):
        who = REPLICAS[op.replica]
        if op.kind in ("load_on", "load_off"):
            name = names[op.target]
            value = op.kind == "load_on"
            if not value and groups[name] == 2:
                st.conflicts.append(
                    ("guard", name, f"{who} switch-off rejected: group 2 is uninterruptible")
                )
                continue
            prev = st.load_writer.get(name)
            if prev and prev.replica != op.replica and st.loads_on[name] != value:
                st.conflicts.append(
                    (
                        "lww",
                        name,
                        (
                            f"{who} {'ON' if value else 'OFF'} @{op.t_s}s overrides "
                            f"{REPLICAS[prev.replica]} {'ON' if not value else 'OFF'} "
                            f"@{prev.t_s}s"
                        ),
                    )
                )
            st.loads_on[name] = value
            st.load_writer[name] = op
        elif op.kind in ("edge_block", "edge_open"):
            st.edges_blocked[op.target] = op.kind == "edge_block"
        elif op.kind == "reserve":
            st.claims[(op.replica, names[op.target])] = op
        elif op.kind == "stock":
            bucket = st.stock_p if op.value >= 0 else st.stock_n
            bucket[op.replica] = bucket.get(op.replica, 0) + abs(op.value)
        elif op.kind == "eta":
            st.eta = op
        elif op.kind == "route":
            st.route = op
    return st


def allocate(
    claims: Iterable[Op], available: int, loads: Sequence[Load], by_priority: bool
) -> dict[tuple[int, int], int]:
    """Grant fuel claims greedily. Priority order: medical group desc, then time, then replica.
    FIFO baseline: time, then replica."""
    groups = [ld.group for ld in loads]

    def key(op: Op) -> tuple[int, int, int]:
        return (-groups[op.target] if by_priority else 0, op.t_s, op.replica)

    left = max(available, 0)
    granted = {}
    for op in sorted(claims, key=key):
        g = min(op.value, left)
        granted[(op.replica, op.target)] = g
        left -= g
    return granted


def converges(packets: Sequence[Sequence[Op]], loads: Sequence[Load]) -> tuple[bool, int, str]:
    """Merge every delivery order, plus one duplicated delivery, and compare state hashes."""
    orders = list(itertools.permutations(packets))
    hashes = {merge(order, loads).hash() for order in orders}
    if packets:
        hashes.add(merge([*packets, packets[0]], loads).hash())
    reference = merge(packets, loads).hash()
    return hashes == {reference}, len(orders) + (1 if packets else 0), reference
