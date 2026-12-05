"""Download the public inputs for the coverage backtest into gitignored `data/coverage/`.

Run (from examples/demo-starter): `uv run --locked python -m demo_api.analyses.coverage.fetch`

Sources (raw files are never committed):
- DEM: AWS Open Data "Terrain Tiles" (Mapzen Terrarium PNG, z12 ~ 25 m at 50 N), public, no key.
  https://registry.opendata.aws/terrain-tiles/ ; attribution per
  https://github.com/tilezen/joerd/blob/master/docs/attribution.md (SRTM/EU-DEM/GMTED, public
  domain + EU-DEM terms). A stand-in for Copernicus GLO-30 (same ~30 m class) because GLO-30
  COGs need a TIFF/DEFLATE-predictor decoder and this spike adds no dependencies.
- Sites: OpenStreetMap via Overpass API, `amenity=townhall|fire_station|hospital` inside
  powiat kłodzki (ODbL 1.0, (c) OpenStreetMap contributors).
"""

import json
import math
import os
import ssl
import struct
import sys
import urllib.parse
import urllib.request
import zlib
from array import array
from pathlib import Path

DATA = Path("data/coverage")
BBOX = (50.15, 16.25, 50.65, 17.00)  # south, west, north, east (powiat kłodzki core)
ZOOM = 12
TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
OVERPASS = "https://overpass-api.de/api/interpreter"
SITES_QUERY = """[out:json][timeout:60];
area["boundary"="administrative"]["name"="powiat kłodzki"]->.p;
(nwr["amenity"~"^(townhall|fire_station|hospital)$"](area.p););
out center tags;"""
# Some Python builds (python.org macOS) ship without a CA bundle; fall back to the OS one.
_CAFILE = "/etc/ssl/cert.pem"
CTX = ssl.create_default_context(
    cafile=_CAFILE if os.path.exists(_CAFILE) and "SSL_CERT_FILE" not in os.environ else None
)
UA = {"User-Agent": "bhl-idea-test/0.1 (offline backtest)"}


def _tile_xy(lat: float, lon: float, z: int) -> tuple[int, int]:
    n = 2**z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def decode_png_rgb(data: bytes) -> tuple[int, int, bytes]:
    """Minimal PNG decoder for 8-bit RGB/RGBA non-interlaced images (all Terrarium tiles)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat = 8, b""
    width = height = bpp = 0
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind = data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            width, height, depth, color = struct.unpack(">IIBB", body[:10])
            assert depth == 8 and color in (2, 6) and body[12] == 0
            bpp = 3 if color == 2 else 4
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    raw = zlib.decompress(idat)
    stride = width * bpp
    out = bytearray(height * stride)
    prev = bytearray(stride)
    for r in range(height):
        f = raw[r * (stride + 1)]
        line = bytearray(raw[r * (stride + 1) + 1 : (r + 1) * (stride + 1)])
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 255
        out[r * stride : (r + 1) * stride] = line
        prev = line
    if bpp == 4:
        rgb = bytearray()
        for i in range(0, len(out), 4):
            rgb += out[i : i + 3]
        out = rgb
    return width, height, bytes(out)


def fetch_dem() -> None:
    """Mosaic Terrarium tiles and resample to a regular lat/lon grid (nearest Mercator pixel)."""
    s, w, n, e = BBOX
    x0, y0 = _tile_xy(n, w, ZOOM)
    x1, y1 = _tile_xy(s, e, ZOOM)
    tiles: dict[tuple[int, int], bytes] = {}
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            url = TILE_URL.format(z=ZOOM, x=x, y=y)
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60, context=CTX) as r:
                tiles[(x, y)] = decode_png_rgb(r.read())[2]
            print(f"tile {x},{y}", file=sys.stderr)
    dlat = dlon = 1 / 4000  # ~28 m N-S, ~18 m E-W
    nrows = int((n - s) / dlat) + 1
    ncols = int((e - w) / dlon) + 1
    z = array("f", bytes(4 * nrows * ncols))
    scale = 2**ZOOM * 256
    for r in range(nrows):
        lat = n - r * dlat
        py = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * scale)
        for c in range(ncols):
            px = int((w + c * dlon + 180) / 360 * scale)
            t = tiles[(px // 256, py // 256)]
            i = 3 * ((py % 256) * 256 + px % 256)
            z[r * ncols + c] = t[i] * 256 + t[i + 1] + t[i + 2] / 256 - 32768
    DATA.mkdir(parents=True, exist_ok=True)
    meta = {"lat0": n, "lon0": w, "dlat": dlat, "dlon": dlon, "nrows": nrows, "ncols": ncols}
    (DATA / "dem.json").write_text(json.dumps(meta))
    (DATA / "dem.f32").write_bytes(z.tobytes())


def fetch_sites() -> None:
    body = urllib.parse.urlencode({"data": SITES_QUERY}).encode()
    req = urllib.request.Request(OVERPASS, data=body, headers=UA)
    with urllib.request.urlopen(req, timeout=120, context=CTX) as r:
        elements = json.load(r)["elements"]
    sites = []
    for el in elements:
        lat = el.get("lat", el.get("center", {}).get("lat"))
        lon = el.get("lon", el.get("center", {}).get("lon"))
        tags = el.get("tags", {})
        if lat is None or lon is None:
            continue
        sites.append(
            {
                "id": f"{el['type']}/{el['id']}",
                "kind": tags.get("amenity"),
                "name": tags.get("name", ""),
                "lat": lat,
                "lon": lon,
            }
        )
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "sites.json").write_text(json.dumps(sorted(sites, key=lambda x: x["id"]), indent=1))


if __name__ == "__main__":
    fetch_sites()
    fetch_dem()
    print(f"wrote {DATA}/sites.json, dem.json, dem.f32")
