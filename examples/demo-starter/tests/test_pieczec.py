import io
from contextlib import redirect_stdout

from demo_api.analyses.pieczec import backtest as bt
from demo_api.analyses.pieczec import rumours as rm
from demo_api.analyses.pieczec import wire as w
from demo_api.analyses.tarczapass import crypto


def _run() -> str:
    buf = io.StringIO()
    with redirect_stdout(buf):
        bt.main()
    return buf.getvalue()


def test_backtest_is_deterministic_and_reports_every_threshold() -> None:
    def strip_timing(text: str) -> str:
        return "\n".join(line for line in text.splitlines() if "verify: median" not in line)

    first, second = _run(), _run()
    assert strip_timing(first) == strip_timing(second)
    assert len(bt.CASES) >= 30
    for label in ("T1 ", "T1b", "T2 ", "T3 ", "T4 ", "T5 ", "T6 "):
        assert f": {label}" in first


def test_roundtrip_and_one_byte_tamper_is_detected() -> None:
    gm = bt._cert(bt.GMINA_SECRET, bt.GMINA)
    b = w.Bulletin(w.Kind.INFO, bt.GMINA, 1, 1, 1, bt.NOW, bt.NOW + 60, "Woda: SP nr 2", gm)
    data = w.encode(b, bt.GMINA_SECRET)
    assert w.decode(data)[0] == b
    phone = w.Phone(roots={1: crypto.public_key(bt.ROOT_SECRET)})
    assert phone.verify(w.to_qr_text(data), bt.NOW, remember=False) is w.Verdict.VERIFIED
    bad = data.replace(b"SP nr 2", b"SP nr 3")
    assert phone.verify(w.to_qr_text(bad), bt.NOW) is w.Verdict.TAMPERED
    assert w.Phone().verify(w.to_qr_text(data), bt.NOW) is w.Verdict.UNKNOWN_ISSUER


def test_honest_miss_replay_and_stolen_key_pass_offline() -> None:
    by_id = {c.case_id: c for c in bt.CASES}
    for case_id in ("replay-blackout", "stolen_key-blackout"):
        decision, verdict, _ = bt.candidate(by_id[case_id])
        assert verdict is w.Verdict.VERIFIED
        assert decision is bt.Decision.ACCEPT  # a fake the phone cannot catch
    assert bt.candidate(by_id["replay-saw-newer"])[1] is w.Verdict.SUPERSEDED
    assert bt.candidate(by_id["stolen-revoked"])[1] is w.Verdict.REVOKED


def test_rumour_merge_converges_and_cross_language_is_missed() -> None:
    ok, runs = bt.merge_check(runs=20)
    assert ok == runs
    reports, _ = bt.rumour_reports()
    labels = rm.cluster(reports)
    ua = next(i for i, r in enumerate(reports) if r.text.startswith("Військові"))
    assert labels.count(labels[ua]) == 1  # no cross-language lexicon: honest miss
