from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demo_api.analyses import Analysis
from demo_api.analyses.tarczapass import backtest, crypto
from demo_api.analyses.tarczapass.engine import (
    BANK_PUBLIC,
    CAT_FOOD,
    VOUCHER_BODY,
    Bloom,
    Ledger,
    PosTill,
    Till,
    VoucherSpec,
    decode_pos_packet,
    forge,
    issue_voucher,
    scenario_from_request,
    simulate,
)
from demo_api.analyses.tarczapass.models import TarczaPassRequest
from demo_api.analyses.tarczapass.pipeline import TarczaPassPipeline
from demo_api.analyses.tarczapass.router import router as tarczapass_router
from demo_api.main import create_app
from demo_api.settings import Settings


def test_ed25519_matches_rfc8032_vector_1() -> None:
    secret = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    public = crypto.public_key(secret)
    assert public.hex() == "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    signature = crypto.sign(secret, b"")
    assert signature.hex().startswith("e5564300c360ac729086e2cc806e828a")
    assert crypto.verify(public, b"", signature)
    assert not crypto.verify(public, b"x", signature)


def test_base45_round_trip_and_rfc9285_examples() -> None:
    assert crypto.base45_encode(b"AB") == "BB8"
    assert crypto.base45_encode(b"Hello!!") == "%69 VD92EX0"
    blob = issue_voucher(VoucherSpec("T", "anna", 50, CAT_FOOD))
    assert crypto.base45_decode(crypto.base45_encode(blob)) == blob


def test_voucher_is_86_bytes_and_forgery_fails_offline() -> None:
    blob = issue_voucher(VoucherSpec("T", "anna", 50, CAT_FOOD))
    assert len(blob) == 86
    till = PosTill(Till("X", 9, "Shop"), 30_000, {"WODA": 5})
    ok, reason, sig_ok = till.redeem(forge(blob, 900), "WODA", 1, 0)
    assert (ok, sig_ok) == (False, False) and "signature" in reason
    assert till.redeem(blob, "WODA", 1, 1)[0]
    assert till.redeem(blob, "WODA", 1, 2)[1] == "Already redeemed on this till"
    assert not till.redeem(blob, "INSULINA", 1, 3)[0]
    assert VOUCHER_BODY.unpack(blob[:22])[3] == 5000
    assert crypto.verify(BANK_PUBLIC, blob[:22], blob[22:])


def test_default_scenario_tells_the_90s_story() -> None:
    result = simulate(scenario_from_request(TarczaPassRequest())).result
    decisions = [e.decision for e in result.pos_events]
    assert decisions.count("accepted") == 5
    assert result.forgeries_blocked == 1
    assert result.double_spends_caught == 1
    assert result.merchants_unpaid == 0 and result.baseline_merchants_unpaid == 1
    assert result.bank_exposure_pln == 50
    assert result.merge_converged and result.merge_orders_checked == 6
    assert all(p.binary_bytes < 100 < p.json_bytes for p in result.sync_packets)
    insulin = next(s for s in result.stock if s.item.startswith("Insulina"))
    assert (insulin.crdt_remaining, insulin.lww_remaining) == (18, 19)
    assert result.family_checks[0].message == "Mama bezpieczna w Szkole nr 4"
    assert result.family_checks[2].found_in == []
    assert all(r.or_merge_exact for r in result.rosters)
    assert result.rosters[0].filter_bytes == 1024


def test_simulation_is_deterministic() -> None:
    request = TarczaPassRequest(scenario="double_spend_burst")
    a = simulate(scenario_from_request(request)).result
    b = simulate(scenario_from_request(request)).result
    assert a == b
    assert a.merge_orders_checked == 120 and a.merge_converged
    assert a.bank_exposure_pln == 200


def test_last_vial_oversell_is_exposed() -> None:
    result = simulate(scenario_from_request(TarczaPassRequest(insulin_stock=1))).result
    insulin = next(s for s in result.stock if s.item.startswith("Insulina"))
    assert insulin.crdt_remaining == -1 and insulin.oversold
    assert insulin.lww_remaining == 0


def test_ledger_merge_is_order_independent_and_idempotent() -> None:
    scenario = scenario_from_request(TarczaPassRequest())
    tills = [PosTill(t, 30_000, {"WODA": 10}) for t in scenario.tills]
    blob = issue_voucher(scenario.vouchers[1])
    for i, till in enumerate(tills):
        assert till.redeem(blob, "WODA", 1, i)[0]
    packets = [t.packet() for t in tills]
    forward, backward = Ledger(), Ledger()
    for p in packets:
        forward.merge_packet(p)
    for p in reversed(packets + packets):
        backward.merge_packet(p)
    assert forward.state_hash() == backward.state_hash()
    assert decode_pos_packet(packets[0])[1] == tills[0].receipts


def test_bloom_or_merge_and_estimate() -> None:
    a, b = Bloom(1024, 6), Bloom(1024, 6)
    tags = [bytes([i]) * 8 for i in range(200)]
    for i, tag in enumerate(tags):
        (a if i % 2 else b).add(tag)
    merged = a.merge(b)
    assert all(tag in merged for tag in tags)
    assert merged.bits == b.merge(a).bits == merged.merge(merged).bits
    assert abs(merged.estimated_count() - 200) < 15
    with pytest.raises(ValueError):
        a.merge(Bloom(512, 6))


def test_overloaded_shelter_shows_false_positives() -> None:
    result = simulate(scenario_from_request(TarczaPassRequest(evacuees_szkola=3000))).result
    assert result.rosters[0].measured_fpr_pct > 20


def test_backtest_runs_and_reports_misses(capsys: pytest.CaptureFixture[str]) -> None:
    table, misses, rows = backtest.render()
    assert len(rows) >= 8
    assert "| TarczaPass | 10 |" in table
    assert any("overloaded_shelter" in m for m in misses)
    candidate_unpaid = sum(r.unpaid[1] for r in rows)
    baseline_unpaid = sum(r.unpaid[0] for r in rows)
    assert candidate_unpaid == 0 < baseline_unpaid
    backtest.main()
    assert "### Honest misses" in capsys.readouterr().out


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    config = Settings(data_dir=tmp_path, workers=0, web_dist=tmp_path / "no-dist")
    app = create_app(config, analyses=[Analysis(TarczaPassPipeline(), tarczapass_router)])
    with TestClient(app) as test_client:
        yield test_client


def test_api_runs_default_scenario_with_empty_body(client: TestClient) -> None:
    for kwargs in ({}, {"json": {}}):
        created = client.post("/api/tarczapass-jobs", **kwargs)
        assert created.status_code == 202
        job = client.get(f"/api/tarczapass-jobs/{created.json()['id']}").json()
        assert job["state"] == "done", job["error"]
        assert {s["state"] for s in job["steps"]} == {"done"}
        assert job["result"]["double_spends_caught"] == 1


def test_api_caches_and_validates(client: TestClient) -> None:
    body = {"scenario": "double_spend_burst"}
    first = client.post("/api/tarczapass-jobs", json=body).json()
    assert first["result"]["bank_exposure_pln"] == 200
    assert first["result"]["cached"] is False
    assert client.post("/api/tarczapass-jobs", json=body).json()["id"] == first["id"]
    assert client.post("/api/tarczapass-jobs", json={"bloom_hashes": 99}).status_code == 422
    assert client.post("/api/tarczapass-jobs", json={"scenario": "nope"}).status_code == 422
    assert client.get("/api/tarczapass-jobs/missing").status_code == 404
