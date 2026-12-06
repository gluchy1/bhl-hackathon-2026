"""Generate `tests/fixtures/golden_vectors.json`: the Python ↔ TypeScript parity contract.

    cd solution && uv run python -m engine.golden

Cases: a tiny synthetic pack embedded in the file (self-contained; covers a bridge, a levee breach
and NO_SAFE_ROUTE) plus every shipped RegionPack (referenced by id, loaded from demo-data/packs)
under several inputs, vehicle profiles and horizons. The TS suite must reproduce depths and
probabilities within `tolerance` and identical route nodes, edges, zones and statuses.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np

from engine.flood import FloodInput, Model, Terrain, predict_field
from engine.pack import (
    ISOK_BREACH,
    ISOK_Q02,
    ISOK_Q1,
    SCHEMA,
    TERRAIN_OFFSET_CM,
    Pack,
    available_packs,
    encode_array,
    load_pack,
    parse_pack,
)
from engine.router import PROFILES, RouteRequest, RouteResult, compare_with_naive, haversine

OUT = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "golden_vectors.json"
N_CELLS = 64


def synthetic_doc() -> dict[str, Any]:
    """12x10 grid (30 m): river in column 5, a levee in column 7 with a breach zone east of it."""
    w, h = 12, 10
    rem = np.zeros((h, w))
    for c in range(w):
        rem[:, c] = abs(c - 5) * 0.4
    rem[:, 7] = 3.0  # levee crest
    spill = rem.copy()
    spill[:, 8:] = 3.0  # behind the levee: dry until the crest is overtopped
    isok = np.zeros((h, w), dtype=np.uint8)
    isok[:, 3:8] = ISOK_Q1 | ISOK_Q02
    isok[:, 8:] = ISOK_BREACH | ISOK_Q02
    west, north = 17.0, 50.0
    kx = 111_320.0 * np.cos(np.radians(50.0 - h * 30 / 110_540 / 2))
    lon = [west + (c + 0.5) * 30 / kx for c in (1, 3, 5, 6, 9, 11)]
    lat = [north - (r + 0.5) * 30 / 110_540 for r in (2, 7)]
    nodes = [(x, y) for y in lat for x in lon]  # 12 nodes, 2 rows of 6
    edges = []
    for row in range(2):
        for i in range(5):
            edges.append((row * 6 + i, row * 6 + i + 1, 1 if i == 2 else 0))
    edges.append((0, 6, 0))
    edges.append((5, 11, 0))

    def cells_between(a: int, b: int) -> list[int]:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        out: list[int] = []
        for t in np.linspace(0, 1, 9):
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            c = int(np.floor((x - west) * kx / 30))
            r = int(np.floor((north - y) * 110_540 / 30))
            idx = r * w + c
            if idx not in out:
                out.append(idx)
        return out

    sample_off, samples, length_dm = [0], [], []
    for a, b, _ in edges:
        cs = cells_between(a, b)
        samples += cs
        sample_off.append(len(samples))
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        length_dm.append(
            max(
                1,
                math.ceil(
                    haversine(
                        round(x1 * 1e6) / 1e6,
                        round(y1 * 1e6) / 1e6,
                        round(x2 * 1e6) / 1e6,
                        round(y2 * 1e6) / 1e6,
                    )
                    * 10.0
                ),
            )
        )
    south = north - h * 30 / 110_540
    east = west + w * 30 / kx

    def terr(a: np.ndarray) -> np.ndarray:
        return (np.round(a * 100) + TERRAIN_OFFSET_CM).astype(np.uint16).ravel()

    return {
        "schema": SCHEMA,
        "id": "synthetic",
        "name": "Synthetic 12x10",
        "bbox": [west, south, east, north],
        "cell_m": 30.0,
        "width": w,
        "height": h,
        "has_historical_ems": False,
        "gauge": {"ref_cm": 100.0, "warning_cm": 200, "alarm_cm": 300, "max_calibrated_cm": 550},
        "arrays": {
            "rem": encode_array(terr(rem), "u16"),
            "spill": encode_array(terr(spill), "u16"),
            "isok": encode_array(isok.ravel(), "u8"),
            "slope": encode_array(np.full(w * h, 8, dtype=np.uint8), "u8"),
            "water": encode_array((np.arange(w * h) % w == 5).astype(np.uint8), "u8"),
        },
        "graph": {
            "lon_e6": encode_array(np.array([round(x * 1e6) for x, _ in nodes]), "i32"),
            "lat_e6": encode_array(np.array([round(y * 1e6) for _, y in nodes]), "i32"),
            "u": encode_array(np.array([a for a, _, _ in edges]), "u32"),
            "v": encode_array(np.array([b for _, b, _ in edges]), "u32"),
            "length_dm": encode_array(np.array(length_dm), "u32"),
            "speed_kmh": encode_array(np.array([30] * len(edges)), "u8"),
            "bridge": encode_array(np.array([br for _, _, br in edges]), "u8"),
            "oneway": encode_array(np.zeros(len(edges), dtype=np.uint8), "u8"),
            "sample_off": encode_array(np.array(sample_off), "u32"),
            "samples": encode_array(np.array(samples), "u32"),
        },
        "model": Model(
            k=1.0, p_block=0.6, p_warn=0.3, weights=replace(Model().weights, q1=1.5, breach=1.0)
        ).to_json(),
        "presets": [
            {"id": "s1", "name": "west → east", "from": list(nodes[0]), "to": list(nodes[5])}
        ],
    }


def route_json(r: RouteResult) -> dict[str, Any]:
    return {
        "status": r.status,
        "flood_status": r.flood_status,
        "start_node": r.start_node,
        "goal_node": r.goal_node,
        "nodes": r.nodes,
        "edges": r.edges,
        "zones": r.zones,
        "distance_m": r.distance_m,
        "time_s": r.time_s,
        "cost": r.cost,
        "caution_m": r.caution_m,
        "blocked_m": r.blocked_m,
    }


def input_json(inp: FloodInput) -> dict[str, Any]:
    return asdict(inp)


def case(pack: Pack, model: Model, inp: FloodInput, profiles: list[str]) -> dict[str, Any]:
    terrain = Terrain(pack)
    fld = predict_field(terrain, model, inp)
    n = terrain.n
    rng = np.random.default_rng(42)
    wet = np.flatnonzero(fld.depth90 > 0)
    pick = sorted(
        set(rng.choice(n, N_CELLS // 2, replace=False).tolist())
        | set(
            rng.choice(wet, min(len(wet), N_CELLS // 2), replace=False).tolist() if len(wet) else []
        )
    )
    st = fld.stage
    routes = []
    for preset in pack.meta.get("presets", []):
        for prof in profiles:
            req = RouteRequest(
                start=tuple(preset["from"]), goal=tuple(preset["to"]), d_crit_m=PROFILES[prof]
            )
            cmp = compare_with_naive(pack, terrain, model, inp, req)
            routes.append(
                {
                    "preset": preset["id"],
                    "profile": prof,
                    "request": {
                        "start": list(req.start),
                        "goal": list(req.goal),
                        "d_crit_m": req.d_crit_m,
                        "penalty": req.penalty,
                        "bridge_reserve_m": req.bridge_reserve_m,
                    },
                    "naive": route_json(cmp.naive),
                    "aware": route_json(cmp.aware),
                }
            )
    return {
        "input": input_json(inp),
        "model": model.to_json(),
        "stage": {
            "h10_cm": st.h10_cm,
            "h50_cm": st.h50_cm,
            "h90_cm": st.h90_cm,
            "w10_m": st.w10_m,
            "w50_m": st.w50_m,
            "w90_m": st.w90_m,
            "status": st.status,
        },
        "cells": pick,
        "depth10": [float(fld.depth10[i]) for i in pick],
        "depth50": [float(fld.depth50[i]) for i in pick],
        "depth90": [float(fld.depth90[i]) for i in pick],
        "prob": [float(fld.prob[i]) for i in pick],
        "wet50_count": int((fld.depth50 > 0).sum()),
        "routes": routes,
    }


def main() -> None:
    syn_doc = synthetic_doc()
    syn = parse_pack(syn_doc)
    syn_model = Model.from_json(syn_doc["model"])
    syn_cases = [
        case(syn, syn_model, FloodInput(stage_cm=250.0), ["car"]),
        case(
            syn,
            syn_model,
            FloodInput(stage_cm=330.0, rate_cm_h=4.0, horizon_h=2.0),
            ["car", "truck"],
        ),
        case(syn, syn_model, FloodInput(stage_cm=330.0, levee_breach=True), ["car"]),
        case(syn, syn_model, FloodInput(stage_cm=520.0, rate_cm_h=10.0, horizon_h=6.0), ["car"]),
        case(syn, syn_model, FloodInput(stage_cm=None), ["car"]),
        case(syn, syn_model, FloodInput(stage_cm=300.0, data_age_h=9.0), ["van"]),
        case(
            syn,
            syn_model,
            FloodInput(stage_cm=250.0, upstream_delta_cm=120.0, upstream_lag_h=1.0, horizon_h=4.0),
            ["car"],
        ),
        case(
            syn,
            syn_model,
            FloodInput(stage_cm=330.0, rate_cm_h=-8.0, horizon_h=6.0),
            ["car", "truck"],
        ),
        case(syn, syn_model, FloodInput(stage_cm=650.0), ["car"]),
    ]
    packs = []
    for pid in available_packs():
        pack = load_pack(pid)
        model = Model.from_json(pack.meta["model"])
        scen = pack.meta["scenarios"][pack.meta["default_scenario"]]
        base = FloodInput(
            stage_cm=scen["stage_cm"],
            rate_cm_h=scen["rate_cm_h"],
            data_age_h=scen["data_age_h"],
            horizon_h=scen["horizon_h"],
        )
        cases = [
            case(pack, model, base, ["car", "truck"]),
            case(
                pack,
                model,
                replace(base, stage_cm=(base.stage_cm or 0) + 150.0, horizon_h=6.0),
                ["van"],
            ),
            case(
                pack,
                model,
                replace(base, stage_cm=(base.stage_cm or 0) + 250.0, levee_breach=True),
                ["car"],
            ),
        ]
        if "gfm" in pack.arrays:
            gfm_model = (
                Model.from_json(pack.meta["gfm_model"]) if "gfm_model" in pack.meta else model
            )
            cases.append(case(pack, gfm_model, replace(base, use_gfm=True), ["car"]))
        packs.append({"pack": pid, "cases": cases})
        print(f"{pid}: {len(cases)} cases")
    doc = {
        "schema": "flood-golden/1",
        "tolerance_m": 1e-4,
        "tolerance_p": 1e-6,
        "synthetic": {"pack": syn_doc, "cases": syn_cases},
        "packs": packs,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e3:.0f} kB)")


if __name__ == "__main__":
    main()
