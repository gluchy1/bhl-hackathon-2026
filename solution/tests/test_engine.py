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
from engine.router import (
    BLOCKED,
    CAUTION,
    CLEAR,
    PROFILES,
    EdgeJudge,
    RouteRequest,
    compare_with_naive,
    haversine,
    route,
)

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


def test_warsaw_low_stage_floods_nothing_outside_isok():
    """Run 1c regression: canals behind the Vistula levees were seeds and flooded lower Mokotow at 212 cm."""
    pack = load_pack("warszawa-powisle")
    terrain = Terrain(pack)
    model = Model.from_json(pack.meta["model"])
    field = predict_field(terrain, model, FloodInput(stage_cm=212.0, rate_cm_h=5.0, data_age_h=0.5))
    land = pack.arrays["water"] == 0
    wet = (field.depth50 > 0) & land
    assert int((wet & (terrain.isok == 0)).sum()) == 0
    assert wet.sum() / land.sum() < 0.05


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
    """Vehicle profiles (car 0.15 m < van 0.30 m < truck 0.45 m) separate passability cleanly."""
    pack, model = syn
    terrain = Terrain(pack)
    preset = pack.meta["presets"][0]

    def run_prof(stage_cm: float, prof: str) -> str:
        return route(
            pack,
            terrain,
            model,
            FloodInput(stage_cm=stage_cm),
            RouteRequest(tuple(preset["from"]), tuple(preset["to"]), d_crit_m=PROFILES[prof]),
        ).status

    # w50 = 0.20 m at river column (rem = 0.0): blocks car (0.15 m), passes van (0.30 m) & truck.
    assert run_prof(120.0, "car") == "NO_SAFE_ROUTE"
    assert run_prof(120.0, "van") == "OK"
    assert run_prof(120.0, "truck") == "OK"
    # w50 = 0.35 m: blocks car & van, passes truck (0.45 m).
    assert run_prof(135.0, "car") == "NO_SAFE_ROUTE"
    assert run_prof(135.0, "van") == "NO_SAFE_ROUTE"
    assert run_prof(135.0, "truck") == "OK"


def test_missing_gauge_marks_caution_never_blocks(syn):
    pack, model = syn
    terrain = Terrain(pack)
    preset = pack.meta["presets"][0]
    inp = FloodInput(stage_cm=None)  # no reading: everything plausible is CAUTION, never BLOCKED
    car = route(pack, terrain, model, inp, RouteRequest(tuple(preset["from"]), tuple(preset["to"])))
    assert car.status == "OK" and car.flood_status == "UNCERTAIN"
    assert BLOCKED not in car.zones
    assert CAUTION in car.zones


def test_stage_clamps_negative_horizon_and_router_rejects_invalid_params(syn):
    """Regression (#37, #38): negative age/horizon never inverts quantiles; invalid params rejected."""
    pack, model = syn
    terrain = Terrain(pack)
    st = stage_at(
        FloodInput(stage_cm=250.0, rate_cm_h=10.0, data_age_h=-5.0), model, terrain.gauge, -2.0
    )
    assert st.h10_cm <= st.h50_cm <= st.h90_cm
    assert st.w10_m <= st.w50_m <= st.w90_m
    preset = pack.meta["presets"][0]
    with pytest.raises(ValueError, match="penalty"):
        route(
            pack,
            terrain,
            model,
            FloodInput(stage_cm=200.0),
            RouteRequest(tuple(preset["from"]), tuple(preset["to"]), penalty=0.5),
        )
    with pytest.raises(ValueError, match="d_crit_m"):
        route(
            pack,
            terrain,
            model,
            FloodInput(stage_cm=200.0),
            RouteRequest(tuple(preset["from"]), tuple(preset["to"]), d_crit_m=0.0),
        )


def test_bridge_caution_blocked_and_horizon_alignment_and_midtrip_uncertain(syn):
    """Regression (#38): bridge CAUTION/BLOCKED, exact departure horizon, and mid-trip UNCERTAIN."""
    pack, model = syn
    terrain = Terrain(pack)
    bridge_e = next(e for e in range(pack.graph.n_edges) if pack.graph.bridge[e] == 1)
    req = RouteRequest(start=(0.0, 0.0), goal=(0.0, 0.0), bridge_reserve_m=5.0)

    # Clear bridge at low stage
    j_ok = EdgeJudge(pack, terrain, model, FloodInput(stage_cm=200.0))
    assert j_ok.edge(bridge_e, 0.0, req)[0] == CLEAR

    # Bridge CAUTION under UNCERTAIN (stale gauge) and under w90 > reserve
    j_stale = EdgeJudge(pack, terrain, model, FloodInput(stage_cm=200.0, data_age_h=9.0))
    assert j_stale.edge(bridge_e, 0.0, req)[0] == CAUTION
    j_p90 = EdgeJudge(pack, terrain, model, FloodInput(stage_cm=590.0))  # w50=4.9, w90=5.09
    assert j_p90.edge(bridge_e, 0.0, req)[0] == CAUTION

    # Bridge BLOCKED when w50 > reserve
    j_hi = EdgeJudge(pack, terrain, model, FloodInput(stage_cm=650.0))  # w50=5.5 > 5.0
    assert j_hi.edge(bridge_e, 0.0, req)[0] == BLOCKED

    # Departure stage matches predict_field even for non-quarter-hour horizon
    inp_frac = FloodInput(stage_cm=250.0, rate_cm_h=12.0, horizon_h=0.1)
    fld = predict_field(terrain, model, inp_frac)
    assert EdgeJudge(pack, terrain, model, inp_frac).stage(inp_frac.horizon_h) == fld.stage

    # Mid-trip transition to UNCERTAIN (h90 crosses max_calibrated_cm=550 during a slow trip)
    slow_pack = parse_pack(synthetic_doc())
    slow_pack.graph.speed_kmh[:] = 1  # ~15+ min trip across the synthetic grid
    preset = slow_pack.meta["presets"][0]
    # At T+0: h90 = 530 + 1.2816*15 = 549.2 < 550 (OK); at T+0.25 h: h90 > 550 (UNCERTAIN)
    inp_rise = FloodInput(stage_cm=530.0, rate_cm_h=20.0)
    r_naive = route(
        slow_pack,
        Terrain(slow_pack),
        model,
        inp_rise,
        RouteRequest(tuple(preset["from"]), tuple(preset["to"]), flood_aware=False),
    )
    assert stage_at(inp_rise, model, terrain.gauge, 0.0).status == "OK"
    assert r_naive.status == "OK" and r_naive.flood_status == "UNCERTAIN"


def test_oneway_edges_respected():
    """Regression (#38): directed oneway=1 edges allow u->v but forbid reverse v->u."""
    doc = synthetic_doc()
    g = doc["graph"]
    n_edges = len(decode_array(g["u"]))
    g["oneway"] = encode_array(np.ones(n_edges, dtype=np.uint8), "u8")
    pack = parse_pack(doc)
    model = Model.from_json(doc["model"])
    terrain = Terrain(pack)
    preset = pack.meta["presets"][0]
    fwd = route(
        pack,
        terrain,
        model,
        FloodInput(stage_cm=100.0),
        RouteRequest(tuple(preset["from"]), tuple(preset["to"]), flood_aware=False),
    )
    rev = route(
        pack,
        terrain,
        model,
        FloodInput(stage_cm=100.0),
        RouteRequest(tuple(preset["to"]), tuple(preset["from"]), flood_aware=False),
    )
    assert fwd.status == "OK"
    assert rev.status == "NO_SAFE_ROUTE"


def test_pack_validation_and_path_traversal():
    """Regression (#38): load_pack rejects traversal; parse_pack validates CSR/array bounds."""
    with pytest.raises(ValueError, match="invalid pack id"):
        load_pack("../README")
    bad = synthetic_doc()
    bad["graph"]["u"] = encode_array(np.array([9999] * 12, dtype=np.uint32), "u32")
    with pytest.raises(ValueError, match="endpoint out of bounds"):
        parse_pack(bad)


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
            mod = Model.from_json(c["model"])
            inp = FloodInput(**c["input"])
            fld = predict_field(terrain, mod, inp)
            np.testing.assert_allclose(fld.depth10[c["cells"]], c["depth10"], atol=1e-9)
            np.testing.assert_allclose(fld.depth50[c["cells"]], c["depth50"], atol=1e-9)
            np.testing.assert_allclose(fld.depth90[c["cells"]], c["depth90"], atol=1e-9)
            np.testing.assert_allclose(fld.prob[c["cells"]], c["prob"], atol=1e-12)
            assert int((fld.depth50 > 0).sum()) == c["wet50_count"]
            for r in c["routes"]:
                req_d = r["request"]
                cmp = compare_with_naive(
                    pack,
                    terrain,
                    mod,
                    inp,
                    RouteRequest(
                        start=tuple(req_d["start"]),
                        goal=tuple(req_d["goal"]),
                        d_crit_m=req_d["d_crit_m"],
                        penalty=req_d["penalty"],
                        bridge_reserve_m=req_d["bridge_reserve_m"],
                    ),
                )
                for side, got in (("naive", cmp.naive), ("aware", cmp.aware)):
                    exp = r[side]
                    assert got.status == exp["status"]
                    assert got.flood_status == exp["flood_status"]
                    assert got.nodes == exp["nodes"]
                    assert got.edges == exp["edges"]
                    assert got.zones == exp["zones"]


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
    # Regression (#38): zero inadmissible edges (length_m >= haversine), zero empty-sample edges,
    # and no hybrid GFM grafting on `model`.
    g = pack.graph
    for e in range(g.n_edges):
        u, v = int(g.u[e]), int(g.v[e])
        chord = haversine(float(g.lon[u]), float(g.lat[u]), float(g.lon[v]), float(g.lat[v]))
        assert float(g.length_m[e]) + 1e-9 >= chord, f"{pack_id} edge {e} inadmissible"
        assert int(g.sample_off[e + 1]) > int(g.sample_off[e]), f"{pack_id} edge {e} has 0 samples"
    assert float(pack.meta["model"]["weights"]["gfm"]) == 0.0
    if pack.meta["has_historical_ems"]:
        assert "out-of-fold" in pack.meta["model_provenance"]
        assert "gfm_model" in pack.meta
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
