import random

from demo_api.analyses.pukpuk import backtest, spike
from demo_api.analyses.pukpuk.backtest import (
    CASES,
    Case,
    evaluate,
    format_markdown,
    go_no_go,
    run_backtest,
)
from demo_api.analyses.pukpuk.core import (
    Ledger,
    Status,
    decode_snapshot,
    encode_snapshot,
    make_sticker,
    qr_version,
    read_sticker,
)
from demo_api.analyses.tarczapass.crypto import public_key

SECRET = bytes(range(32))


def test_cases_cover_n30_and_adversarial() -> None:
    assert len(CASES) >= 30
    assert {"lazy-high", "skew-3h", "partition", "no-incidents"} <= {c.case_id for c in CASES}


def test_backtest_is_deterministic() -> None:
    cases = CASES[:3]
    a = format_markdown(run_backtest(cases, seeds=3))
    b = format_markdown(run_backtest(cases, seeds=3))
    assert a == b


def test_offset_corrected_merge_never_overstates_but_naive_does() -> None:
    out = evaluate(Case("skew", "3 h fast phones", big_skew=180), seeds=3)
    assert out.tallies["pukpuk"].overstated == 0
    assert out.tallies["naive"].overstated > 0


def test_honest_miss_partition_loses_to_knock_round() -> None:
    out = evaluate(Case("part", "phones rarely sync", sync_p=0.1), seeds=10)
    p, r = out.tallies["pukpuk"], out.tallies["round"]
    assert p.detected_12h / p.incidents < r.detected_12h / r.incidents


def test_honest_miss_more_false_escalations_than_round() -> None:
    out = evaluate(Case("noinc", "nobody in trouble", incident_p=0.0), seeds=5)
    assert out.tallies["pukpuk"].false_escalations > out.tallies["round"].false_escalations


def test_go_no_go_reports_numbers() -> None:
    ok, msg = go_no_go(run_backtest(CASES[:2], seeds=2))
    assert isinstance(ok, bool) and "recall lift" in msg


def test_merge_is_order_independent_and_idempotent() -> None:
    assert spike.merge_laws(trials=20) == 0


def test_need_beats_concurrent_ok_and_ranks_first() -> None:
    a, b = Ledger(), Ledger()
    a.record(1, Status.OK, 100)
    b.record(1, Status.NEED, 100)
    b.record(2, Status.OK, 10)
    a.merge(b)
    assert a.entries[1].status is Status.NEED
    assert a.ranking([0, 1, 2], now=200) == [1, 0, 2]  # NEED, never seen, seen


def test_clamp_and_offset_stop_fast_clock() -> None:
    phone = Ledger()
    phone.record(5, Status.OK, 500)  # phone clock 3 h fast: true minute 320
    view = Ledger()
    view.merge(phone, offset=-180, now=400)
    assert view.entries[5].last_ok == 320


def test_sticker_and_snapshot_roundtrip_and_tamper() -> None:
    pub = public_key(SECRET)
    sticker = make_sticker(SECRET, 7, 99)
    assert read_sticker(pub, sticker) == (7, 99)
    assert read_sticker(public_key(bytes(32)), sticker) is None
    ledger = Ledger()
    rng = random.Random(0)
    for flat in range(80):
        ledger.record(flat, rng.choice(list(Status)), rng.randint(0, 4000))
    data = encode_snapshot(SECRET, 7, 2, 4000, ledger)
    decoded = decode_snapshot(pub, data)
    assert decoded is not None and decoded[3].entries == ledger.entries
    assert decode_snapshot(pub, data[:20] + bytes([data[20] ^ 1]) + data[21:]) is None
    version = qr_version(len(data))
    assert version is not None and version <= 25


def test_qr_capacity_matches_iso_table() -> None:
    assert qr_version(213, base45=False) == 10  # v10-M byte capacity 213
    assert qr_version(214, base45=False) == 11
    assert qr_version(2331, base45=False) == 40


def test_main_prints_table() -> None:
    lines: list[str] = []
    backtest.main(["--per-case"], printer=lines.append)
    assert "Go/No-Go" in lines[0] and "Honest misses" in lines[0]
