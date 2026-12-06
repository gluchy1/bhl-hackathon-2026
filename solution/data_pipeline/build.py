"""Build base RegionPacks (terrain, priors, truth, roads, vectors) from `data/raw/` into `data/build/`.

    cd solution && uv run --group pipeline python -m data_pipeline.build [--region nysa-2024]

`engine.finalize` later adds the calibrated model, scenarios and presets and writes the shipped
packs to `demo-data/packs/`. Raster sources are read as windows of cloud-optimised GeoTIFFs.

Terrain (see prep/methods.md#locked-architecture):
1. DEM (Copernicus GLO-30 DSM) sampled bilinearly at 30 m cell centres.
2. Drainage seeds = OSM river centrelines (+ GFM permanent water where available). Canals are
   not seeds: their level is set by sluices and pumps (mill races, polder drainage behind levees),
   not by the gauged river stage, so seeding them floods protected land at any stage rise.
3. River surface = 20th percentile of seed DEM values within 300 m (drops bridge decks/trees),
   propagated to each land cell from its nearest seed whose surface is not above the cell DEM
   (hydrologically constrained REM >= 0 on land; perched canals/reservoirs cannot flood downhill).
4. Spill level = priority-flood (4-connected min-max path) of REM from the seeds.
"""

from __future__ import annotations

import argparse
import heapq
import importlib
import itertools
import json
import math
import re
import statistics
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import numpy as np
from engine.pack import (
    EMS_AOI,
    EMS_FLOOD,
    GFM_EXCLUSION,
    GFM_FLOOD,
    GFM_NODATA,
    GFM_REFWATER,
    ISOK_BREACH,
    ISOK_DAM,
    ISOK_Q02,
    ISOK_Q1,
    ISOK_Q10,
    NODATA_U16,
    SCHEMA,
    TERRAIN_OFFSET_CM,
    encode_array,
)
from engine.router import haversine

from data_pipeline.fetch import RAW
from data_pipeline.regions import CELL_M, IMAGE_TIME, REGIONS, Region

BUILD = RAW.parent / "build"
CACHE = RAW.parent / "cache"
# OSM waterways that follow the gauged river stage (canals are sluice/pump controlled; see docstring).
SEED_WATERWAYS = ("river",)
DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/{stem}/{stem}.tif"
GFM_ALLOWED_HOSTS = frozenset({"stac.eodc.eu", "data.eodc.eu"})
EMS_LAYERS = {
    "observedEventA": "EMSR756_AOI03_DEL_PRODUCT_observedEventA_v1.json",
    "areaOfInterestA": "EMSR756_AOI03_DEL_PRODUCT_areaOfInterestA_v1.json",
}
SPEED_KMH = {
    "motorway": 110,
    "trunk": 90,
    "primary": 70,
    "secondary": 60,
    "tertiary": 50,
    "unclassified": 40,
    "residential": 30,
    "living_street": 15,
}
SAMPLE_STEP_M = 10.0
SURFACE_RADIUS_M = 300.0
SURFACE_BIN_M = 0.5


class Grid:
    def __init__(self, bbox: tuple[float, float, float, float], cell: float = CELL_M) -> None:
        self.west, self.south, self.east, self.north = bbox
        self.cell = cell
        self.kx = 111_320.0 * math.cos(math.radians((self.south + self.north) / 2))
        self.ky = 110_540.0
        self.width = math.ceil((self.east - self.west) * self.kx / cell)
        self.height = math.ceil((self.north - self.south) * self.ky / cell)

    def centres(self) -> tuple[np.ndarray, np.ndarray]:
        cols = np.arange(self.width)
        rows = np.arange(self.height)
        lon = self.west + (cols + 0.5) * self.cell / self.kx
        lat = self.north - (rows + 0.5) * self.cell / self.ky
        lon2, lat2 = np.meshgrid(lon, lat)
        return lon2.ravel(), lat2.ravel()

    def xy(self, lon: float, lat: float) -> tuple[float, float]:
        """Fractional (col, row) of a lon/lat."""
        return (lon - self.west) * self.kx / self.cell, (self.north - lat) * self.ky / self.cell

    def index(self, lon: float, lat: float) -> int | None:
        x, y = self.xy(lon, lat)
        c, r = math.floor(x), math.floor(y)
        if 0 <= c < self.width and 0 <= r < self.height:
            return r * self.width + c
        return None

    def metres(self, a: tuple[float, float], b: tuple[float, float]) -> float:
        return math.hypot((b[0] - a[0]) * self.kx, (b[1] - a[1]) * self.ky)


# ---------------------------------------------------------------- polygon rasterisation


def burn(grid: Grid, mask: np.ndarray, rings: list[list[tuple[float, float]]], value: int) -> None:
    """Even-odd scanline fill of one feature (all rings, holes stay empty) at cell centres."""
    rows: dict[int, list[float]] = {}
    for ring in rings:
        pts = [grid.xy(lon, lat) for lon, lat in ring]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1], strict=True):
            if y1 == y2:
                continue
            lo, hi = (y1, y2) if y1 < y2 else (y2, y1)
            r0 = max(0, math.ceil(lo - 0.5))
            r1 = min(grid.height - 1, math.ceil(hi - 0.5) - 1)
            for r in range(r0, r1 + 1):
                yc = r + 0.5
                rows.setdefault(r, []).append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
    feature = np.zeros(grid.width * grid.height, dtype=bool)
    for r, xs in rows.items():
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2], strict=False):
            c0 = max(0, math.ceil(a - 0.5))
            c1 = min(grid.width, math.ceil(b - 0.5))
            if c1 > c0:
                sl = slice(r * grid.width + c0, r * grid.width + c1)
                feature[sl] = ~feature[sl]  # even-odd across rings of the same feature
    mask[feature] |= value


def geojson_rings(geometry: dict[str, Any]) -> list[list[tuple[float, float]]]:
    coords = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        return [[(p[0], p[1]) for p in ring] for ring in coords]
    if geometry["type"] == "MultiPolygon":
        return [[(p[0], p[1]) for p in ring] for poly in coords for ring in poly]
    return []


_FEATURE = re.compile(r"<nz-core:HazardArea .*?</nz-core:HazardArea>", re.DOTALL)
_GEOM = re.compile(r"<nz-core:geometry>(.*?)</nz-core:geometry>", re.DOTALL)
_SCENARIO = re.compile(r"<nz-core:qualitativeLikelihood>([^<]+)<")
_RING = re.compile(r"\(([^()]+)\)")


def isok_bit(scenario: str) -> int:
    """Classify by the scenario text, not `probabilityOfOccurrence` (0.2 % is reported as 0.02 and
    the embankment-failure scenario as 0.01, so the number alone mislabels zones)."""
    text = scenario.lower()
    if "budowli pi" in text:
        return ISOK_DAM
    if "wal" in text or "wał" in text:
        return ISOK_BREACH
    if "10%" in text:
        return ISOK_Q10
    if "0,2%" in text:
        return ISOK_Q02
    if "1%" in text:
        return ISOK_Q1
    return ISOK_Q02


def wkt_rings_latlon(wkt: str) -> list[list[tuple[float, float]]]:
    rings = []
    for body in _RING.findall(wkt):
        ring = []
        for pair in body.split(","):
            lat, lon = pair.split()
            ring.append((float(lon), float(lat)))
        rings.append(ring)
    return rings


def build_isok(grid: Grid, gml_path: Path) -> tuple[np.ndarray, Counter]:
    mask = np.zeros(grid.width * grid.height, dtype=np.uint8)
    counts: Counter = Counter()
    gml = gml_path.read_text(encoding="utf-8")
    for feat in _FEATURE.findall(gml):
        geom, scen = _GEOM.search(feat), _SCENARIO.search(feat)
        if not geom:
            continue
        bit = isok_bit(scen.group(1) if scen else "")
        counts[bit] += 1
        burn(grid, mask, wkt_rings_latlon(geom.group(1)), bit)
    # Nested by definition: Q10 ⊂ Q1 ⊂ Q0.2 → keep the bits cumulative.
    mask[(mask & ISOK_Q10) != 0] |= ISOK_Q1
    mask[(mask & ISOK_Q1) != 0] |= ISOK_Q02
    return mask, counts


def build_ems(grid: Grid) -> tuple[np.ndarray, dict[str, int]]:
    mask = np.zeros(grid.width * grid.height, dtype=np.uint8)
    with zipfile.ZipFile(RAW / "ems_aoi03.zip") as zf:
        flood = json.loads(zf.read(EMS_LAYERS["observedEventA"]))
        aoi = json.loads(zf.read(EMS_LAYERS["areaOfInterestA"]))
    for feat in aoi["features"]:
        burn(grid, mask, geojson_rings(feat["geometry"]), EMS_AOI)
    for feat in flood["features"]:
        burn(grid, mask, geojson_rings(feat["geometry"]), EMS_FLOOD)
    return mask, {"flood_polygons": len(flood["features"])}


# ---------------------------------------------------------------- rasters (rasterio, optional)


def _rasterio() -> Any:
    try:
        return importlib.import_module("rasterio")
    except ImportError as exc:  # pragma: no cover - pipeline-only dependency
        raise SystemExit(
            "build needs: uv run --group pipeline python -m data_pipeline.build"
        ) from exc


def sample_dem(region: Region, grid: Grid) -> np.ndarray:
    CACHE.mkdir(parents=True, exist_ok=True)
    cache = CACHE / f"{region.id}_dem.npy"
    if cache.exists():
        return np.load(cache)
    rasterio = _rasterio()
    windows = importlib.import_module("rasterio.windows")
    ndimage = importlib.import_module("scipy.ndimage")
    lon, lat = grid.centres()
    out = np.full(lon.shape, np.nan)
    for stem in region.dem_tiles:
        with rasterio.open("/vsicurl/" + DEM_URL.format(stem=stem)) as src:
            m = 0.01
            win = (
                windows.from_bounds(
                    grid.west - m, grid.south - m, grid.east + m, grid.north + m, src.transform
                )
                .round_offsets()
                .round_lengths()
            )
            arr = src.read(1, window=win, boundless=True, fill_value=np.nan).astype(np.float64)
            tr = src.window_transform(win)
        col = (lon - tr.c) / tr.a - 0.5
        row = (lat - tr.f) / tr.e - 0.5
        vals = ndimage.map_coordinates(arr, [row, col], order=1, mode="nearest")
        inside = (col >= 0) & (col <= arr.shape[1] - 1) & (row >= 0) & (row <= arr.shape[0] - 1)
        valid = inside & np.isfinite(vals)
        out[valid] = vals[valid]
    np.save(cache, out)
    return out


def sample_gfm(region: Region, grid: Grid) -> np.ndarray | None:
    items_path = RAW / region.id / "gfm_items.json"
    if not region.gfm_tiles or not items_path.exists():
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    cache = CACHE / f"{region.id}_gfm.npy"
    if cache.exists():
        return np.load(cache)
    rasterio = _rasterio()
    warp = importlib.import_module("rasterio.warp")
    items = json.loads(items_path.read_text())["features"]
    items = sorted(
        (it for it in items if it["properties"]["datetime"].startswith("2024-09-15")),
        key=lambda it: it["id"],
    )
    lon, lat = grid.centres()
    n = lon.size
    seen_any = np.zeros(n, dtype=bool)
    bits = np.zeros(n, dtype=np.uint8)
    assets = (
        ("ensemble_flood_extent", GFM_FLOOD),
        ("exclusion_mask", GFM_EXCLUSION),
        ("reference_water_mask", GFM_REFWATER),
    )
    for it in items:
        for asset, bit in assets:
            href = it["assets"][asset]["href"]
            parsed = urlparse(href)
            if parsed.scheme != "https" or (parsed.hostname or "").lower() not in GFM_ALLOWED_HOSTS:
                raise ValueError(f"disallowed GFM asset URL: {href!r}")
            with rasterio.open("/vsicurl/" + href) as src:
                xs, ys = warp.transform("EPSG:4326", src.crs, lon.tolist(), lat.tolist())
                xs, ys = np.asarray(xs), np.asarray(ys)
                inv = ~src.transform
                cols = np.floor(inv.a * xs + inv.b * ys + inv.c).astype(np.int64)
                rows = np.floor(inv.d * xs + inv.e * ys + inv.f).astype(np.int64)
                ok = (cols >= 0) & (cols < src.width) & (rows >= 0) & (rows < src.height)
                if not ok.any():
                    continue
                r0, r1 = rows[ok].min(), rows[ok].max() + 1
                c0, c1 = cols[ok].min(), cols[ok].max() + 1
                win = ((int(r0), int(r1)), (int(c0), int(c1)))
                arr = src.read(1, window=win)
                vals = np.full(n, 255, dtype=np.int64)
                vals[ok] = arr[rows[ok] - r0, cols[ok] - c0]
            valid = vals != 255
            if asset == "ensemble_flood_extent":
                seen_any |= valid
            bits[valid & (vals == 1)] |= bit
            print(f"  GFM {it['id'][-30:]} {asset}: {int((vals == 1).sum())} cells")
    bits[~seen_any] |= GFM_NODATA
    np.save(cache, bits)
    return bits


# ---------------------------------------------------------------- terrain


def line_cells(grid: Grid, coords: list[tuple[float, float]], step: float = 10.0) -> list[int]:
    cells: list[int] = []
    for a, b in itertools.pairwise(coords):
        n = max(1, math.ceil(grid.metres(a, b) / step))
        for i in range(n + 1):
            idx = grid.index(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            if idx is not None and (not cells or cells[-1] != idx):
                cells.append(idx)
    return cells


def terrain(
    grid: Grid, dem: np.ndarray, seeds: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ndimage = importlib.import_module("scipy.ndimage")
    spatial = importlib.import_module("scipy.spatial")
    h, w = grid.height, grid.width
    dem2 = dem.reshape(h, w).copy()
    if np.isnan(dem2).any():
        dem2 = np.where(np.isnan(dem2), np.nanmax(dem2), dem2)
    seed_idx = np.flatnonzero(seeds)
    sr, sc = np.divmod(seed_idx, w)
    tree = spatial.KDTree(np.column_stack([sr, sc]) * grid.cell)
    elev = dem2.ravel()[seed_idx]
    surface_at_seed = np.empty(len(seed_idx))
    for i, nb in enumerate(tree.query_ball_point(tree.data, SURFACE_RADIUS_M)):
        surface_at_seed[i] = np.percentile(elev[nb], 20)
    lookup = np.full(h * w, np.nan)
    lookup[seed_idx] = surface_at_seed
    lookup2 = lookup.reshape(h, w)
    seed_mask2 = seeds.reshape(h, w)

    # Elevation-constrained nearest-seed surface: each land cell takes its nearest drainage seed
    # with smoothed surface <= cell DEM (binned with ceil/floor so s_bin <= d_bin guarantees
    # surface_at_seed <= DEM). Perched canals, hillside streams, and dammed reservoirs can never
    # project negative REM downhill into lower valleys.
    s_min = float(np.floor(surface_at_seed.min() / SURFACE_BIN_M) * SURFACE_BIN_M)
    s_bins = np.ceil((surface_at_seed - s_min) / SURFACE_BIN_M).astype(np.int64)
    d_bins = np.floor((dem2 - s_min) / SURFACE_BIN_M).astype(np.int64)
    uniq_s_bins = np.unique(s_bins)

    surface = np.full((h, w), np.nan)
    active_seeds = np.zeros(h * w, dtype=bool)
    for k_idx, b in enumerate(uniq_s_bins):
        active_seeds[seed_idx[s_bins == b]] = True
        next_b = uniq_s_bins[k_idx + 1] if k_idx + 1 < len(uniq_s_bins) else None
        if k_idx == 0:
            target = (d_bins < next_b) if next_b is not None else np.ones((h, w), dtype=bool)
        elif next_b is not None:
            target = (d_bins >= b) & (d_bins < next_b)
        else:
            target = d_bins >= b
        if not target.any():
            continue
        _, (ir, ic) = ndimage.distance_transform_edt(
            ~active_seeds.reshape(h, w), return_indices=True
        )
        surface[target] = lookup2[ir[target], ic[target]]

    # Seeds keep their own smoothed river surface; clamp any land depression below the lowest seed.
    surface[seed_mask2] = lookup2[seed_mask2]
    rem = dem2 - surface
    remf = rem.ravel()
    remf[~seeds] = np.maximum(remf[~seeds], 0.0)

    # Priority-flood: spill(c) = min over paths from a seed of the max REM along the path.
    spill = np.full(h * w, np.inf)
    heap: list[tuple[float, int]] = []
    for i in seed_idx.tolist():
        spill[i] = max(remf[i], 0.0)
        heap.append((spill[i], i))
    heapq.heapify(heap)
    done = np.zeros(h * w, dtype=bool)
    while heap:
        lvl, i = heapq.heappop(heap)
        if done[i]:
            continue
        done[i] = True
        r, c = divmod(i, w)
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < h and 0 <= nc < w:
                j = nr * w + nc
                if not done[j]:
                    nl = max(lvl, remf[j])
                    if nl < spill[j]:
                        spill[j] = nl
                        heapq.heappush(heap, (nl, j))
    gy, gx = np.gradient(dem2, grid.cell)
    slope = np.degrees(np.arctan(np.hypot(gx, gy))).ravel()
    return remf, spill, slope


def to_u16_terrain(metres: np.ndarray) -> np.ndarray:
    cm = np.round(metres * 100.0) + TERRAIN_OFFSET_CM
    out = np.clip(cm, 0, NODATA_U16 - 1)
    out[~np.isfinite(metres)] = NODATA_U16
    return out.astype(np.uint16)


# ---------------------------------------------------------------- roads


def road_class(tags: dict[str, str]) -> str:
    return tags.get("highway", "").removesuffix("_link")


def way_direction(tags: dict[str, str]) -> int:
    """Return 1 (forward one-way u->v), -1 (reverse one-way v->u), or 0 (bidirectional)."""
    ow = tags.get("oneway", "").strip().lower()
    if ow in ("-1", "reverse"):
        return -1
    if ow in ("yes", "true", "1"):
        return 1
    if ow in ("no", "false", "0"):
        return 0
    if tags.get("highway", "") in ("motorway", "motorway_link"):
        return 1
    if tags.get("junction", "").strip().lower() in ("roundabout", "circular"):
        return 1
    return 0


def build_graph(grid: Grid, ways: list[dict[str, Any]]) -> dict[str, Any]:
    """Contract OSM highway ways into a junction graph; keep the largest connected component."""
    roads = [w for w in ways if road_class(w.get("tags", {})) in SPEED_KMH]
    coords: dict[int, tuple[float, float]] = {}
    uses: Counter = Counter()
    for way in roads:
        for nid, pt in zip(way["nodes"], way["geometry"], strict=True):
            coords[nid] = (pt["lon"], pt["lat"])
        for i, nid in enumerate(way["nodes"]):
            uses[nid] += 2 if i in (0, len(way["nodes"]) - 1) else 1
    # u, v, osm path (oriented u->v), speed, bridge, oneway, sampled grid cells
    raw_edges: list[tuple[int, int, list[int], int, int, int, list[int]]] = []
    for way in sorted(roads, key=lambda w: w["id"]):
        tags = way.get("tags", {})
        speed = SPEED_KMH[road_class(tags)]
        bridge = 1 if tags.get("bridge", "no") not in ("no", "") else 0
        direction = way_direction(tags)
        ids = way["nodes"]
        start = 0
        for i in range(1, len(ids)):
            if uses[ids[i]] > 1 or i == len(ids) - 1:
                path = ids[start : i + 1]
                if path[0] != path[-1]:
                    if direction == -1:
                        path = path[::-1]
                    oneway = 1 if direction != 0 else 0
                    pts = [coords[n] for n in path]
                    cells = line_cells(grid, pts, SAMPLE_STEP_M)
                    if cells:
                        raw_edges.append((path[0], path[-1], path, speed, bridge, oneway, cells))
                start = i
    # largest weakly connected component (union-find)
    parent: dict[int, int] = {}

    def find(x: int) -> int:
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v, *_ in raw_edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[max(ru, rv)] = min(ru, rv)
    sizes = Counter(find(u) for u, *_ in raw_edges)
    main = min(sizes, key=lambda r: (-sizes[r], r))
    raw_edges = [e for e in raw_edges if find(e[0]) == main]
    node_ids = sorted({n for e in raw_edges for n in (e[0], e[1])})
    index = {nid: i for i, nid in enumerate(node_ids)}
    u_arr, v_arr, length_dm, speed, bridge, oneway_arr = [], [], [], [], [], []
    sample_off, samples, coord_off, coords_e6 = [0], [], [0], []
    for u, v, path, spd, br, ow, cells in raw_edges:
        pts = [coords[n] for n in path]
        # Spherical haversine rounded up to dm (>= quantized endpoint chord) so A*'s haversine
        # heuristic stays strictly admissible (h(u, v) <= t(u, v)) on every edge.
        seg_len = sum(haversine(a[0], a[1], b[0], b[1]) for a, b in itertools.pairwise(pts))
        chord_len = haversine(
            round(pts[0][0] * 1e6) / 1e6,
            round(pts[0][1] * 1e6) / 1e6,
            round(pts[-1][0] * 1e6) / 1e6,
            round(pts[-1][1] * 1e6) / 1e6,
        )
        u_arr.append(index[u])
        v_arr.append(index[v])
        length_dm.append(max(1, math.ceil(max(seg_len, chord_len) * 10.0)))
        speed.append(spd)
        bridge.append(br)
        oneway_arr.append(ow)
        seen: set[int] = set()
        for c in cells:
            if c not in seen:
                seen.add(c)
                samples.append(c)
        sample_off.append(len(samples))
        for lon, lat in pts:
            coords_e6.extend((round(lon * 1e6), round(lat * 1e6)))
        coord_off.append(len(coords_e6) // 2)
    lon_e6 = [round(coords[n][0] * 1e6) for n in node_ids]
    lat_e6 = [round(coords[n][1] * 1e6) for n in node_ids]
    return {
        "arrays": {
            "lon_e6": encode_array(np.array(lon_e6), "i32"),
            "lat_e6": encode_array(np.array(lat_e6), "i32"),
            "u": encode_array(np.array(u_arr), "u32"),
            "v": encode_array(np.array(v_arr), "u32"),
            "length_dm": encode_array(np.array(length_dm), "u32"),
            "speed_kmh": encode_array(np.array(speed), "u8"),
            "bridge": encode_array(np.array(bridge), "u8"),
            "oneway": encode_array(np.array(oneway_arr), "u8"),
            "sample_off": encode_array(np.array(sample_off), "u32"),
            "samples": encode_array(np.array(samples), "u32"),
        },
        "vectors": {
            "edge_coord_off": encode_array(np.array(coord_off), "u32"),
            "edge_coords_e6": encode_array(np.array(coords_e6), "i32"),
        },
        "osm_index": index,
        "stats": {
            "nodes": len(node_ids),
            "edges": len(u_arr),
            "bridges": int(sum(bridge)),
            "oneway": int(sum(oneway_arr)),
        },
    }


def polylines(ways: list[dict[str, Any]], pred: Any) -> dict[str, Any]:
    off, coords = [0], []
    for way in sorted(ways, key=lambda w: w["id"]):
        if not pred(way.get("tags", {})) or "geometry" not in way:
            continue
        for pt in way["geometry"]:
            coords.extend((round(pt["lon"] * 1e6), round(pt["lat"] * 1e6)))
        off.append(len(coords) // 2)
    return {
        "off": encode_array(np.array(off), "u32"),
        "coords_e6": encode_array(np.array(coords), "i32"),
        "count": len(off) - 1,
    }


# ---------------------------------------------------------------- gauge


def gauge_meta(region: Region) -> dict[str, Any]:
    with zipfile.ZipFile(RAW / "codz_2024.zip") as zf:
        text = zf.read("codz_2024.csv").decode("cp1250")
    pre_event, series, station_id = [], {}, ""
    for line in text.splitlines():
        f = line.replace('"', "").split(",")
        if len(f) < 7 or f[1] != region.station:
            continue
        station_id = f[0]
        month, day, stage = int(f[4]), int(f[5]), int(f[6])
        if stage >= 9999:
            continue
        if 1 <= month <= 10:  # hydrological months Nov 2023 .. Aug 2024 (before the event)
            pre_event.append(stage)
        if month == 11 and 10 <= day <= 20:
            series[f"2024-09-{day:02d}"] = stage
    live = json.loads((RAW / "imgw_hydro_live.json").read_text())
    st = next(s for s in live if s["id_stacji"] == station_id)
    warning, alarm = int(st["stan_ostrzegawczy"]), int(st["stan_alarmowy"])
    return {
        "station": st["stacja"],
        "id": station_id,
        "river": st["rzeka"],
        "lon": float(st["lon"]),
        "lat": float(st["lat"]),
        "warning_cm": warning,
        "alarm_cm": alarm,
        "ref_cm": float(statistics.median(pre_event)),
        "max_calibrated_cm": alarm + 250,
        "daily_mean_cm": series,
        "thresholds_source": f"IMGW live API, read {time.strftime('%Y-%m-%d')}",
        "live_example": {
            "stage_cm": int(st["stan_wody"]),
            "measured": st["stan_wody_data_pomiaru"],
        },
    }


# ---------------------------------------------------------------- assembly


def build_region(region: Region) -> dict[str, Any]:
    t0 = time.time()
    grid = Grid(region.bbox)
    raw = RAW / region.id
    ways = json.loads((raw / "osm_ways.json").read_text())["elements"]
    ways = [w for w in ways if w["type"] == "way" and "geometry" in w]
    print(f"[{region.id}] grid {grid.width}x{grid.height}, {len(ways)} ways")

    dem = sample_dem(region, grid)
    gfm = sample_gfm(region, grid)
    seeds = np.zeros(grid.width * grid.height, dtype=bool)
    for way in ways:
        if way.get("tags", {}).get("waterway") in SEED_WATERWAYS:
            pts = [(p["lon"], p["lat"]) for p in way["geometry"]]
            seeds[line_cells(grid, pts)] = True
    if gfm is not None:
        seeds |= (gfm & GFM_REFWATER) != 0
    rem, spill, slope = terrain(grid, dem, seeds)
    isok, isok_counts = build_isok(grid, raw / "isok.gml")
    graph = build_graph(grid, ways)
    pois = []
    pois_raw = json.loads((raw / "osm_pois.json").read_text())["elements"]
    for el in sorted(pois_raw, key=lambda e: (e["type"], e["id"])):
        c = el if "lon" in el else el.get("center")
        if not c:
            continue
        pois.append(
            {
                "kind": el["tags"]["amenity"],
                "name": el["tags"].get("name", ""),
                "lon": round(c["lon"], 6),
                "lat": round(c["lat"], 6),
            }
        )
    arrays = {
        "rem": encode_array(to_u16_terrain(rem), "u16"),
        "spill": encode_array(to_u16_terrain(spill), "u16"),
        "isok": encode_array(isok, "u8"),
        "slope": encode_array(np.clip(np.round(slope * 4), 0, 255).astype(np.uint8), "u8"),
        "water": encode_array(seeds.astype(np.uint8), "u8"),
    }
    sources = [
        "Copernicus DEM GLO-30 (© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, Copernicus)",
        "ISOK MZP/MRP hazard maps (Wody Polskie, CC BY 4.0)",
        "IMGW-PIB hydrological data (Źródłem pochodzenia danych jest IMGW-PIB)",
        "© OpenStreetMap contributors (ODbL)",
    ]
    event = None
    if gfm is not None:
        arrays["gfm"] = encode_array(gfm, "u8")
        sources.append("Copernicus GFM (Sentinel-1, 2024-09-15 05:00-05:02 UTC)")
    if region.has_historical_ems:
        ems, ems_stats = build_ems(grid)
        arrays["ems"] = encode_array(ems, "u8")
        sources.append(
            "© European Union, Copernicus EMS EMSR756 AOI03 (observed 2024-09-15 05:01 UTC)"
        )
        event = {"image_time": IMAGE_TIME, "ems": ems_stats}
    egms = (
        json.loads((RAW / "egms_probe.json").read_text())
        if (RAW / "egms_probe.json").exists()
        else {}
    )
    doc = {
        "schema": SCHEMA,
        "id": region.id,
        "name": region.name,
        "bbox": list(region.bbox),
        "cell_m": grid.cell,
        "width": grid.width,
        "height": grid.height,
        "has_historical_ems": region.has_historical_ems,
        "fold": region.fold,
        "built": time.strftime("%Y-%m-%d"),
        "sources": sources,
        "gauge": gauge_meta(region),
        "event": event,
        "egms": {"available": False, "probe": egms},
        "stats": {
            "isok_features": {str(k): v for k, v in sorted(isok_counts.items())},
            "graph": graph["stats"],
            "dem_range_m": [round(float(np.nanmin(dem)), 1), round(float(np.nanmax(dem)), 1)],
            "seed_cells": int(seeds.sum()),
        },
        "arrays": arrays,
        "graph": graph["arrays"],
        "vectors": {
            "roads": graph["vectors"],
            "rivers": polylines(ways, lambda t: t.get("waterway") in ("river", "canal")),
            "dykes": polylines(
                ways,
                lambda t: (
                    t.get("man_made") == "dyke"
                    or (t.get("embankment") == "yes" and "highway" not in t)
                ),
            ),
        },
        "pois": pois,
    }
    print(f"[{region.id}] built in {time.time() - t0:.1f}s: {graph['stats']}")
    return doc


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--region", choices=sorted(REGIONS), action="append")
    args = ap.parse_args(argv)
    BUILD.mkdir(parents=True, exist_ok=True)
    for rid in args.region or sorted(REGIONS):
        doc = build_region(REGIONS[rid])
        path = BUILD / f"{rid}.json"
        path.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False))
        print(f"  wrote {path} ({path.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
