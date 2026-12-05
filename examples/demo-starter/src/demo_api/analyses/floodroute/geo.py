"""Pure-stdlib geometry: local projection, even-odd polygon rasterisation, OSM segment building.

No shapely/osmnx: polygons are burned into a 10 m byte grid once, then road edges are sampled
every few metres against the grid. Good enough for a backtest whose truth is a 20 m SAR product.
"""

import itertools
import math
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

type Ring = Sequence[tuple[float, float]]  # (lon, lat)


@dataclass(frozen=True)
class Grid:
    """A lon/lat box mapped to a metric raster of `cell` metres (equirectangular, fine at 20 km)."""

    west: float
    south: float
    east: float
    north: float
    cell: float = 10.0

    @property
    def kx(self) -> float:
        return 111_320.0 * math.cos(math.radians((self.south + self.north) / 2))

    @property
    def ky(self) -> float:
        return 110_540.0

    @property
    def width(self) -> int:
        return math.ceil((self.east - self.west) * self.kx / self.cell)

    @property
    def height(self) -> int:
        return math.ceil((self.north - self.south) * self.ky / self.cell)

    def xy(self, lon: float, lat: float) -> tuple[float, float]:
        return (lon - self.west) * self.kx / self.cell, (lat - self.south) * self.ky / self.cell

    def metres(self, a: tuple[float, float], b: tuple[float, float]) -> float:
        dx = (b[0] - a[0]) * self.kx
        dy = (b[1] - a[1]) * self.ky
        return math.hypot(dx, dy)


@dataclass
class Mask:
    grid: Grid
    cells: bytearray = field(init=False)

    def __post_init__(self) -> None:
        self.cells = bytearray(self.grid.width * self.grid.height)

    def burn(self, rings: Iterable[Ring]) -> None:
        """Fill one feature (all its rings, even-odd, so holes stay empty) into the mask."""
        g = self.grid
        rows: dict[int, list[float]] = {}
        for ring in rings:
            pts = [g.xy(lon, lat) for lon, lat in ring]
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1], strict=True):
                if y1 == y2:
                    continue
                lo, hi = (y1, y2) if y1 < y2 else (y2, y1)
                r0 = max(0, math.ceil(lo - 0.5))
                r1 = min(g.height - 1, math.ceil(hi - 0.5) - 1)
                for r in range(r0, r1 + 1):
                    yc = r + 0.5
                    rows.setdefault(r, []).append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        w = g.width
        for r, xs in rows.items():
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2], strict=False):
                c0 = max(0, math.ceil(a - 0.5))
                c1 = min(w, math.ceil(b - 0.5))
                if c1 > c0:
                    self.cells[r * w + c0 : r * w + c1] = b"\x01" * (c1 - c0)

    def hit(self, lon: float, lat: float) -> bool:
        x, y = self.grid.xy(lon, lat)
        c, r = int(x), int(y)
        if 0 <= c < self.grid.width and 0 <= r < self.grid.height:
            return self.cells[r * self.grid.width + c] == 1
        return False

    def touches(self, a: tuple[float, float], b: tuple[float, float], step_m: float = 5.0) -> bool:
        n = max(1, math.ceil(self.grid.metres(a, b) / step_m))
        return any(
            self.hit(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            for i in range(n + 1)
        )


def geojson_rings(geometry: dict) -> list[Ring]:
    """Every ring of a GeoJSON Polygon/MultiPolygon (lon, lat)."""
    coords = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        return [[(p[0], p[1]) for p in ring] for ring in coords]
    if geometry["type"] == "MultiPolygon":
        return [[(p[0], p[1]) for p in ring] for poly in coords for ring in poly]
    return []


_RING = re.compile(r"\(([^()]+)\)")


def wkt_rings_latlon(wkt: str) -> list[Ring]:
    """Rings of a (MULTI)POLYGON WKT written in lat lon order (ISOK INSPIRE WFS), as (lon, lat)."""
    rings: list[Ring] = []
    for body in _RING.findall(wkt):
        ring = []
        for pair in body.split(","):
            lat, lon = pair.split()
            ring.append((float(lon), float(lat)))
        rings.append(ring)
    return rings


@dataclass(frozen=True)
class Edge:
    u: int
    v: int
    length_m: float
    segment: int


@dataclass
class Network:
    nodes: dict[int, tuple[float, float]]
    edges: list[Edge]
    segments: int


def build_network(ways: Sequence[dict], grid: Grid) -> Network:
    """Split OSM ways (`nodes` + `geometry`) into segments between junctions; one edge per node pair."""
    coords: dict[int, tuple[float, float]] = {}
    uses: dict[int, int] = {}
    for way in ways:
        for nid, pt in zip(way["nodes"], way["geometry"], strict=True):
            coords[nid] = (pt["lon"], pt["lat"])
        for i, nid in enumerate(way["nodes"]):
            uses[nid] = uses.get(nid, 0) + (2 if i in (0, len(way["nodes"]) - 1) else 1)
    edges: list[Edge] = []
    segment = 0
    for way in ways:
        ids = way["nodes"]
        for i, (u, v) in enumerate(itertools.pairwise(ids)):
            if u == v:
                continue
            edges.append(Edge(u, v, grid.metres(coords[u], coords[v]), segment))
            if uses.get(v, 0) > 1 or i == len(ids) - 2:
                segment += 1
    return Network(coords, edges, segment)
