"""Download and prepare the Nysa (EMSR756 AOI03) backtest inputs into ignored `data/floodroute/`.

    cd examples/demo-starter
    uv run --locked python -m demo_api.analyses.floodroute.fetch           # download + prepare
    uv run --locked python -m demo_api.analyses.floodroute.fetch --prepare # prepare only

Raw downloads (about 80 MB) stay in `data/floodroute/raw/`; the prepared network with per-edge
flags is `data/floodroute/prepared_<aoi>.json`. Equivalent manual commands:

    curl -o raw/ems_aoi03.zip https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/EMSR756_AOI03_DEL_PRODUCT_v1.zip
    curl -o raw/isok_<aoi>.gml 'https://wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WFS?service=WFS&version=1.1.0&request=GetFeature&typeName=nz-core:HazardArea&bbox=50.42,17.25,50.58,17.55,urn:ogc:def:crs:EPSG::4258'
    curl -o raw/codz_2024.zip https://danepubliczne.imgw.pl/data/dane_pomiarowo_obserwacyjne/dane_hydrologiczne/dobowe/2024/codz_2024.zip
    curl -A floodroute-backtest/0.1 --data-urlencode "data=<OSM_QUERY>" https://overpass-api.de/api/interpreter

ISOK's INSPIRE WFS answers only version 1.1.0 (2.0.0 throws a server error) and only GML with
WKT geometry in lat lon order. Overpass often answers 502/406; the script retries with a named
User-Agent. OSM is today's snapshot, not September 2024.
"""

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from demo_api.analyses.floodroute import geo
from demo_api.analyses.floodroute.model import BREACH, BRIDGE, DAM, Q02, Q1, Q10, TRUTH

DATA = Path("data/floodroute")
RAW = DATA / "raw"
# AOI → (west, south, east, north), IMGW station of the nearest gauge on the main river.
# Both lie inside EMSR756 AOI03 (Sentinel-1 image 2024-09-15 05:01 UTC).
AOIS: dict[str, tuple[tuple[float, float, float, float], str]] = {
    "nysa": ((17.25, 50.42, 17.55, 50.58), "NYSA"),  # Nysa town, Nysa Kłodzka valley
    "krapkowice": ((17.80, 50.33, 17.99, 50.50), "KRAPKOWICE"),  # Odra, Krapkowice–Gogolin
}


def prepared_path(aoi: str) -> Path:
    return DATA / f"prepared_{aoi}.json"


UA = "floodroute-backtest/0.1 (research)"
EMS_ZIP = "https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/EMSR756_AOI03_DEL_PRODUCT_v1.zip"
EMS_LAYER = "EMSR756_AOI03_DEL_PRODUCT_observedEventA_v1.json"
ISOK = (
    "https://wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WFS?service=WFS&version=1.1.0"
    "&request=GetFeature&typeName=nz-core:HazardArea&bbox={s},{w},{n},{e},urn:ogc:def:crs:EPSG::4258"
)
IMGW = "https://danepubliczne.imgw.pl/data/dane_pomiarowo_obserwacyjne/dane_hydrologiczne/dobowe/2024/codz_2024.zip"
OVERPASS = "https://overpass-api.de/api/interpreter"
ROADS = (
    '[out:json][timeout:120];way["highway"~"^(motorway|trunk|primary|secondary|tertiary|'
    'unclassified|residential|living_street)"]({s},{w},{n},{e});out geom;'
)
POIS = (
    '[out:json][timeout:120];nwr["amenity"~"^(hospital|clinic|fire_station|police|townhall|school)$"]'
    "({s},{w},{n},{e});out center;"
)


def _get(url: str, dest: Path, data: bytes | None = None, tries: int = 6) -> None:
    if dest.exists() and dest.stat().st_size > 1000:
        return
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=400) as resp:
                body = resp.read()
            if dest.suffix != ".json" or body[:1] == b"{":
                dest.write_bytes(body)
                return
        except OSError as exc:
            print(f"  {dest.name}: {exc}; retry {attempt + 1}/{tries}", file=sys.stderr)
        time.sleep(5 * 2**attempt)
    raise SystemExit(f"could not fetch {url}")


def download(aoi: str) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    w, s, e, n = AOIS[aoi][0]
    _get(EMS_ZIP, RAW / "ems_aoi03.zip")
    _get(IMGW, RAW / "codz_2024.zip")
    _get(ISOK.format(w=w, s=s, e=e, n=n), RAW / f"isok_{aoi}.gml")
    for name, query in ((f"osm_{aoi}.json", ROADS), (f"poi_{aoi}.json", POIS)):
        body = urllib.parse.urlencode({"data": query.format(w=w, s=s, e=e, n=n)}).encode()
        _get(OVERPASS, RAW / name, data=body)


_FEATURE = re.compile(r"<nz-core:HazardArea .*?</nz-core:HazardArea>", re.DOTALL)
_GEOM = re.compile(r"<nz-core:geometry>(.*?)</nz-core:geometry>", re.DOTALL)
_SCENARIO = re.compile(r"<nz-core:qualitativeLikelihood>([^<]+)<")


def isok_bit(scenario: str) -> int:
    """Classify by the scenario text, not `probabilityOfOccurrence`: the WFS gives the 0.2 % scenario
    as 0.02 and the embankment-failure scenario as 0.01, so the number alone mislabels zones."""
    text = scenario.lower()
    if "budowli pi" in text:
        return DAM
    if "wal" in text or "wał" in text:
        return BREACH
    if "10%" in text:
        return Q10
    if "0,2%" in text:
        return Q02
    if "1%" in text:
        return Q1
    return Q02


def gauge_series(station: str) -> dict[str, int]:
    """Daily water level (cm) for 12–19 Sep 2024 from the IMGW daily archive (hydrological month 11)."""
    with zipfile.ZipFile(RAW / "codz_2024.zip") as zf:
        text = zf.read("codz_2024.csv").decode("cp1250")
    out: dict[str, int] = {}
    for line in text.splitlines():
        f = line.replace('"', "").split(",")
        if len(f) > 6 and f[1] == station and f[4] == "11" and 12 <= int(f[5]) <= 19:
            out[f"2024-09-{int(f[5]):02d}"] = int(f[6])
    return out


def prepare(aoi: str) -> dict:
    bbox, station = AOIS[aoi]
    w, s, e, n = bbox
    grid = geo.Grid(w, s, e, n)
    masks = {bit: geo.Mask(grid) for bit in (TRUTH, Q10, Q1, Q02)}
    with zipfile.ZipFile(RAW / "ems_aoi03.zip") as zf:
        ems = json.loads(zf.read(EMS_LAYER))
    for feat in ems["features"]:
        masks[TRUTH].burn(geo.geojson_rings(feat["geometry"]))
    gml = (RAW / f"isok_{aoi}.gml").read_text(encoding="utf-8")
    zones = 0
    for feat in _FEATURE.findall(gml):
        geom, scenario = _GEOM.search(feat), _SCENARIO.search(feat)
        if geom:
            bit = isok_bit(scenario.group(1) if scenario else "")
            masks.setdefault(bit, geo.Mask(grid)).burn(geo.wkt_rings_latlon(geom.group(1)))
            zones += 1
    ways = [
        el
        for el in json.loads((RAW / f"osm_{aoi}.json").read_text())["elements"]
        if el["type"] == "way"
    ]
    net = geo.build_network(ways, grid)
    bridges = {n for w in ways if w.get("tags", {}).get("bridge", "no") != "no" for n in w["nodes"]}
    edges = []
    for edge in net.edges:
        a, b = net.nodes[edge.u], net.nodes[edge.v]
        flags = BRIDGE if edge.u in bridges and edge.v in bridges else 0
        for bit, mask in masks.items():
            if mask.touches(a, b):
                flags |= bit
        # Nested zones: Q10 ⊂ Q1 ⊂ Q0.2 by definition; keep the bits cumulative.
        if flags & Q10:
            flags |= Q1
        if flags & Q1:
            flags |= Q02
        edges.append([edge.u, edge.v, round(edge.length_m, 1), edge.segment, flags])
    pois = []
    for el in json.loads((RAW / f"poi_{aoi}.json").read_text())["elements"]:
        lon, lat = (
            (el["lon"], el["lat"]) if "lon" in el else (el["center"]["lon"], el["center"]["lat"])
        )
        node = min(net.nodes, key=lambda k: grid.metres(net.nodes[k], (lon, lat)))
        pois.append(
            {"kind": el["tags"]["amenity"], "name": el["tags"].get("name", ""), "node": node}
        )
    return {
        "aoi": f"{aoi} (EMSR756 AOI03), bbox " + ",".join(map(str, bbox)),
        "image_time": "2024-09-15T05:01Z (Sentinel-1, EMS delineation product)",
        "ems_polygons": len(ems["features"]),
        "isok_features": zones,
        "edges": edges,
        "pois": pois,
        "gauge": {"station": station, "daily_cm": gauge_series(station)},
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prepare", action="store_true", help="skip downloads, only prepare")
    args = parser.parse_args(argv)
    for aoi in AOIS:
        if not args.prepare:
            download(aoi)
        prepared = prepare(aoi)
        prepared_path(aoi).write_text(json.dumps(prepared, separators=(",", ":")))
        print(
            f"wrote {prepared_path(aoi)}: {len(prepared['edges'])} edges, {len(prepared['pois'])} POIs"
        )


if __name__ == "__main__":
    main()
