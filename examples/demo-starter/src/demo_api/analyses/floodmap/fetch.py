"""Fetch and prepare the floodmap backtest inputs (Nysa, EMSR756 AOI03) into ignored `data/floodmap/`.

    cd examples/demo-starter
    uv run --locked --with rasterio python -m demo_api.analyses.floodmap.fetch \\
        --s1-before VV_20240903.tif --s1-after VV_20240915.tif [--prior-mask MASK.tif]

`--with rasterio` adds rasterio to a throw-away overlay environment: the lockfile and the
project's dependencies stay untouched, and the backtest itself is pure stdlib.

What it does (about 60 MB of downloads, cached in `data/floodmap/raw/`):

1. **Sentinel-1 VV backscatter (dB)** for the two descending passes of relative orbit 124,
   2024-09-03 05:01 UTC (before) and 2024-09-15 05:01 UTC (after), ortho-rectified at 20 m on a
   UTM 33N grid over bbox (17.25, 50.42, 17.55, 50.58). These need a CDSE account: request them
   from the Sentinel Hub Process API (`https://sh.dataspace.copernicus.eu/api/v1/process`,
   collection `sentinel-1-grd`, `backCoeff: SIGMA0_ELLIPSOID`, `orthorectify: true`, output
   `10*log10(VV)` as FLOAT32 GeoTIFF) and pass the files with `--s1-before/--s1-after`. In the
   recorded run they came from an independent prior run of the same method. The grid of
   `--s1-after` defines the backtest grid.
2. **Copernicus EMS EMSR756 AOI03 delineation** (`observedEventA`, `areaOfInterestA`) from
   `https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/EMSR756_AOI03_DEL_PRODUCT_v1.zip`
   and the activation record (release times) from
   `https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=EMSR756`.
3. **GFM** (Copernicus Global Flood Monitoring) ensemble flood extent, exclusion mask and reference
   water mask for every 2024-09-15 05:0x scene over the bbox, found through the EODC STAC API
   (`https://stac.eodc.eu/api/v1/collections/GFM/items`), and their `processing:datetime`.
4. **CDSE catalogue** publication time of the Sentinel-1 GRD scenes (OData, no account needed).

Outputs in `data/floodmap/nysa/`: `grid.json` (size, transform, CRS), `vv_before.f32`,
`vv_after.f32` (little-endian float32, NaN = no data), `ems.u8`, `ems_aoi.u8`, `gfm.u8`,
`gfm_exclusion.u8`, `gfm_refwater.u8`, optional `prior.u8` (uint8, 255 = no data) and
`latency.json`.
"""

import argparse
import importlib
import json
import ssl
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

DATA = Path("data/floodmap")
RAW = DATA / "raw"
OUT = DATA / "nysa"
BBOX = (17.25, 50.42, 17.55, 50.58)
AFTER_DAY = "2024-09-15"
UA = "floodmap-backtest/0.1 (research)"
EMS_ZIP = "https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/EMSR756_AOI03_DEL_PRODUCT_v1.zip"
EMS_API = "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=EMSR756"
GFM_STAC = (
    "https://stac.eodc.eu/api/v1/collections/GFM/items?bbox={w},{s},{e},{n}"
    "&datetime=2024-09-15T04:55:00Z/2024-09-15T05:10:00Z&limit=50"
)
CDSE_ODATA = (
    "https://catalogue.dataspace.copernicus.eu/odata/v1/Products?$filter="
    + urllib.parse.quote(
        "Collection/Name eq 'SENTINEL-1' and contains(Name,'IW_GRDH') and not contains(Name,'_COG')"
        " and ContentDate/Start gt 2024-09-15T05:00:00.000Z and ContentDate/Start lt 2024-09-15T05:03:00.000Z"
    )
    + "&$top=20"
)
GFM_ASSETS = {
    "gfm": "ensemble_flood_extent",
    "gfm_exclusion": "exclusion_mask",
    "gfm_refwater": "reference_water_mask",
}


def _ssl_context() -> ssl.SSLContext:
    try:  # python.org builds on macOS ship without system CAs; rasterio pulls in certifi
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _get(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300, context=_ssl_context()) as resp:
        dest.write_bytes(resp.read())
    return dest


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--s1-before", type=Path, required=True)
    ap.add_argument("--s1-after", type=Path, required=True)
    ap.add_argument(
        "--prior-mask", type=Path, help="optional comparison mask (uint8, 1 = new water)"
    )
    args = ap.parse_args(argv)
    try:
        # Optional, not a project dependency: loaded dynamically so type checks need no stubs.
        np = importlib.import_module("numpy")
        rasterio = importlib.import_module("rasterio")
        rasterize = importlib.import_module("rasterio.features").rasterize
        warp = importlib.import_module("rasterio.warp")
        Resampling, reproject, transform_geom = warp.Resampling, warp.reproject, warp.transform_geom
    except ImportError:
        sys.exit(
            "fetch needs rasterio: uv run --locked --with rasterio python -m demo_api.analyses.floodmap.fetch ..."
        )

    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with rasterio.open(args.s1_after) as ref:
        crs, transform, shape = ref.crs, ref.transform, ref.shape
        after = ref.read(1).astype("<f4")
    with rasterio.open(args.s1_before) as src:
        before = np.full(shape, np.nan, dtype="<f4")
        reproject(
            src.read(1),
            before,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=transform,
            dst_crs=crs,
            resampling=Resampling.nearest,
        )
    (OUT / "vv_before.f32").write_bytes(before.tobytes())
    (OUT / "vv_after.f32").write_bytes(after.tobytes())
    (OUT / "grid.json").write_text(
        json.dumps(
            {
                "width": shape[1],
                "height": shape[0],
                "crs": str(crs),
                "transform": list(transform)[:6],
                "bbox": BBOX,
            }
        )
    )

    def burn(features: list[dict], name: str) -> None:
        geoms = [
            transform_geom("EPSG:4326", crs, f["geometry"]) for f in features if f.get("geometry")
        ]
        arr = rasterize(
            geoms, out_shape=shape, transform=transform, fill=0, default_value=1, dtype="uint8"
        )
        (OUT / f"{name}.u8").write_bytes(arr.tobytes())

    with zipfile.ZipFile(_get(EMS_ZIP, RAW / "ems_aoi03.zip")) as zf:
        for layer, name in (("observedEventA", "ems"), ("areaOfInterestA", "ems_aoi")):
            member = next(m for m in zf.namelist() if m.endswith(f"_{layer}_v1.json"))
            burn(json.loads(zf.read(member))["features"], name)
    ems = json.loads(_get(EMS_API, RAW / "ems_activation.json").read_text())["results"][0]
    product = next(
        p
        for a in ems["aois"]
        if a["number"] == 3
        for p in a["products"]
        if p["type"] == "DEL" and not p["monitoring"]
    )

    w, s, e, n = BBOX
    items = json.loads(
        _get(GFM_STAC.format(w=w, s=s, e=e, n=n), RAW / "gfm_items.json").read_text()
    )["features"]
    items = [it for it in items if it["properties"]["datetime"].startswith(AFTER_DAY)]
    for name, asset in GFM_ASSETS.items():
        merged = np.full(shape, 255, dtype="uint8")
        for it in items:
            href = it["assets"][asset]["href"]
            path = _get(
                href,
                RAW / Path(urllib.parse.urlparse(href).path).name.replace(".tif", f"_{asset}.tif"),
            )
            with rasterio.open(path) as src:
                part = np.full(shape, 255, dtype="uint8")
                reproject(
                    rasterio.band(src, 1),
                    part,
                    dst_transform=transform,
                    dst_crs=crs,
                    dst_nodata=255,
                    resampling=Resampling.nearest,
                )
            take = (part != 255) & ((merged == 255) | (part == 1))
            merged[take] = part[take]
        (OUT / f"{name}.u8").write_bytes(merged.tobytes())

    if args.prior_mask:
        with rasterio.open(args.prior_mask) as src:
            prior = np.full(shape, 255, dtype="uint8")
            reproject(
                rasterio.band(src, 1),
                prior,
                dst_transform=transform,
                dst_crs=crs,
                dst_nodata=255,
                resampling=Resampling.nearest,
            )
        (OUT / "prior.u8").write_bytes(prior.tobytes())

    grd = json.loads(_get(CDSE_ODATA, RAW / "cdse_grd.json").read_text())["value"]
    latency = {
        "acquisition": product["images"][0]["acquisitionTime"] + "Z",
        "ems_expected": product["expectedDelivery"] + "Z",
        "ems_delivered": product["version"]["deliveryTime"][:19] + "Z",
        "ems_activation": ems["activationTime"] + "Z",
        "gfm_processed": sorted(it["properties"]["processing:datetime"][:19] + "Z" for it in items),
        "grd_published": sorted(p["PublicationDate"][:19] + "Z" for p in grd),
    }
    (OUT / "latency.json").write_text(json.dumps(latency, indent=1))
    print(
        f"prepared {OUT} ({shape[1]}x{shape[0]} px), {len(items)} GFM scenes, {len(grd)} GRD scenes"
    )


if __name__ == "__main__":
    main()
