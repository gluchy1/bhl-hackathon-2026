import json
from pathlib import Path

import pytest

from demo_api.analyses.floodroute import backtest, geo
from demo_api.analyses.floodroute.fetch import AOIS, isok_bit
from demo_api.analyses.floodroute.model import (
    BREACH,
    BRIDGE,
    DAM,
    Q02,
    Q1,
    Q10,
    TRUTH,
    Gauge,
    PreparedEdge,
    bridges_open,
    build_graph,
    gauge_candidate,
    gauge_zones,
    naive,
    score_segments,
    shortest,
    static_isok,
)

GAUGE = Gauge("Test", 380, 450)


def _ladder() -> list[tuple[int, int, float, int, int]]:
    """Two parallel 4-node streets joined at both ends: a short wet one and a long dry one."""
    wet = Q10 | Q1 | Q02
    return [
        (1, 2, 100.0, 0, 0),
        (2, 3, 100.0, 1, wet | TRUTH),  # really flooded, in every zone
        (3, 4, 100.0, 2, 0),
        (1, 5, 150.0, 3, 0),
        (5, 6, 150.0, 4, Q02),  # 0.2 % zone, dry at image time
        (6, 4, 150.0, 5, 0),
    ]


def _write_fixture(folder: Path, level_as_of: int, level_same_day: int) -> None:
    for i, (aoi, (_, station)) in enumerate(AOIS.items()):
        data = {
            "edges": _ladder(),
            "pois": [
                {"kind": "fire_station", "node": 1, "name": f"JRG {i}"},
                {"kind": "school", "node": 4, "name": f"SP {i}"},
            ],
            "gauge": {
                "station": station,
                "daily_cm": {"2024-09-14": level_as_of, "2024-09-15": level_same_day},
            },
        }
        (folder / f"prepared_{aoi}.json").write_text(json.dumps(data))


def test_gauge_rule_activates_zones_in_order_and_missing_reading_closes_all() -> None:
    assert gauge_zones(300, GAUGE) == 0
    assert gauge_zones(400, GAUGE) == Q10
    assert gauge_zones(460, GAUGE) == Q10 | Q1
    assert gauge_zones(560, GAUGE) == Q10 | Q1 | Q02
    assert gauge_zones(None, GAUGE) == Q10 | Q1 | Q02


def test_isok_scenarios_classified_by_text_not_by_mislabelled_probability() -> None:
    assert isok_bit("scenariusz Q 10% (raz na 10 lat)") == Q10
    assert isok_bit("scenariusz Q 1% (raz na 100 lat)") == Q1
    assert isok_bit("scenariusz Q 0,2% (raz na 500 lat)") == Q02  # WFS says 0.02
    assert (
        isok_bit("scenariusz calkowitego zniszczenia walu przeciwpowodziowego przy przeplywie Q 1%")
        == BREACH
    )
    assert isok_bit("scenariusz zniszczenia lub uszkodzenia budowli piętrzących") == DAM


def test_mask_burn_fills_polygon_and_leaves_hole_empty() -> None:
    grid = geo.Grid(0.0, 0.0, 0.01, 0.01)
    mask = geo.Mask(grid)
    outer = [(0.001, 0.001), (0.009, 0.001), (0.009, 0.009), (0.001, 0.009)]
    hole = [(0.004, 0.004), (0.006, 0.004), (0.006, 0.006), (0.004, 0.006)]
    mask.burn([outer, hole])
    assert mask.hit(0.002, 0.002)
    assert not mask.hit(0.005, 0.005)
    assert not mask.hit(0.0095, 0.0095)
    assert mask.touches((0.0095, 0.002), (0.0095, 0.008)) is False
    assert mask.touches((0.0095, 0.005), (0.0085, 0.005)) is True


def test_routing_avoids_closed_edges_and_counts_wet_metres() -> None:
    edges = [PreparedEdge(*e) for e in _ladder()]
    direct = shortest(build_graph(edges, naive()), 1, 4)
    around = shortest(build_graph(edges, static_isok()), 1, 4)
    assert direct is not None and direct.length_m == 300 and direct.flooded_m == 100
    assert around is None  # static zones close the dry 0.2 % street as well: needless cut-off
    open_dry = shortest(build_graph(edges, gauge_candidate(460, GAUGE)), 1, 4)
    assert open_dry is not None and open_dry.length_m == 450 and open_dry.flooded_m == 0


def test_honest_miss_gauge_below_warning_leaves_flooded_segment_passable() -> None:
    edges = [PreparedEdge(*e) for e in _ladder()]
    score = score_segments(edges, gauge_candidate(316, GAUGE))  # Nysa, 14 Sep 2024 daily mean
    assert score.flooded == 1 and score.false_passable == 1 and score.recall == 0.0


def test_bridges_stay_open_under_zone_rules() -> None:
    close = bridges_open(static_isok())
    assert close(Q1) and not close(Q1 | BRIDGE)


def test_backtest_is_deterministic_on_synthetic_fixture(tmp_path: Path) -> None:
    _write_fixture(tmp_path, level_as_of=316, level_same_day=460)
    first = backtest.run(tmp_path)
    second = backtest.run(tmp_path)
    assert first is not None and second is not None
    assert backtest.report(first) == backtest.report(second)
    seg, routes = first["segments"], first["routes"]
    assert seg["gauge as-of-T"].false_passable == 2  # one miss per AOI
    assert seg["gauge same-day"].false_passable == 0 and seg["gauge same-day"].over_closed == 0
    assert routes["naive"].wet == 2 and routes["gauge same-day"].wet == 0
    assert routes["static ISOK"].needless_cut == 2
    assert backtest.gate(first, "gauge as-of-T")["G1 safety"] is False


def test_backtest_skips_cleanly_without_data(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    backtest.main(["--data", str(tmp_path)])
    assert "SKIPPED" in capsys.readouterr().out
