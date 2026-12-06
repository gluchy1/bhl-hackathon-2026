"""Turn base packs (`data/build/`) into shipped RegionPacks (`demo-data/packs/`).

    cd solution && uv run python -m engine.finalize

Each historical pack ships the model fitted on the OTHER region (out-of-fold, so the demo never
shows in-sample skill); the zero-shot pack ships the mean of both fold models. Adds input
scenarios and 3 preset fleet corridors chosen where naive routing meets predicted water.
"""

from __future__ import annotations

import json
import random
from dataclasses import replace
from pathlib import Path
from typing import Any

from engine.calibrate import average, fit, regimes
from engine.flood import FloodInput, Model, Terrain, predict_field
from engine.pack import PACK_DIR, parse_pack
from engine.router import RouteRequest, compare_with_naive, haversine, snap

BUILD = Path(__file__).resolve().parents[1] / "data" / "build"

SCENARIO_LABELS = {
    "asof_trend": "14.09 mean + 13→14 trend, age 19 h (leak-free)",
    "asof_strict": "14.09 mean only, age 19 h (leak-free)",
    "proxy_live": "Interpolated stage at 05:01 UTC (proxy for a live feed)",
    "sameday": "15.09 daily mean (uses later data)",
}


def scenario_json(inp: FloodInput) -> dict[str, Any]:
    return {
        "stage_cm": inp.stage_cm,
        "rate_cm_h": round(inp.rate_cm_h, 4),
        "data_age_h": inp.data_age_h,
        "horizon_h": inp.horizon_h,
        "levee_breach": inp.levee_breach,
    }


def presets(pack: Any, model: Model, inp: FloodInput, n: int = 3) -> list[dict[str, Any]]:
    terrain = Terrain(pack)
    pois = [p for p in pack.meta["pois"] if p["name"]]
    rng = random.Random(7)
    cands = []
    for _ in range(160):
        a, b = rng.sample(pois, 2)
        if haversine(a["lon"], a["lat"], b["lon"], b["lat"]) < 1500:
            continue
        if snap(pack, a["lon"], a["lat"]) == snap(pack, b["lon"], b["lat"]):
            continue
        req = RouteRequest(start=(a["lon"], a["lat"]), goal=(b["lon"], b["lat"]))
        cmp = compare_with_naive(pack, terrain, model, inp, req)
        wet = cmp.naive.caution_m + cmp.naive.blocked_m
        if cmp.aware.status != "OK" or wet <= 0 or cmp.extra_time_s <= 0:
            continue
        cands.append((wet, a, b, cmp))
    cands.sort(key=lambda c: (-c[0], c[1]["name"], c[2]["name"]))
    out, used = [], set()
    for wet, a, b, cmp in cands:
        key = (a["name"], b["name"])
        if key in used:
            continue
        used.add(key)
        out.append(
            {
                "id": f"p{len(out) + 1}",
                "name": f"{a['name']} → {b['name']}",
                "from": [a["lon"], a["lat"]],
                "to": [b["lon"], b["lat"]],
                "naive_wet_m": round(wet, 1),
                "aware_status": cmp.aware.status,
            }
        )
        if len(out) == n:
            break
    return out


def demo_scenario(pack: Any, model: Model, target: float = 0.06) -> FloodInput:
    """Hypothetical what-if for the sandbox: lowest stage (10 cm steps above the reference) at
    which >= `target` of elevated land (`spill > 0`) reaches car wading depth (>= 0.15 m) at P50,
    rising 5 cm/h, reading 30 min old."""
    terrain = Terrain(pack)
    # Exclude permanent-water seeds and flat channel-surface pixels (spill == 0, e.g. wide rivers
    # in zero-shot packs without GFM permanent-water polygons) so demo picks a real flood stage.
    land = (pack.arrays["water"] == 0) & (terrain.spill > 0.0)
    if not land.any():
        land = pack.arrays["water"] == 0
    ref = float(pack.meta["gauge"]["ref_cm"])
    stage = ref
    for step in range(1, 120):
        stage = ref + 10.0 * step
        fld = predict_field(terrain, model, FloodInput(stage_cm=stage))
        if float((fld.depth50[land] >= 0.15).mean()) >= target:
            break
    return FloodInput(stage_cm=stage, rate_cm_h=5.0, data_age_h=0.5)


def main() -> None:
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(BUILD.glob("*.json"))}
    packs = {rid: parse_pack(doc) for rid, doc in docs.items()}
    fold = {"nysa-2024": fit(packs["krapkowice-2024"]), "krapkowice-2024": fit(packs["nysa-2024"])}
    gfm_fold = {
        "nysa-2024": fit(packs["krapkowice-2024"], use_gfm=True),
        "krapkowice-2024": fit(packs["nysa-2024"], use_gfm=True),
    }
    zero_shot = average(list(fold.values()))
    PACK_DIR.mkdir(parents=True, exist_ok=True)
    index = []
    for rid, doc in docs.items():
        pack = packs[rid]
        if rid in fold:
            # Keep `model` purely the calibrated no-GFM fold model (`weights.gfm == 0.0`) and ship
            # the jointly calibrated `use_gfm=True` model separately as `gfm_model` (no hybrid).
            model = fold[rid]
            doc["gfm_model"] = gfm_fold[rid].to_json()
            prov = f"fitted on {'krapkowice-2024' if rid == 'nysa-2024' else 'nysa-2024'} (out-of-fold)"
            regs = regimes(pack)
            scen = {k: {"label": SCENARIO_LABELS[k], **scenario_json(v)} for k, v in regs.items()}
        else:
            model = replace(zero_shot, weights=replace(zero_shot.weights, gfm=0.0))
            doc.pop("gfm_model", None)
            prov = "mean of both fold models (zero-shot, no local calibration)"
            g = doc["gauge"]
            # Pre-2025 archive values use an older gauge datum, so the reference is today's reading.
            doc["gauge"]["ref_cm"] = float(g["live_example"]["stage_cm"])
            doc["gauge"]["ref_note"] = (
                "today's low-flow reading (2024 archive uses a different gauge datum)"
            )
            pack = parse_pack(doc)
            scen = {}
        demo = demo_scenario(pack, model)
        scen = {
            "demo": {
                "label": "What-if sandbox (hypothetical, not a forecast of a real event)",
                **scenario_json(demo),
            },
            **scen,
        }
        default = "demo"
        demo_inp = replace(demo, horizon_h=2.0)
        doc["model"] = model.to_json()
        doc["model_provenance"] = prov
        doc["scenarios"] = scen
        doc["default_scenario"] = default
        doc["presets"] = presets(pack, model, demo_inp)
        path = PACK_DIR / f"{rid}.json"
        path.write_text(
            json.dumps(doc, separators=(",", ":"), ensure_ascii=False), encoding="utf-8"
        )
        size = path.stat().st_size
        index.append(
            {
                "id": rid,
                "name": doc["name"],
                "bytes": size,
                "has_historical_ems": doc["has_historical_ems"],
            }
        )
        print(
            f"wrote {path} ({size / 1e6:.2f} MB); model {prov}; presets {[p['name'] for p in doc['presets']]}"
        )
        if size > 5_000_000:
            raise SystemExit(f"{rid} exceeds the 5 MB pack budget")
    (PACK_DIR / "index.json").write_text(
        json.dumps({"packs": index}, indent=1) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
