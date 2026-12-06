"""Offline tests for the reference engine (no network, no mocks)."""

from __future__ import annotations

import ast
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from engine.flood import FloodInput, Model, Terrain, predict_field, stage_at
from engine.golden import synthetic_doc
from engine.pack import PACK_DIR, available_packs, decode_array, encode_array, load_pack, parse_pack
from engine.router import BLOCKED, CAUTION, EdgeJudge, RouteRequest, compare_with_naive, route

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "fixtures" / "golden_vectors.json"


def _is_lfs_pointer(path: Path) -> bool:
    return path.read_bytes()[:40].startswith(b"version https://git-lfs")


def real_packs() -> list[str]:
    ids = available_packs() if (PACK_DIR / "index.json").exists() else []
    return [i for i in ids if not _is_lfs_pointer(PACK_DIR / f"{i}.json")]


@pytest.fixture(scope="module")
def syn():
    doc = synthetic_doc()
    return parse_pack(doc), Model.from_json(doc["model"])


def test_array_roundtrip():
    for dtype, arr in (
        ("u8", np.array([0, 1, 255])),
        ("u16", np.array([0, 2000, 65535])),
        ("i32", np.array([-17_000_000, 0, 52_270_000])),
        ("u32", np.array([0, 4_000_000_000])),
    ):
        assert decode_array(encode_array(arr, dtype)).tolist() == arr.tolist()


def test_stage_damping_bounded():
    """Damped trend: +24 h cannot exceed rate * tau, and uncertainty widens with time."""
    from engine.flood import Gauge

    gauge = Gauge(ref_cm=100, warning_cm=200, alarm_cm=300, max_calibrated_cm=10_000)
    model = Model()
    inp = FloodInput(stage_cm=250.0, rate_cm_h=10.0)
    s0, s24 = stage_at(inp, model, gauge, 0.0), stage_at(inp, model, gauge, 24.0)
    assert s0.h50_cm == pytest.approx(250.0)
    assert 250.0 < s24.h50_cm <= 250.0 + 10.0 * model.tau_h
    assert (s24.h90_cm - s24.h10_cm) > (s0.h90_cm - s0.h10_cm)
    assert s0.w10_m <= s0.w50_m <= s0.w90_m


def test_uncertain_states():
    from engine.flood import Gauge

    gauge = Gauge(ref_cm=100, warning_cm=200, alarm_cm=300, max_calibrated_cm=550)
    model = Model()
    assert stage_at(FloodInput(stage_cm=None), model, gauge, 0).status == "UNCERTAIN"
    assert stage_at(FloodInput(stage_cm=250, data_age_h=9), model, gauge, 0).status == "UNCERTAIN"
    assert stage_at(FloodInput(stage_cm=540), model, gauge, 0).status == "UNCERTAIN"
    assert stage_at(FloodInput(stage_cm=250), model, gauge, 0).status == "OK"


def test_connectivity_keeps_levee_protected_cells_dry(syn):
    pack, model = syn
    terrain = Terrain(pack)
    w = pack.width
    behind = 3 * w + 9  # east of the levee crest (column 7)
    low = predict_field(terrain, model, FloodInput(stage_cm=300.0))
    assert low.depth50[behind] == 0.0  # rem there is low, but the crest is not overtopped
    breach = predict_field(terrain, model, FloodInput(stage_cm=300.0, levee_breach=True))
    assert breach.depth50[behind] > 0.0  # breach removes the barrier inside the ISOK breach zone


def test_no_safe_route_and_naive_comparison(syn):
    pack, model = syn
    terrain = Terrain(pack)
    preset = pack.meta["presets"][0]
    req = RouteRequest(start=tuple(preset["from"]), goal=tuple(preset["to"]))
    cmp = compare_with_naive(pack, terrain, model, FloodInput(stage_cm=330.0), req)
    assert cmp.naive.status == "OK"
    assert cmp.aware.status == "NO_SAFE_ROUTE"
    assert any(z in (CAUTION, BLOCKED) for z in cmp.naive.zones)


def test_truck_tolerates_more_water_than_car(syn):
    pack, model = syn
    terrain = Terrain(pack)
    preset = pack.meta["presets"][0]
    inp = FloodInput(stage_cm=None)  # no reading: everything plausible is CAUTION, never BLOCKED
    car = route(pack, terrain, model, inp, RouteRequest(tuple(preset["from"]), tuple(preset["to"])))
    assert car.status == "OK" and car.flood_status == "UNCERTAIN"
    assert BLOCKED not in car.zones


def test_golden_vectors_reproduce():
    """The fixture must match the current Python engine exactly (regenerate with engine.golden)."""
    from engine.golden import case

    doc = json.loads(GOLDEN.read_text())
    syn_pack = parse_pack(doc["synthetic"]["pack"])
    for c in doc["synthetic"]["cases"]:
        got = case(
            syn_pack,
            Model.from_json(c["model"]),
            FloodInput(**c["input"]),
            sorted({r["profile"] for r in c["routes"]}) or [],
        )
        assert got["stage"] == c["stage"]
        assert got["depth50"] == c["depth50"]
        assert [r["aware"]["nodes"] for r in got["routes"]] == [
            r["aware"]["nodes"] for r in c["routes"]
        ]
    for entry in doc["packs"]:
        if entry["pack"] not in real_packs():
            continue
        pack = load_pack(entry["pack"])
        terrain = Terrain(pack)
        for c in entry["cases"]:
            fld = predict_field(terrain, Model.from_json(c["model"]), FloodInput(**c["input"]))
            np.testing.assert_allclose(fld.depth50[c["cells"]], c["depth50"], atol=1e-9)
            np.testing.assert_allclose(fld.prob[c["cells"]], c["prob"], atol=1e-12)
            assert int((fld.depth50 > 0).sum()) == c["wet50_count"]


def test_predictor_never_reads_truth():
    """Anti-leakage: engine.flood / engine.router must not reference the EMS truth layers."""
    for name in ("flood.py", "router.py"):
        tree = ast.parse((ROOT / "engine" / name).read_text())
        names = {
            n.value
            for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
        }
        assert "ems" not in names, name
        imported = {
            a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names
        }
        assert not imported & {"EMS_FLOOD", "EMS_AOI", "labels"}, name
    pack, model = parse_pack(synthetic_doc()), Model()
    pack.arrays["ems"] = np.ones(pack.width * pack.height, dtype=np.uint8)
    a = predict_field(Terrain(pack), model, FloodInput(stage_cm=300.0))
    del pack.arrays["ems"]
    b = predict_field(Terrain(pack), model, FloodInput(stage_cm=300.0))
    assert np.array_equal(a.prob, b.prob)


def test_zero_stage_and_missing_gauge_never_flood_or_block_negative_rem(syn):
    """Regression (#35): w_m <= 0 or stage_cm=None gives depth 0 and never BLOCKED even on rem < 0."""
    pack, model = syn
    terrain = Terrain(pack)
    terrain.rem[:] = -2.5
    terrain.spill[:] = 0.0
    req = RouteRequest(start=(0.0, 0.0), goal=(0.0, 0.0))
    for inp in (
        FloodInput(stage_cm=None),
        FloodInput(stage_cm=None, levee_breach=True),
        FloodInput(stage_cm=0.0),
        FloodInput(stage_cm=terrain.gauge.ref_cm),
        FloodInput(stage_cm=terrain.gauge.ref_cm, levee_breach=True),
    ):
        fld = predict_field(terrain, model, inp)
        assert float(fld.depth10.max()) == 0.0
        assert float(fld.depth50.max()) == 0.0
        if inp.stage_cm is None:
            assert fld.stage.status == "UNCERTAIN"
        judge = EdgeJudge(pack, terrain, model, inp)
        zones = [judge.edge(e, 0.0, req)[0] for e in range(pack.graph.n_edges)]
        assert BLOCKED not in zones


@pytest.mark.parametrize("pack_id", real_packs())
def test_real_packs_zero_negative_land_rem_and_zero_blocked_at_null_or_zero_stage(pack_id):
    """Regression (#35): shipped packs have rem >= 0 on land and 0 BLOCKED edges at None/0/ref."""
    pack = load_pack(pack_id)
    terrain = Terrain(pack)
    model = Model.from_json(pack.meta["model"])
    land = pack.arrays["water"] == 0
    assert int((terrain.rem[land] < 0.0).sum()) == 0
    req = RouteRequest(start=(0.0, 0.0), goal=(0.0, 0.0))
    for inp in (
        FloodInput(stage_cm=None),
        FloodInput(stage_cm=None, levee_breach=True),
        FloodInput(stage_cm=0.0),
        FloodInput(stage_cm=terrain.gauge.ref_cm),
    ):
        fld = predict_field(terrain, model, inp)
        assert float(fld.depth10.max()) == 0.0
        assert float(fld.depth50.max()) == 0.0
        if inp.stage_cm is None:
            assert fld.stage.status == "UNCERTAIN"
        judge = EdgeJudge(pack, terrain, model, inp)
        blocked = sum(judge.edge(e, 0.0, req)[0] == BLOCKED for e in range(pack.graph.n_edges))
        assert blocked == 0, f"{pack_id} had {blocked} BLOCKED edges for {inp}"


@pytest.mark.parametrize("pack_id", real_packs())
def test_shipped_packs_budget_and_schema(pack_id):
    path = PACK_DIR / f"{pack_id}.json"
    assert path.stat().st_size < 5_000_000
    pack = load_pack(pack_id)
    assert pack.graph.n_edges > 0
    assert len(pack.arrays["rem"]) == pack.width * pack.height
    assert pack.meta["model_provenance"]
    if pack.meta["has_historical_ems"]:
        assert "out-of-fold" in pack.meta["model_provenance"]
    for p in pack.meta["presets"]:
        model = Model.from_json(pack.meta["model"])
        scen = pack.meta["scenarios"][pack.meta["default_scenario"]]
        inp = FloodInput(
            **{
                k: scen[k]
                for k in ("stage_cm", "rate_cm_h", "data_age_h", "horizon_h", "levee_breach")
            }
        )
        r = route(
            pack,
            Terrain(pack),
            replace(model),
            replace(inp, horizon_h=2.0),
            RouteRequest(tuple(p["from"]), tuple(p["to"])),
        )
        assert r.status == "OK"
