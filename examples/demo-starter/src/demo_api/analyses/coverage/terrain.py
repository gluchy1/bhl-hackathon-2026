"""Pure-Python terrain link check and greedy relay planner (no numpy, no GDAL).

Model (deliberately simple, documented so nobody mistakes it for ITM/Longley-Rice):
- terrain: bilinear sample of a regular lat/lon DEM grid (bare-earth-ish; no trees/buildings);
- geometry: straight ray between antenna tips over a curved earth with k = 4/3 refraction;
- loss: free-space path loss + single knife-edge diffraction (ITU-R P.526 J(v) approximation)
  at the most obstructing profile point (Bullington-style worst edge, not Deygout multi-edge);
- link "up" when total loss <= the radio's budget (tx power + gains - sensitivity - fade margin).
"""

import math
from array import array
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

EARTH_R_M = 6_371_000.0
K_FACTOR = 4.0 / 3.0
C_M_S = 299_792_458.0


@dataclass(frozen=True, slots=True)
class Grid:
    """Regular lat/lon grid; row 0 is the north edge, cell centres at lat0 - r*dlat, lon0 + c*dlon."""

    lat0: float
    lon0: float
    dlat: float
    dlon: float
    nrows: int
    ncols: int
    z: array  # float32 heights, row-major, metres

    def height(self, lat: float, lon: float) -> float:
        r = (self.lat0 - lat) / self.dlat
        c = (lon - self.lon0) / self.dlon
        r = min(max(r, 0.0), self.nrows - 1.000001)
        c = min(max(c, 0.0), self.ncols - 1.000001)
        r0, c0 = int(r), int(c)
        fr, fc = r - r0, c - c0
        i = r0 * self.ncols + c0
        z = self.z
        top = z[i] * (1 - fc) + z[i + 1] * fc
        bot = z[i + self.ncols] * (1 - fc) + z[i + self.ncols + 1] * fc
        return top * (1 - fr) + bot * fr

    def contains(self, lat: float, lon: float) -> bool:
        return (
            self.lat0 - (self.nrows - 1) * self.dlat <= lat <= self.lat0
            and self.lon0 <= lon <= self.lon0 + (self.ncols - 1) * self.dlon
        )

    def coarsen(self, factor: int) -> "Grid":
        """Every `factor`-th sample (a cheap stand-in for a lower-resolution DEM)."""
        rows = range(0, self.nrows, factor)
        cols = range(0, self.ncols, factor)
        z = array("f", (self.z[r * self.ncols + c] for r in rows for c in cols))
        return Grid(
            self.lat0, self.lon0, self.dlat * factor, self.dlon * factor, len(rows), len(cols), z
        )


@dataclass(frozen=True, slots=True)
class Radio:
    name: str
    freq_mhz: float
    budget_db: float  # max tolerable path loss incl. fade margin
    site_agl_m: float  # antenna height at a site
    relay_agl_m: float  # antenna height of a deployed relay mast/node


@dataclass(frozen=True, slots=True)
class Link:
    distance_m: float
    los_clear: bool  # geometric ray clears terrain + earth bulge
    fresnel_clear: bool  # >= 60% of first Fresnel zone clear everywhere
    v_max: float  # worst knife-edge parameter
    loss_db: float
    up: bool


def distance_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * EARTH_R_M * math.asin(min(1.0, math.sqrt(h)))


def knife_edge_db(v: float) -> float:
    """ITU-R P.526 approximation of single knife-edge diffraction loss J(v)."""
    if v <= -0.78:
        return 0.0
    return 6.9 + 20 * math.log10(math.sqrt((v - 0.1) ** 2 + 1) + v - 0.1)


def fspl_db(d_m: float, freq_mhz: float) -> float:
    return 20 * math.log10(max(d_m, 1.0) / 1000) + 20 * math.log10(freq_mhz) + 32.44


def link(
    grid: Grid,
    a: tuple[float, float],
    b: tuple[float, float],
    agl_a: float,
    agl_b: float,
    radio: Radio,
    step_m: float = 30.0,
) -> Link:
    d = distance_m(a, b)
    lam = C_M_S / (radio.freq_mhz * 1e6)
    za = grid.height(*a) + agl_a
    zb = grid.height(*b) + agl_b
    n = max(2, int(d / step_m))
    los_clear = fresnel_clear = True
    v_max = -math.inf
    for i in range(1, n):
        t = i / n
        x = d * t
        ground = grid.height(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        bulge = x * (d - x) / (2 * K_FACTOR * EARTH_R_M)
        clearance = za + (zb - za) * t - (ground + bulge)
        r1 = math.sqrt(lam * x * (d - x) / d)
        if clearance <= 0:
            los_clear = False
        if clearance < 0.6 * r1:
            fresnel_clear = False
        v = -clearance * math.sqrt(2 * d / (lam * x * (d - x)))
        v_max = max(v_max, v)
    loss = fspl_db(d, radio.freq_mhz) + knife_edge_db(v_max)
    return Link(d, los_clear, fresnel_clear, v_max, loss, loss <= radio.budget_db)


@dataclass(slots=True)
class Plan:
    relays: list[int] = field(default_factory=list)  # indices into the candidate list
    connected: bool = False


def _components(n_sites: int, edges: dict[int, set[int]], active: Iterable[int]) -> int:
    """Number of connected groups that contain at least one site (nodes 0..n_sites-1)."""
    nodes = set(range(n_sites)) | set(active)
    seen: set[int] = set()
    groups = 0
    for s in range(n_sites):
        if s in seen:
            continue
        groups += 1
        stack = [s]
        seen.add(s)
        while stack:
            u = stack.pop()
            for w in edges.get(u, ()):
                if w in nodes and w not in seen:
                    seen.add(w)
                    stack.append(w)
    return groups


def greedy_relays(n_sites: int, n_cand: int, edges: dict[int, set[int]], max_relays: int) -> Plan:
    """Add the candidate (or linked candidate pair) that merges the most site groups per relay.

    Nodes 0..n_sites-1 are sites, n_sites..n_sites+n_cand-1 are relay candidates. Deterministic:
    ties go to the lowest index.
    """
    plan = Plan()
    chosen: list[int] = []
    groups = _components(n_sites, edges, chosen)
    cands = range(n_sites, n_sites + n_cand)
    while groups > 1 and len(chosen) < max_relays:
        best: tuple[float, list[int]] = (0.0, [])
        for c in cands:
            if c in chosen:
                continue
            gain = groups - _components(n_sites, edges, [*chosen, c])
            if gain > best[0]:
                best = (float(gain), [c])
        if not best[1]:
            for c in cands:
                if c in chosen or not edges.get(c):
                    continue
                for c2 in edges[c]:
                    if c2 < c or c2 < n_sites or c2 in chosen:
                        continue
                    gain = (groups - _components(n_sites, edges, [*chosen, c, c2])) / 2
                    if gain > best[0]:
                        best = (gain, [c, c2])
        if not best[1]:
            break
        chosen.extend(best[1])
        groups = _components(n_sites, edges, chosen)
    plan.relays = [c - n_sites for c in chosen]
    plan.connected = groups == 1
    return plan


def ordered_relays(
    n_sites: int, order: Sequence[int], edges: dict[int, set[int]], max_relays: int
) -> Plan:
    """Baseline: add candidates in a fixed order (e.g. highest peaks first) until connected."""
    chosen: list[int] = []
    for c in order:
        if _components(n_sites, edges, chosen) == 1 or len(chosen) >= max_relays:
            break
        chosen.append(n_sites + c)
    return Plan([c - n_sites for c in chosen], _components(n_sites, edges, chosen) == 1)
