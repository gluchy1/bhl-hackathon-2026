"""Download raw inputs for every RegionPack into the ignored `solution/data/raw/`.

    cd solution && uv run --group pipeline python -m data_pipeline.fetch [--region nysa-2024]

All sources are keyless. Rasters (Copernicus DEM, GFM) are not downloaded whole: `build.py` reads
only the needed window of each cloud-optimised GeoTIFF over HTTP range requests.

Quirks (verified 2026-12-05):
- ISOK INSPIRE WFS answers only version 1.1.0 and GML with lat lon WKT; 2.0.0 throws a server error.
- Overpass often answers 502/429; we retry with a named User-Agent and exponential backoff.
- The IMGW daily archive is cp1250 CSV in hydrological years (September = month 11).
- python.org builds on macOS ship without CA certificates; we fall back to certifi when present.
"""

import argparse
import importlib
import json
import ssl
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from data_pipeline.regions import REGIONS, Region

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
UA = "offline-flood-engine-sdk/0.1 (hackathon research build)"

EMS_ZIP = "https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/EMSR756_AOI03_DEL_PRODUCT_v1.zip"
IMGW_DAILY = "https://danepubliczne.imgw.pl/data/dane_pomiarowo_obserwacyjne/dane_hydrologiczne/dobowe/2024/codz_2024.zip"
IMGW_LIVE = "https://danepubliczne.imgw.pl/api/data/hydro"
ISOK_WFS = (
    "https://wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WFS?service=WFS&version=1.1.0"
    "&request=GetFeature&typeName=nz-core:HazardArea&bbox={s},{w},{n},{e},urn:ogc:def:crs:EPSG::4258"
)
OVERPASS = "https://overpass-api.de/api/interpreter"
GFM_STAC = (
    "https://stac.eodc.eu/api/v1/collections/GFM/items?bbox={w},{s},{e},{n}"
    "&datetime=2024-09-15T04:55:00Z/2024-09-15T05:10:00Z&limit=50"
)
EGMS_MIRROR = "https://data.source.coop/youssef-harby/egms-copernicus/"

WAYS_QUERY = (
    "[out:json][timeout:180];("
    'way["highway"~"^(motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|'
    'secondary_link|tertiary|tertiary_link|unclassified|residential|living_street)$"]({s},{w},{n},{e});'
    'way["waterway"~"^(river|canal)$"]({s},{w},{n},{e});'
    'way["man_made"="dyke"]({s},{w},{n},{e});'
    'way["embankment"="yes"]["highway"!~"."]({s},{w},{n},{e});'
    ");out geom;"
)
POIS_QUERY = (
    '[out:json][timeout:120];nwr["amenity"~"^(hospital|clinic|fire_station|police|townhall|school|fuel)$"]'
    "({s},{w},{n},{e});out center;"
)


def ssl_context() -> ssl.SSLContext:
    try:
        certifi = importlib.import_module("certifi")
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _valid_payload(dest: Path, body: bytes) -> bool:
    if len(body) < 16:
        return False
    suf = dest.suffix.lower()
    if suf == ".json":
        try:
            json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return False
        return True
    if suf == ".zip":
        return body[:2] == b"PK"
    if suf in (".gml", ".xml"):
        head = body[:512].lstrip().lower()
        return head.startswith(b"<") and not head.startswith((b"<!doctype html", b"<html"))
    return True


def get(url: str, dest: Path, data: bytes | None = None, tries: int = 6) -> Path:
    """Download once into `dest` (cached), validating payloads and writing atomically."""
    if dest.exists() and _valid_payload(dest, dest.read_bytes()):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=400, context=ssl_context()) as resp:
                status = getattr(resp, "status", 200)
                body = resp.read()
            if status == 200 and _valid_payload(dest, body):
                tmp = dest.with_suffix(dest.suffix + ".tmp")
                tmp.write_bytes(body)
                tmp.replace(dest)
                return dest
            print(
                f"  {dest.name}: invalid payload (HTTP {status}, {len(body)} B); retry {attempt + 1}/{tries}",
                file=sys.stderr,
            )
        except OSError as exc:
            print(f"  {dest.name}: {exc}; retry {attempt + 1}/{tries}", file=sys.stderr)
        time.sleep(5 * 2**attempt)
    raise SystemExit(f"could not fetch {url}")


def overpass(query: str, dest: Path) -> Path:
    return get(OVERPASS, dest, data=urllib.parse.urlencode({"data": query}).encode())


def probe_egms(dest: Path) -> dict[str, Any]:
    """Record whether the open EGMS Parquet mirror covers Poland (it is a public S3 listing)."""
    try:
        listing = get(EGMS_MIRROR, dest.with_suffix(".xml")).read_text(encoding="utf-8")
    except SystemExit:
        result: dict[str, Any] = {"reachable": False, "countries": [], "covers_pl": False}
    else:
        keys = [part.split("</Key>")[0] for part in listing.split("<Key>")[1:]]
        countries = sorted(
            {k.split("/")[3] for k in keys if k.count("/") >= 4 and "/parquet/" in k}
        )
        result = {"reachable": True, "countries": countries, "covers_pl": "PL" in countries}
    result["checked"] = time.strftime("%Y-%m-%d")
    result["source"] = EGMS_MIRROR
    dest.write_text(json.dumps(result, indent=1))
    return result


def fetch_region(region: Region) -> None:
    w, s, e, n = region.bbox
    out = RAW / region.id
    print(f"[{region.id}] ISOK WFS")
    get(ISOK_WFS.format(w=w, s=s, e=e, n=n), out / "isok.gml")
    print(f"[{region.id}] Overpass ways")
    overpass(WAYS_QUERY.format(w=w, s=s, e=e, n=n), out / "osm_ways.json")
    print(f"[{region.id}] Overpass POIs")
    overpass(POIS_QUERY.format(w=w, s=s, e=e, n=n), out / "osm_pois.json")
    if region.gfm_tiles:
        print(f"[{region.id}] GFM STAC")
        get(GFM_STAC.format(w=w, s=s, e=e, n=n), out / "gfm_items.json")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--region", choices=sorted(REGIONS), action="append")
    args = ap.parse_args(argv)
    get(EMS_ZIP, RAW / "ems_aoi03.zip")
    get(IMGW_DAILY, RAW / "codz_2024.zip")
    get(IMGW_LIVE, RAW / "imgw_hydro_live.json")
    print("EGMS mirror:", probe_egms(RAW / "egms_probe.json"))
    for rid in args.region or sorted(REGIONS):
        fetch_region(REGIONS[rid])


if __name__ == "__main__":
    main()
