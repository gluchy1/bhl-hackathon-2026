from itertools import permutations

from demo_api.analyses.reachcheck import codec
from demo_api.analyses.reachcheck.backtest import (
    CASES,
    NAMED,
    build_village,
    format_markdown,
    main,
    merge_trials,
    run_backtest,
    simulate,
)
from demo_api.analyses.reachcheck.crdt import Kind, Observation, ReachState, lww_street_tally
from demo_api.analyses.tarczapass.crypto import public_key

SECRET = bytes(range(32))


def _obs(device: int, seq: int, addr: int, kind: Kind, t: int = 5) -> Observation:
    return Observation(device, seq, addr, kind, t)


def test_backtest_is_deterministic_and_large_enough() -> None:
    assert len(CASES) >= 30
    a, b = run_backtest(NAMED[:4]), run_backtest(NAMED[:4])
    assert [r.outcomes for r in a.results] == [r.outcomes for r in b.results]
    assert a.merge == b.merge
    assert "| typical |" in format_markdown(a)
    lines: list[str] = []
    assert main([], printer=lines.append) == 0
    assert "SYNTHETIC" in lines[0]


def test_merge_is_commutative_associative_idempotent() -> None:
    vols = frozenset({1, 2, 3})
    replicas = [ReachState(volunteers=vols) for _ in range(3)]
    for d, r in enumerate(replicas, start=1):
        for s in range(4):
            r.add(_obs(d, s, s + d, Kind.WARNED_IN_PERSON))
    results = set()
    for order in permutations(replicas):
        acc = ReachState()
        for r in order:
            acc = acc.merge(r).merge(r)
        results.add(acc.canonical())
    assert len(results) == 1
    assert len(next(iter(results))) == 12


def test_random_partitions_lose_no_acks_but_lww_sheet_does() -> None:
    report = merge_trials(trials=50, seed=3)
    assert report.lost_crdt == 0
    assert report.nonconvergent == 0
    assert report.lost_lww > 0


def test_lww_street_sheet_drops_the_earlier_volunteer() -> None:
    street_of = {0: 0, 1: 0}
    kept = lww_street_tally(
        [_obs(1, 1, 0, Kind.WARNED_IN_PERSON, 10), _obs(2, 1, 1, Kind.WARNED_IN_PERSON, 20)],
        street_of,
    )
    assert kept == {1}


def test_heard_tap_only_counts_from_a_device_enrolled_at_that_address() -> None:
    st = ReachState(enrolled={7: 3}, volunteers=frozenset({251}))
    st.add(_obs(99, 1, 4, Kind.HEARD_SMS))  # spoofer, not enrolled
    st.add(_obs(7, 1, 3, Kind.NOT_HEARD))
    st.add(_obs(7, 2, 3, Kind.HEARD_SIREN))
    st.add(_obs(251, 1, 5, Kind.NOBODY_HOME))
    assert st.status() == {3: "reached", 5: "nobody_home"}


def test_signed_batch_round_trips_through_qr_and_rejects_tampering() -> None:
    obs = [_obs(9, i + 1, i, Kind.HEARD_SMS, i) for i in range(19)]
    data = codec.encode_batch(SECRET, 42, 9, obs)
    text = codec.to_qr_text(data)
    assert codec.min_qr_version(len(text)) == 10
    pub = public_key(SECRET)
    assert codec.decode_batch(codec.from_qr_text(text), pub, 42) == (9, obs)
    tampered = bytearray(data)
    tampered[8] ^= 1
    assert codec.decode_batch(bytes(tampered), pub, 42) is None
    assert codec.decode_batch(data, pub, 43) is None  # replay into another campaign


def test_qr_capacity_matches_iso_table() -> None:
    assert [codec.qr_alnum_capacity_m(v) for v in (1, 10, 25, 40)] == [20, 311, 1451, 3391]


def test_honest_miss_multi_household_heard_tap_hides_an_unwarned_neighbour() -> None:
    # One household at an address taps "heard"; the second household was not reached.
    case = next(c for c in NAMED if c.case_id == "multi_household")
    report = run_backtest((case,))
    assert report.results[0].outcomes["reachcheck"].false_reached > 0
    assert report.results[0].outcomes["walk_all"].false_reached == 0


def test_honest_miss_no_better_than_soltys_memory_at_one_percent_adoption() -> None:
    case = next(c for c in NAMED if c.case_id == "adoption_1pct")
    v = build_village(case)
    assert simulate(v, "reachcheck").unwarned >= simulate(v, "soltys_memory").unwarned
