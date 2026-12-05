"""Backtest: own Sentinel-1 change-detection flood map vs Copernicus EMS and GFM (Nysa, 15 Sep 2024).

Run: `uv run --locked python -m demo_api.analyses.floodmap.backtest`
(prepare data first: see `demo_api.analyses.floodmap.fetch`; without it the backtest prints
SKIPPED and the fetch command.)

(A package with `__main__.py`, like handoff, because this test thread may not edit the shared
`backtest_all.SUITES`.)

REAL DATA, one scene. Area: bbox 17.25-17.55 E, 50.42-50.58 N (Nysa town and the Nysa Klodzka
valley), clipped to the EMSR756 AOI03 area of interest. Image: Sentinel-1A, 2024-09-15 05:01 UTC,
before image 2024-09-03 05:01 UTC (same orbit 124). Reference: the EMS delineation
`observedEventA`, which EMS analysts drew *from the same Sentinel-1 image*: it is an expert
product, not independent ground truth, and shares SAR's blind spots (water under buildings/trees).

Methods:
- CANDIDATE `change`: our stdlib rule (VV after < -18 dB, before >= -18 dB, drop > 3 dB, sieve 3 px).
- BASELINE `gfm`: Copernicus GFM ensemble flood extent (free, automatic, what an analyst can
  download today).
- BASELINE `after_only`: the simplest alternative, VV after < -18 dB (no before image).
- INFO `post-hoc -15 dB`: added after the first run, to see whether the threshold explains the
  misses; never counted for the gate.
- INFO `prior`: an independent prior run of the same method (reproducibility check only).
- Today's practice is to wait for the EMS map: its latency is reported, its accuracy is 1 by
  construction.

PRE-REGISTERED GO/NO-GO (written before the first run; Go needs G1, G2 and G3):
- G1 accuracy: candidate IoU vs EMS >= 0.50 AND false-dry rate (EMS-flooded px mapped dry) <= 30 %.
- G2 not worse than the free product: candidate IoU >= GFM IoU - 0.05 AND false-dry <= GFM + 5 pp.
- G3 latency: earliest possible candidate product time (CDSE GRD publication + 15 min processing,
  an assumption) at least 60 min earlier than GFM `processing:datetime` for the same scene.
- G4 (add-on fit, not part of Go): the packed AOI mask is <= 2,953 bytes (one QR code v40, binary),
  so a map could ride inside an offline Handoff transfer.
"""

import json
import math
import sys
from array import array
from datetime import datetime
from pathlib import Path

from demo_api.analyses.floodmap.mechanism import (
    NODATA,
    Score,
    after_only_mask,
    change_mask,
    pack,
    score,
)

DATA = Path("data/floodmap/nysa")
FETCH = (
    "uv run --locked --with rasterio python -m demo_api.analyses.floodmap.fetch "
    "--s1-before VV_20240903.tif --s1-after VV_20240915.tif"
)
PROCESSING_MIN = 15  # assumption: Process API request + thresholding for a 20 x 18 km box
QR_V40_BYTES = 2953


def _u8(name: str) -> bytearray | None:
    p = DATA / f"{name}.u8"
    return bytearray(p.read_bytes()) if p.exists() else None


def _f32(name: str) -> array:
    a = array("f")
    a.frombytes((DATA / f"{name}.f32").read_bytes())
    if sys.byteorder != "little":
        a.byteswap()
    return a


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s)


def _h(a: str, b: str) -> float:
    return (_t(b) - _t(a)).total_seconds() / 3600


def _row(name: str, s: Score, px_km2: float) -> str:
    return (
        f"| {name} | {s.iou:.2f} | {s.false_dry:.0%} | {s.false_wet:.0%} | "
        f"{(s.tp + s.fp) * px_km2:.2f} | {(s.tp + s.fn) * px_km2:.2f} |"
    )


def run() -> dict | None:
    if not (DATA / "grid.json").exists():
        print(f"SKIPPED: no data in {DATA}. Prepare it with:\n  {FETCH}")
        return None
    grid = json.loads((DATA / "grid.json").read_text())
    w, h = grid["width"], grid["height"]
    px_km2 = abs(grid["transform"][0] * grid["transform"][4]) / 1e6
    before, after = _f32("vv_before"), _f32("vv_after")
    ems, aoi, gfm = _u8("ems"), _u8("ems_aoi"), _u8("gfm")
    excl, refw, prior = _u8("gfm_exclusion"), _u8("gfm_refwater"), _u8("prior")
    assert ems is not None and aoi is not None and gfm is not None
    # Valid = inside the EMS AOI, both S1 dates have data, not permanent (GFM reference) water.
    valid = bytearray(
        1
        if aoi[i]
        and not math.isnan(before[i])
        and not math.isnan(after[i])
        and not (refw and refw[i] == 1)
        else 0
        for i in range(w * h)
    )
    gfm = bytearray(
        v if v in (0, 1) else 0 for v in gfm
    )  # GFM no-data over a valid S1 px = not flagged
    maps = {
        "change (candidate)": change_mask(before, after, w, h),
        "GFM ensemble (free)": gfm,
        "after-only threshold": after_only_mask(after, w, h),
    }
    # INFO, chosen AFTER the first run (does not count for the gate): looser water threshold.
    maps["post-hoc: water < -15 dB (info)"] = change_mask(before, after, w, h, water_db=-15.0)
    if prior is not None:
        maps["prior run, same method (info)"] = bytearray(v if v != NODATA else 0 for v in prior)
    scores = {k: score(m, ems, valid) for k, m in maps.items()}

    print(
        f"AOI: {w}x{h} px at 20 m, valid {sum(valid) * px_km2:.0f} km2, EMS flooded {scores['change (candidate)'].tp * px_km2 + scores['change (candidate)'].fn * px_km2:.2f} km2\n"
    )
    print("| Method | IoU vs EMS | false-dry | false-wet | mapped km2 | EMS km2 |")
    print("|---|---|---|---|---|---|")
    for k, s in scores.items():
        print(_row(k, s, px_km2))

    # Failure modes: where are the candidate's misses? GFM's exclusion mask flags pixels where SAR
    # cannot see water (radar shadow/layover, urban, dense vegetation, permanently low backscatter).
    cand = maps["change (candidate)"]
    miss = [i for i in range(w * h) if valid[i] and ems[i] == 1 and cand[i] == 0]
    in_excl = sum(1 for i in miss if excl and excl[i] == 1)
    dark_before = sum(1 for i in miss if before[i] < -18.0)
    weak_drop = sum(1 for i in miss if before[i] >= -18.0 and after[i] >= -18.0)
    print(
        f"\nCandidate misses: {len(miss)} px; in GFM exclusion mask {in_excl}; already dark before {dark_before}; VV after >= -18 dB (shallow, vegetated or urban water, or EMS polygon generalisation) {weak_drop}"
    )

    lat = json.loads((DATA / "latency.json").read_text())
    acq = lat["acquisition"]
    own = _h(acq, lat["grd_published"][0]) + PROCESSING_MIN / 60
    gfm_h = _h(acq, lat["gfm_processed"][0])
    ems_h = _h(acq, lat["ems_delivered"])
    print("\n| Product | ready (UTC) | hours after image |")
    print("|---|---|---|")
    print(
        f"| GRD on CDSE (input) | {lat['grd_published'][0]} | {_h(acq, lat['grd_published'][0]):.1f} |"
    )
    print(f"| own change map (est. +{PROCESSING_MIN} min) | - | {own:.1f} |")
    print(f"| GFM processed | {lat['gfm_processed'][0]} | {gfm_h:.1f} |")
    print(f"| EMS expected | {lat['ems_expected']} | {_h(acq, lat['ems_expected']):.1f} |")
    print(f"| EMS delivered | {lat['ems_delivered']} | {ems_h:.1f} |")

    blob = pack(cand, w, h)
    print(f"\nPacked candidate mask: {len(blob)} bytes (QR v40 holds {QR_V40_BYTES})")

    c, g = scores["change (candidate)"], scores["GFM ensemble (free)"]
    gates = {
        "G1 accuracy": c.iou >= 0.50 and c.false_dry <= 0.30,
        "G2 vs GFM": c.iou >= g.iou - 0.05 and c.false_dry <= g.false_dry + 0.05,
        "G3 latency": gfm_h - own >= 1.0,
        "G4 fits one QR (info)": len(blob) <= QR_V40_BYTES,
    }
    print("\nGate: " + ", ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in gates.items()))
    go = gates["G1 accuracy"] and gates["G2 vs GFM"] and gates["G3 latency"]
    print(f"Verdict from gate: {'GO' if go else 'NO-GO'}")
    return {"scores": scores, "gates": gates, "go": go, "bytes": len(blob)}


def main(argv: list[str] | None = None) -> None:
    del argv
    run()
