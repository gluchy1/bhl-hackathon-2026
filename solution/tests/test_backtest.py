"""The backtest must run offline and evaluate every pre-registered gate (it may fail them)."""

from __future__ import annotations

import pytest
from engine import backtest
from engine.pack import PACK_DIR, available_packs


def _packs_present() -> bool:
    ids = available_packs()
    return {"nysa-2024", "krapkowice-2024"} <= set(ids) and not any(
        (PACK_DIR / f"{i}.json").read_bytes()[:40].startswith(b"version https://git-lfs")
        for i in ids
    )


@pytest.mark.skipif(not _packs_present(), reason="RegionPacks not available (Git LFS not pulled)")
def test_backtest_runs_and_evaluates_all_gates():
    report, gates = backtest.run()
    assert len(gates) == 5
    assert all(isinstance(v, bool) for v in gates.values())
    assert "B1 static ISOK" in report and "Oracle" in report
    assert "n/a" in report  # EGMS row is reported honestly, not silently dropped


def test_gauge_rule_matches_floodroute():
    from engine.pack import ISOK_Q02, ISOK_Q1, ISOK_Q10

    assert backtest.gauge_zone_bits(300, 380, 450) == 0
    assert backtest.gauge_zone_bits(400, 380, 450) == ISOK_Q10
    assert backtest.gauge_zone_bits(500, 380, 450) == ISOK_Q10 | ISOK_Q1
    assert backtest.gauge_zone_bits(600, 380, 450) == ISOK_Q10 | ISOK_Q1 | ISOK_Q02
