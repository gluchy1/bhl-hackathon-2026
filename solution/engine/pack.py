"""RegionPack: the offline unit the SDK ships (JSON + zlib/base64 typed arrays).

Layout contract shared with `web/src/sdk/pack.ts`:

- Grid: `width × height` cells of `cell_m` metres, row-major, **row 0 = north**. A lon/lat maps
  to `col = floor((lon - west) * kx / cell_m)`, `row = floor((north - lat) * ky / cell_m)` with
  `kx = 111320 * cos(mid_lat)`, `ky = 110540` (equirectangular; fine at 20 km).
- `arrays[name] = {"dtype": "u8"|"u16"|"i16"|"i32"|"u32", "data": base64(zlib(little-endian bytes))}`.
- Terrain arrays `rem` / `spill` are `u16` centimetres with `TERRAIN_OFFSET_CM` added (so the
  channel and hollows below the river surface stay representable): metres = (v - 2000) / 100.
- Truth arrays (`ems`) exist only in historical packs and are never read by the predictor.
"""

from __future__ import annotations

import base64
import json
import math
import re
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

SCHEMA = "flood-region-pack/1"
TERRAIN_OFFSET_CM = 2000
NODATA_U16 = 65535

# ISOK bits (cumulative: Q10 ⊂ Q1 ⊂ Q0.2)
ISOK_Q10, ISOK_Q1, ISOK_Q02, ISOK_BREACH, ISOK_DAM = 1, 2, 4, 8, 16
# GFM bits
GFM_FLOOD, GFM_EXCLUSION, GFM_REFWATER, GFM_NODATA = 1, 2, 4, 8
# EMS truth bits
EMS_FLOOD, EMS_AOI = 1, 2
TRUTH_ARRAYS = frozenset({"ems"})

DTYPES = {"u8": "<u1", "u16": "<u2", "i16": "<i2", "i32": "<i4", "u32": "<u4"}
MAX_INFLATE_BYTES = 64 * 1024 * 1024
ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "demo-data" / "packs"


def encode_array(arr: np.ndarray, dtype: str) -> dict[str, str]:
    raw = np.ascontiguousarray(arr, dtype=DTYPES[dtype]).tobytes()
    return {"dtype": dtype, "data": base64.b64encode(zlib.compress(raw, 9)).decode("ascii")}


def decode_array(obj: dict[str, str]) -> np.ndarray:
    dtype = obj["dtype"]
    if dtype not in DTYPES:
        raise ValueError(f"unsupported dtype {dtype!r}")
    decomp = zlib.decompressobj()
    raw = decomp.decompress(base64.b64decode(obj["data"]), MAX_INFLATE_BYTES + 1)
    if len(raw) > MAX_INFLATE_BYTES or decomp.unconsumed_tail:
        raise ValueError(f"compressed array exceeds {MAX_INFLATE_BYTES} byte limit")
    raw += decomp.flush()
    if len(raw) > MAX_INFLATE_BYTES:
        raise ValueError(f"compressed array exceeds {MAX_INFLATE_BYTES} byte limit")
    itemsize = np.dtype(DTYPES[dtype]).itemsize
    if len(raw) % itemsize != 0:
        raise ValueError(f"array length {len(raw)} not a multiple of {itemsize}")
    return np.frombuffer(raw, dtype=DTYPES[dtype]).copy()


@dataclass
class Graph:
    lon: np.ndarray  # float64 degrees per node
    lat: np.ndarray
    u: np.ndarray  # int edge endpoints
    v: np.ndarray
    length_m: np.ndarray  # float64
    speed_kmh: np.ndarray  # int
    bridge: np.ndarray  # 0/1
    oneway: np.ndarray  # 0 = bidirectional, 1 = directed u -> v
    sample_off: np.ndarray  # CSR offsets into `samples` (len = edges + 1)
    samples: np.ndarray  # cell indices along each edge
    adj_off: np.ndarray  # CSR outgoing adjacency: node -> edge ids (sorted by edge id)
    adj: np.ndarray

    @property
    def n_nodes(self) -> int:
        return len(self.lon)

    @property
    def n_edges(self) -> int:
        return len(self.u)


@dataclass
class Pack:
    meta: dict[str, Any]
    arrays: dict[str, np.ndarray]
    graph: Graph

    @property
    def width(self) -> int:
        return int(self.meta["width"])

    @property
    def height(self) -> int:
        return int(self.meta["height"])

    @property
    def cell_m(self) -> float:
        return float(self.meta["cell_m"])

    @property
    def kx(self) -> float:
        _w, s, _e, n = self.meta["bbox"]
        return 111_320.0 * math.cos(math.radians((s + n) / 2))

    ky = 110_540.0

    def cell_of(self, lon: float, lat: float) -> int | None:
        w, _s, _e, n = self.meta["bbox"]
        col = math.floor((lon - w) * self.kx / self.cell_m)
        row = math.floor((n - lat) * self.ky / self.cell_m)
        if 0 <= col < self.width and 0 <= row < self.height:
            return row * self.width + col
        return None

    def terrain_m(self, name: str) -> np.ndarray:
        """`rem` or `spill` in metres (float64); NODATA becomes +inf (never floods)."""
        raw = self.arrays[name].astype(np.float64)
        out = (raw - TERRAIN_OFFSET_CM) / 100.0
        out[self.arrays[name] == NODATA_U16] = np.inf
        return out


def build_adjacency(
    n_nodes: int, u: np.ndarray, v: np.ndarray, oneway: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Outgoing CSR adjacency: edge `e` is outgoing from `u[e]`, and from `v[e]` if not one-way."""
    lists: list[list[int]] = [[] for _ in range(n_nodes)]
    for e in range(len(u)):
        lists[int(u[e])].append(e)
        if oneway is None or not int(oneway[e]):
            lists[int(v[e])].append(e)
    off = np.zeros(n_nodes + 1, dtype=np.int64)
    for i, lst in enumerate(lists):
        off[i + 1] = off[i] + len(lst)
    adj = np.array([e for lst in lists for e in lst], dtype=np.int64)
    return off, adj


def parse_pack(doc: dict[str, Any]) -> Pack:
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"unsupported pack schema {doc.get('schema')!r}")
    width, height = int(doc["width"]), int(doc["height"])
    if width <= 0 or height <= 0:
        raise ValueError(f"invalid grid dimensions {width}x{height}")
    n_cells = width * height
    arrays = {name: decode_array(obj) for name, obj in doc["arrays"].items()}
    for req_name in ("rem", "spill", "isok", "slope", "water"):
        if req_name not in arrays or len(arrays[req_name]) != n_cells:
            raise ValueError(f"array {req_name!r} missing or length != {n_cells}")
    g = doc["graph"]
    ga = {name: decode_array(obj) for name, obj in g.items()}
    lon = ga["lon_e6"].astype(np.float64) / 1e6
    lat = ga["lat_e6"].astype(np.float64) / 1e6
    if len(lon) != len(lat):
        raise ValueError("graph lon_e6 / lat_e6 length mismatch")
    n_nodes = len(lon)
    u, v = ga["u"].astype(np.int64), ga["v"].astype(np.int64)
    n_edges = len(u)
    if len(v) != n_edges or len(ga["length_dm"]) != n_edges or len(ga["speed_kmh"]) != n_edges:
        raise ValueError("graph edge array length mismatch")
    if len(ga["bridge"]) != n_edges:
        raise ValueError("graph bridge length mismatch")
    oneway = ga["oneway"].astype(np.int64) if "oneway" in ga else np.zeros(n_edges, dtype=np.int64)
    if len(oneway) != n_edges:
        raise ValueError("graph oneway length mismatch")
    if n_edges > 0 and (
        int(u.min()) < 0 or int(v.min()) < 0 or int(u.max()) >= n_nodes or int(v.max()) >= n_nodes
    ):
        raise ValueError("graph edge endpoint out of bounds")
    length_m = ga["length_dm"].astype(np.float64) / 10.0
    speed_kmh = ga["speed_kmh"].astype(np.int64)
    if n_edges > 0 and (float(length_m.min()) <= 0.0 or int(speed_kmh.min()) <= 0):
        raise ValueError("graph edges must have positive length and speed")
    sample_off = ga["sample_off"].astype(np.int64)
    samples = ga["samples"].astype(np.int64)
    if (
        len(sample_off) != n_edges + 1
        or int(sample_off[0]) != 0
        or int(sample_off[-1]) != len(samples)
    ):
        raise ValueError("graph sample_off CSR bounds mismatch")
    if n_edges > 0 and bool((np.diff(sample_off) < 0).any()):
        raise ValueError("graph sample_off must be non-decreasing")
    if len(samples) > 0 and (int(samples.min()) < 0 or int(samples.max()) >= n_cells):
        raise ValueError("graph sample cell index out of bounds")
    off, adj = build_adjacency(n_nodes, u, v, oneway)
    graph = Graph(
        lon=lon,
        lat=lat,
        u=u,
        v=v,
        length_m=length_m,
        speed_kmh=speed_kmh,
        bridge=ga["bridge"].astype(np.int64),
        oneway=oneway,
        sample_off=sample_off,
        samples=samples,
        adj_off=off,
        adj=adj,
    )
    meta = {k: val for k, val in doc.items() if k not in ("arrays", "graph")}
    return Pack(meta=meta, arrays=arrays, graph=graph)


def load_pack(pack_id: str, directory: Path = PACK_DIR) -> Pack:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", pack_id):
        raise ValueError(f"invalid pack id {pack_id!r}")
    base = directory.resolve()
    path = (base / f"{pack_id}.json").resolve()
    if not path.is_relative_to(base):
        raise ValueError(f"pack path escapes directory: {pack_id!r}")
    return parse_pack(json.loads(path.read_text(encoding="utf-8")))


def available_packs(directory: Path = PACK_DIR) -> list[str]:
    index = directory / "index.json"
    if not index.is_file():
        return []
    return [p["id"] for p in json.loads(index.read_text(encoding="utf-8"))["packs"]]
