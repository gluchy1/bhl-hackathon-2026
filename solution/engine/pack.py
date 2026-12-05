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
ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "demo-data" / "packs"


def encode_array(arr: np.ndarray, dtype: str) -> dict[str, str]:
    raw = np.ascontiguousarray(arr, dtype=DTYPES[dtype]).tobytes()
    return {"dtype": dtype, "data": base64.b64encode(zlib.compress(raw, 9)).decode("ascii")}


def decode_array(obj: dict[str, str]) -> np.ndarray:
    raw = zlib.decompress(base64.b64decode(obj["data"]))
    return np.frombuffer(raw, dtype=DTYPES[obj["dtype"]]).copy()


@dataclass
class Graph:
    lon: np.ndarray  # float64 degrees per node
    lat: np.ndarray
    u: np.ndarray  # int edge endpoints
    v: np.ndarray
    length_m: np.ndarray  # float64
    speed_kmh: np.ndarray  # int
    bridge: np.ndarray  # 0/1
    sample_off: np.ndarray  # CSR offsets into `samples` (len = edges + 1)
    samples: np.ndarray  # cell indices along each edge
    adj_off: np.ndarray  # CSR adjacency: node -> edge ids (sorted by edge id)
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


def build_adjacency(n_nodes: int, u: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lists: list[list[int]] = [[] for _ in range(n_nodes)]
    for e in range(len(u)):
        lists[int(u[e])].append(e)
        lists[int(v[e])].append(e)
    off = np.zeros(n_nodes + 1, dtype=np.int64)
    for i, lst in enumerate(lists):
        off[i + 1] = off[i] + len(lst)
    adj = np.array([e for lst in lists for e in lst], dtype=np.int64)
    return off, adj


def parse_pack(doc: dict[str, Any]) -> Pack:
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"unsupported pack schema {doc.get('schema')!r}")
    arrays = {name: decode_array(obj) for name, obj in doc["arrays"].items()}
    g = doc["graph"]
    ga = {name: decode_array(obj) for name, obj in g.items()}
    lon = ga["lon_e6"].astype(np.float64) / 1e6
    lat = ga["lat_e6"].astype(np.float64) / 1e6
    u, v = ga["u"].astype(np.int64), ga["v"].astype(np.int64)
    off, adj = build_adjacency(len(lon), u, v)
    graph = Graph(
        lon=lon,
        lat=lat,
        u=u,
        v=v,
        length_m=ga["length_dm"].astype(np.float64) / 10.0,
        speed_kmh=ga["speed_kmh"].astype(np.int64),
        bridge=ga["bridge"].astype(np.int64),
        sample_off=ga["sample_off"].astype(np.int64),
        samples=ga["samples"].astype(np.int64),
        adj_off=off,
        adj=adj,
    )
    meta = {k: val for k, val in doc.items() if k not in ("arrays", "graph")}
    return Pack(meta=meta, arrays=arrays, graph=graph)


def load_pack(pack_id: str, directory: Path = PACK_DIR) -> Pack:
    return parse_pack(json.loads((directory / f"{pack_id}.json").read_text(encoding="utf-8")))


def available_packs(directory: Path = PACK_DIR) -> list[str]:
    index = directory / "index.json"
    if not index.is_file():
        return []
    return [p["id"] for p in json.loads(index.read_text(encoding="utf-8"))["packs"]]
