from demo_api.analyses.lifeclock_drill import ed25519
from demo_api.analyses.lifeclock_drill.backtest import (
    build_cases,
    evaluate,
    format_markdown,
    main,
    run_backtest,
    summary,
    unsafe,
)
from demo_api.analyses.lifeclock_drill.fuel_range import Bands, chart_genset, runtime_range
from demo_api.analyses.lifeclock_drill.ledger import (
    GRANT_BYTES,
    Grant,
    Issuer,
    Request,
    Tablet,
    qr_version_m,
    simulate_partitions,
)


def test_ed25519_rfc8032_vector_1() -> None:
    sk = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pk = ed25519.public_key(sk)
    assert pk.hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    sig = ed25519.sign(sk, b"")
    assert sig.hex().startswith("e5564300c360ac729086e2cc806e828a")
    assert ed25519.verify(pk, b"", sig)
    assert not ed25519.verify(pk, b"x", sig)


def test_range_brackets_point_and_is_monotone() -> None:
    g = chart_genset(200)
    r = runtime_range(g, 120.0, 1000.0, 2000.0)
    assert r.low_min < r.point_min < r.high_min
    wider = runtime_range(g, 120.0, 1000.0, 2000.0, Bands(wear_max=1.4))
    assert wider.low_min < r.low_min


def test_issuer_never_overgrants_and_tablet_rejects_forgery() -> None:
    issuer = Issuer(bytes(32), pool_l=500)
    reqs = {bytes([i] * 6): Request(bytes([i] * 6), 1, 300, 1, i) for i in range(3)}
    issuer.receive(reqs)
    grants = issuer.decide()
    assert sum(g.litres for g in grants) <= 500
    tablet = Tablet("t", issuer.public)
    tablet.accept_grant(grants[0])
    forged = Grant(bytes([2] * 6), 300, 7, grants[0].sig)  # replayed signature, other request
    tablet.accept_grant(forged)
    assert tablet.confirmed_l() == 300 and tablet.rejected == 1
    assert len(grants[0].pack()) == GRANT_BYTES


def test_partitions_never_double_promise() -> None:
    for seed in range(5):
        o = simulate_partitions(seed, 5, 1500, 12, 30, 0.2, 0.3, forge=True)
        assert o.candidate_promised_l <= o.pool_l
        assert o.forged_accepted == 0


def test_issuer_lost_means_everything_stays_pending() -> None:
    o = simulate_partitions(3, 4, 2000, 12, 30, 0.5, 0.9, issuer_lost=True)
    assert o.candidate_promised_l == 0 and o.candidate_pending_end == 12


def test_qr_capacity_table() -> None:
    assert qr_version_m(14) == 1 and qr_version_m(2331) == 40 and qr_version_m(2332) is None


def test_backtest_deterministic_and_gates() -> None:
    a, b = run_backtest(), run_backtest()
    assert format_markdown(a).split("Pure-Python")[0] == format_markdown(b).split("Pure-Python")[0]
    m = summary(a)
    assert m["n_fuel"] >= 30 and m["n_sync"] >= 30
    assert m["cand_double"] == 0 and m["counter_double"] > 0
    assert m["unsafe_low"] < m["unsafe_point"]
    assert main([], printer=lambda _: None) == 0


def test_honest_miss_worn_beyond_band_overforecasts() -> None:
    """A gauge stuck 30 % high is outside the planner's bands: the range low still over-promises."""
    case = next(c for c in build_cases() if c.case_id == "edge-gauge-stuck-high")
    o = evaluate(case)
    assert unsafe(o.low_min, o.truth_min)


def test_honest_miss_range_is_less_safe_than_nameplate_overall() -> None:
    m = summary(run_backtest())
    assert m["unsafe_low"] > m["unsafe_nameplate"]
    assert m["range_plan_ok"] < m["shedall_ok"]
