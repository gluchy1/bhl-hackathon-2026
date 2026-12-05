from demo_api.analyses.handoff import backtest
from demo_api.analyses.handoff.ledger import Ledger, Status
from demo_api.analyses.handoff.protocol import (
    Ack,
    Handoff,
    encode_ack,
    encode_handoff,
    node_keys,
    node_secret,
    qr_text,
    qr_version,
)

KEYS = node_keys((1, 2, 3, 4))


def _handoff(
    seq: int = 1, text: str = "Przerwanie wału, ul. Kłodzka"
) -> tuple[Ledger, bytes, bytes]:
    ledger = Ledger(KEYS)
    wire = encode_handoff(Handoff(1, 2, seq, 600, 30, 2, text), node_secret(1))
    digest = ledger.add_handoff(wire)
    assert digest is not None
    return ledger, wire, digest


def test_overdue_survives_reload_and_clears_only_with_receiver_ack() -> None:
    ledger, _, digest = _handoff()
    assert ledger.status(digest, 620) is Status.PENDING
    reloaded = Ledger.from_json(ledger.to_json(), KEYS)
    assert reloaded.status(digest, 700) is Status.OVERDUE
    forged = encode_ack(Ack(2, 610, digest), node_secret(3))  # signed by the wrong node
    assert not reloaded.add_ack(forged)
    assert reloaded.status(digest, 700) is Status.OVERDUE
    assert reloaded.add_ack(encode_ack(Ack(2, 610, digest), node_secret(2)))
    assert reloaded.status(digest, 700) is Status.ACKED


def test_replay_is_idempotent_and_tamper_is_rejected() -> None:
    ledger, wire, _ = _handoff()
    ledger.add_handoff(wire)
    assert len(ledger.handoffs) == 1 and ledger.duplicates == 1
    tampered = wire[:30] + bytes([wire[30] ^ 1]) + wire[31:]
    assert ledger.add_handoff(tampered) is None


def test_equivocation_is_flagged_as_conflict() -> None:
    ledger, _, digest = _handoff(seq=5)
    ledger.add_handoff(encode_handoff(Handoff(1, 2, 5, 600, 30, 2, "inna treść"), node_secret(1)))
    assert ledger.status(digest, 610) is Status.CONFLICT


def test_ack_before_handoff_binds_after_merge() -> None:
    sender, _, digest = _handoff()
    courier = Ledger(KEYS)
    courier.add_ack(encode_ack(Ack(2, 605, digest), node_secret(2)))
    courier.merge(sender)
    assert courier.status(digest, 700) is Status.ACKED


def test_receipt_fits_small_qr() -> None:
    _, wire, digest = _handoff(text="x" * 200)
    assert qr_version(len(qr_text(wire))) == 13
    ack = encode_ack(Ack(2, 605, digest), node_secret(2))
    assert len(ack) == 88 and qr_version(len(qr_text(ack))) == 6


def test_backtest_is_deterministic() -> None:
    cases = [c for c in backtest.build_cases() if c.case_id in ("qr-plain", "courier-mixed")]
    first, misses, _ = backtest.render(cases)
    again, misses_again, _ = backtest.render(cases)
    assert first == again and misses == misses_again


def test_honest_miss_lost_ack_without_reconnect_stays_overdue() -> None:
    case = backtest.Case("t", "courier", seed=3, n=30, reconnect_min=None)
    row = backtest.evaluate(case)
    cand = row.outcomes[backtest.METHODS[-1]]
    # the receipt cannot recover an ack that never came back: false overdue > 0, never "delivered"
    assert cand.false_overdue > 0
    assert cand.false_delivered == 0 and cand.silent == 0


def test_convergence_under_partitions() -> None:
    ok, trials = backtest.convergence(trials=5)
    assert ok == trials
