"""Floodmap spike: change detection on a tiny synthetic scene, honest misses, packing, skip path."""

import math
from pathlib import Path

import pytest

from demo_api.analyses.floodmap import backtest
from demo_api.analyses.floodmap.mechanism import (
    NODATA,
    after_only_mask,
    change_mask,
    pack,
    score,
    unpack,
)

W, H = 8, 6
DRY, WATER, URBAN_FLOODED, LAKE = -10.0, -22.0, -6.0, -24.0


def scene() -> tuple[list[float], list[float], bytearray]:
    """Before/after VV (dB) and the true flood: a 3x4 flooded field, a permanent lake in the
    corner, a flooded built-up block that stays bright (double bounce), one speckle pixel and
    one no-data pixel."""
    before = [DRY] * (W * H)
    after = [DRY] * (W * H)
    truth = bytearray(W * H)
    for y in range(1, 4):
        for x in range(1, 5):
            after[y * W + x] = WATER
            truth[y * W + x] = 1
    for i in (0, 1):  # permanent lake: dark on both dates, not new water
        before[i] = after[i] = LAKE
    for i in (5 * W + 5, 5 * W + 6):  # flooded street between buildings stays bright
        after[i] = URBAN_FLOODED
        truth[i] = 1
    after[7] = WATER  # single dark pixel = speckle
    after[5 * W] = math.nan
    return before, after, truth


def test_change_mask_is_deterministic_and_exact_on_open_water() -> None:
    before, after, truth = scene()
    a = change_mask(before, after, W, H)
    assert a == change_mask(before, after, W, H)
    assert a[5 * W] == NODATA
    assert a[0] == a[1] == 0  # permanent water is not flood
    assert a[7] == 0  # speckle sieved
    s = score(a, truth)
    assert (s.tp, s.fp, s.fn) == (12, 0, 2)


def test_honest_miss_urban_flood_is_false_dry() -> None:
    """SAR change detection cannot see water between buildings: those pixels come out dry."""
    before, after, truth = scene()
    a = change_mask(before, after, W, H)
    assert a[5 * W + 5] == 0 and truth[5 * W + 5] == 1
    assert score(a, truth).false_dry == pytest.approx(2 / 14)


def test_after_only_flags_permanent_water() -> None:
    _before, after, truth = scene()
    s = score(after_only_mask(after, W, H), truth)
    assert s.fp == 2  # the lake


def test_pack_roundtrip() -> None:
    before, after, _ = scene()
    a = change_mask(before, after, W, H)
    out, w, h = unpack(pack(a, W, H))
    assert (w, h) == (W, H)
    assert out == bytearray(1 if v == 1 else 0 for v in a)


def test_backtest_skips_without_data(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(backtest, "DATA", tmp_path / "missing")
    assert backtest.run() is None
    assert "SKIPPED" in capsys.readouterr().out
