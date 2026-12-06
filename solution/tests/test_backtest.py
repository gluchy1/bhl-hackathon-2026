"""The backtest must run offline and evaluate every pre-registered gate (it may fail them)."""

from __future__ import annotations

import numpy as np
import pytest
from engine import backtest
from engine.calibrate import labels
from engine.golden import synthetic_doc
from engine.pack import (
    EMS_AOI,
    EMS_FLOOD,
    PACK_DIR,
    available_packs,
    load_pack,
    parse_pack,
)


def _packs_present() -> bool:
    ids = available_packs()
    return {"nysa-2024", "krapkowice-2024"} <= set(ids) and not any(
        (PACK_DIR / f"{i}.json").read_bytes()[:40].startswith(b"version https://git-lfs")
        for i in ids
    )


def test_edge_mask_excludes_outside_aoi_and_permanent_water():
    """Regression (#36): AOI-masked edge_scored & edge_truth ignore out-of-AOI and water cells."""
    pack = parse_pack(synthetic_doc())
    n = pack.width * pack.height
    ems = np.zeros(n, dtype=np.uint8)
    water = pack.arrays["water"].astype(bool)
    g = pack.graph

    # Edge 0: mark its land sample(s) inside EMS_AOI + EMS_FLOOD.
    e0_cells = g.samples[g.sample_off[0] : g.sample_off[1]]
    e0_land = [int(c) for c in e0_cells if not water[c]]
    assert e0_land
    ems[e0_land[0]] = EMS_AOI | EMS_FLOOD

    # Find an edge touching water and mark ONLY its water cell(s) with EMS_AOI | EMS_FLOOD.
    water_edge = next(
        e
        for e in range(1, g.n_edges)
        if any(water[c] for c in g.samples[g.sample_off[e] : g.sample_off[e + 1]])
    )
    we_cells = g.samples[g.sample_off[water_edge] : g.sample_off[water_edge + 1]]
    for c in we_cells:
        if water[c]:
            ems[c] = EMS_AOI | EMS_FLOOD

    # Find another edge completely outside EMS_AOI and mark it EMS_FLOOD without EMS_AOI.
    outside_edge = next(
        e
        for e in range(1, g.n_edges)
        if e != water_edge
        and all(ems[c] == 0 for c in g.samples[g.sample_off[e] : g.sample_off[e + 1]])
    )
    for c in g.samples[g.sample_off[outside_edge] : g.sample_off[outside_edge + 1]]:
        ems[c] |= EMS_FLOOD

    pack.arrays["ems"] = ems
    scored = backtest.edge_scored(pack, aoi_mask=True)
    truth_aoi = backtest.edge_truth(pack, aoi_mask=True)
    truth_raw = backtest.edge_truth(pack, aoi_mask=False)

    assert scored[0] and truth_aoi[0]
    assert not truth_aoi[water_edge] and truth_raw[water_edge]
    assert not scored[outside_edge] and not truth_aoi[outside_edge] and truth_raw[outside_edge]


@pytest.mark.skipif(not _packs_present(), reason="RegionPacks not available (Git LFS not pulled)")
def test_aoi_masked_od_pairs_stay_inside_aoi_and_off_water():
    """Regression (#36): every AOI-masked OD endpoint lies inside EMS_AOI and off permanent water."""
    for pid in ("nysa-2024", "krapkowice-2024"):
        pack = load_pack(pid)
        lab = labels(pack)
        g = pack.graph
        pairs = backtest.od_pairs(pack, aoi_mask=True)
        assert len(pairs) == backtest.PAIRS_PER_REGION
        for a, b in pairs:
            for node in (a, b):
                cell = pack.cell_of(float(g.lon[node]), float(g.lat[node]))
                assert cell is not None and bool(lab.mask[cell]), f"{pid} node {node} outside mask"


@pytest.mark.skipif(not _packs_present(), reason="RegionPacks not available (Git LFS not pulled)")
def test_backtest_runs_and_evaluates_all_gates():
    report, gates = backtest.run()
    assert len(gates) == 5
    assert all(isinstance(v, bool) for v in gates.values())
    assert "B1 static ISOK" in report and "Oracle" in report
    assert "EMS_AOI" in report
    assert "test forecast h50 (cm)" in report
    assert "asof_strict 316, asof_trend 368" in report
    assert "Honest misses" in report
    assert "n/a" in report  # EGMS row is reported honestly, not silently dropped


def test_gauge_rule_matches_floodroute():
    from engine.pack import ISOK_Q02, ISOK_Q1, ISOK_Q10

    assert backtest.gauge_zone_bits(300, 380, 450) == 0
    assert backtest.gauge_zone_bits(400, 380, 450) == ISOK_Q10
    assert backtest.gauge_zone_bits(500, 380, 450) == ISOK_Q10 | ISOK_Q1
    assert backtest.gauge_zone_bits(600, 380, 450) == ISOK_Q10 | ISOK_Q1 | ISOK_Q02
