from collections.abc import Iterator
from itertools import combinations, pairwise, permutations
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demo_api.analyses import ANALYSES, Analysis
from demo_api.analyses.lifeclock import codec
from demo_api.analyses.lifeclock.backtest import CASES, format_markdown, main, run_backtest
from demo_api.analyses.lifeclock.crdt import (
    ReplicaState,
    Reservation,
    allocate,
    allocate_lww,
)
from demo_api.analyses.lifeclock.models import LifeClockRequest, LifeClockResult
from demo_api.analyses.lifeclock.pipeline import LifeClockPipeline
from demo_api.analyses.lifeclock.router import router as lifeclock_router
from demo_api.analyses.lifeclock.survival import (
    SOLEC_GENSET,
    SOLEC_LOADS,
    group2_kw,
    optimize,
    simulate,
)
from demo_api.main import create_app
from demo_api.settings import Settings


def run(request: LifeClockRequest | None = None) -> LifeClockResult:
    return LifeClockPipeline().run(request or LifeClockRequest(), Path("."), lambda _: None)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    config = Settings(data_dir=tmp_path, workers=0, web_dist=tmp_path / "no-dist")
    app = create_app(config, analyses=[Analysis(LifeClockPipeline(), lifeclock_router)])
    with TestClient(app) as test_client:
        yield test_client


# --- 90 s scenario ---------------------------------------------------------------------------


def test_default_request_replays_the_90_second_story() -> None:
    result = run()
    # (1) beacon: ~6h40m of power vs an 8h convoy is already critical
    assert 398 <= result.baseline.ttz_min <= 402
    assert result.baseline.eta_min == 480
    assert result.baseline.status == "critical"
    # (2) verified flood alert pushes the convoy to 11h
    assert result.alert.accepted
    assert result.alert.eta_after_min == 660
    assert result.degraded.gap_min < -200
    # (3) solver extends OIOM to ~14h15m, beyond ETA + margin, with Group 2 untouched
    assert 850 <= result.optimized.ttz_min <= 860
    assert result.plan.feasible
    assert result.optimized.ttz_min >= result.plan.target_min
    assert result.plan.group2_intact
    assert result.optimized.status == "ok"
    # (4) CRDT merge protects OIOM where naive LWW would not
    assert result.sync.oiom_protected
    assert not result.sync.lww_oiom_protected
    assert result.sync.order_independent
    # compact payload round-trips and is far smaller than the JSON form
    assert result.payload.roundtrip_ok
    assert result.payload.size_bytes <= 64
    assert result.payload.reduction_pct > 80


def test_pipeline_is_deterministic() -> None:
    assert run().model_dump() == run().model_dump()


def test_unverified_alert_does_not_move_the_convoy() -> None:
    result = run(LifeClockRequest(alert_sources=1))
    assert not result.alert.accepted
    assert result.alert.eta_after_min == result.alert.eta_before_min == 480
    assert "held back" in result.alert.text


def test_unreachable_convoy_is_flagged_not_hidden() -> None:
    result = run(LifeClockRequest(convoy_eta_min=4000, alert_delay_min=0))
    assert not result.plan.feasible
    assert result.optimized.status == "critical"
    assert len(result.plan.shed) == len([load for load in SOLEC_LOADS if load.tier == "sheddable"])
    assert result.plan.group2_intact


# --- solver ----------------------------------------------------------------------------------


def test_shedding_more_loads_strictly_extends_time_to_zero() -> None:
    g2 = group2_kw(SOLEC_LOADS)
    kw = sum(load.kw for load in SOLEC_LOADS)
    last = simulate(kw, g2, 399, 25, SOLEC_GENSET).ttz_min
    for load in (item for item in SOLEC_LOADS if item.tier == "sheddable"):
        kw -= load.kw
        ttz = simulate(kw, g2, 399, 25, SOLEC_GENSET).ttz_min
        assert ttz > last
        last = ttz


def test_fuel_curve_is_non_linear_and_monotonic() -> None:
    burns = [SOLEC_GENSET.burn_lph(kw) for kw in range(0, 301, 10)]
    assert all(b > a for a, b in pairwise(burns))
    assert burns[0] > 0  # idle burn
    # idle burn: a lightly loaded set burns more than its proportional share
    assert SOLEC_GENSET.burn_lph(75) > SOLEC_GENSET.burn_lph(300) / 4


def test_optimizer_matches_independent_enumeration() -> None:
    eta, margin, fuel, batt = 660, 180, 399.0, 25.0
    plan = optimize(SOLEC_LOADS, eta, margin, fuel, batt, SOLEC_GENSET)
    sheddable = [load for load in SOLEC_LOADS if load.tier == "sheddable"]
    g2 = group2_kw(SOLEC_LOADS)
    best_lost = None
    for size in range(len(sheddable) + 1):
        for shed in combinations(sheddable, size):
            kw = sum(load.kw for load in SOLEC_LOADS) - sum(load.kw for load in shed)
            if simulate(kw, g2, fuel, batt, SOLEC_GENSET).ttz_min >= eta + margin:
                lost = sum(load.utility for load in shed)
                best_lost = lost if best_lost is None else min(best_lost, lost)
    assert best_lost == plan.utility_lost
    assert plan.searched == 2 ** len(sheddable)
    assert all(load.tier == "sheddable" for load in plan.shed)


def test_simulation_timeline_drains_fuel_then_battery() -> None:
    sim = simulate(250, 62, 399, 25, SOLEC_GENSET)
    assert sim.points[0].source == "generator"
    assert sim.points[0].fuel_l == 399
    assert sim.points[-1].t_min == pytest.approx(sim.ttz_min)
    assert any(p.source == "battery" for p in sim.points)
    fuels = [p.fuel_l for p in sim.points]
    assert fuels == sorted(fuels, reverse=True)


# --- CRDT ------------------------------------------------------------------------------------


def _replicas() -> list[ReplicaState]:
    hq = ReplicaState()
    hq.ledger.deposit("hq", 1200)
    a, b, c = hq.copy(), hq.copy(), hq.copy()
    a.reservations.reserve(Reservation("oiom", 800, (100, "oiom")))
    a.ledger.dispense("oiom", 50)
    b.reservations.reserve(Reservation("machine_room", 900, (112, "maszynownia")))
    b.ledger.dispense("maszynownia", 50)
    c.reservations.reserve(Reservation("machine_room", 400, (130, "hq")))  # newer overwrite
    c.reservations.remove("or", (90, "hq"))
    return [a, b, c]


def test_merge_is_commutative_associative_and_idempotent() -> None:
    a, b, c = _replicas()
    assert a.merge(b).canonical() == b.merge(a).canonical()
    assert a.merge(b).merge(c).canonical() == a.merge(b.merge(c)).canonical()
    assert a.merge(a).canonical() == a.canonical()
    merged = a.merge(b).merge(c)
    assert merged.merge(a).canonical() == merged.canonical()


def test_every_merge_order_converges() -> None:
    replicas = _replicas()
    results = set()
    for order in permutations(replicas):
        state = order[0]
        for other in order[1:]:
            state = state.merge(other)
        results.add(state.canonical())
    assert len(results) == 1
    merged = ReplicaState()
    for r in replicas:
        merged = merged.merge(r)
    assert merged.reservations.live()["machine_room"].liters == 400  # LWW picked newest
    assert merged.ledger.value == 1100


def test_remove_wins_only_over_older_adds() -> None:
    s = ReplicaState()
    s.reservations.reserve(Reservation("or", 100, (10, "hq")))
    s.reservations.remove("or", (20, "hq"))
    assert "or" not in s.reservations.live()
    s.reservations.reserve(Reservation("or", 120, (30, "hq")))
    assert s.reservations.live()["or"].liters == 120


def test_priority_resolver_protects_oiom_where_lww_fails() -> None:
    a, b, _ = _replicas()
    state = a.merge(b)
    grants = {g.consumer: g for g in allocate(state)}
    naive = {g.consumer: g for g in allocate_lww(state)}
    assert grants["oiom"].granted_l == 800
    assert grants["machine_room"].granted_l == 300
    assert naive["oiom"].granted_l < 800
    assert sum(g.granted_l for g in grants.values()) == state.ledger.value


# --- codec -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "encoded"),
    [
        (b"AB", "BB8"),
        (b"Hello!!", "%69 VD92EX0"),
        (b"base-45", "UJCLQE7W581"),
        (b"ietf!", "QED8WEX0"),
    ],
)
def test_base45_matches_rfc_9285_vectors(raw: bytes, encoded: str) -> None:
    assert codec.base45_encode(raw) == encoded
    assert codec.base45_decode(encoded) == raw


def test_payload_roundtrip_and_corruption_detected() -> None:
    payload = run().payload
    data = bytes.fromhex(payload.hex.replace(" ", ""))
    assert len(data) == payload.size_bytes
    assert codec.base45_decode(payload.base45) == data
    assert codec.decode(data).eta_min == 660
    corrupted = bytearray(data)
    corrupted[5] ^= 0x01
    with pytest.raises(ValueError, match="CRC"):
        codec.decode(bytes(corrupted))
    assert payload.qr_version is not None
    assert payload.qr_modules == 17 + 4 * payload.qr_version


# --- backtest --------------------------------------------------------------------------------


def test_backtest_is_deterministic_and_honest() -> None:
    first, second = run_backtest(), run_backtest()
    assert first.outcomes == second.outcomes
    assert len(first.outcomes) >= 8
    assert len(first.misses) >= 1
    assert any("zero-margin" in m for m in first.misses)  # a case where LifeClock loses
    survivable = [o for o in first.outcomes if o.survivable]
    method = sum(o.method_retained for o in survivable) / len(survivable)
    baseline = sum(o.base_retained for o in survivable) / len(survivable)
    assert method > baseline
    assert len(first.outcomes) == len(CASES)


def test_backtest_cli_prints_table_and_misses() -> None:
    lines: list[str] = []
    assert main([], printer=lines.append) == 0
    text = "\n".join(lines)
    assert text == format_markdown(run_backtest())
    assert "| Metric | n | Baseline | LifeClock |" in text
    assert "#### Honest misses" in text


# --- API -------------------------------------------------------------------------------------


def test_registered_in_analyses() -> None:
    assert any(a.pipeline.kind == "lifeclock" for a in ANALYSES)


def test_empty_body_runs_the_full_scenario(client: TestClient) -> None:
    created = client.post("/api/lifeclock-jobs", json={})
    assert created.status_code == 202
    job = client.get(f"/api/lifeclock-jobs/{created.json()['id']}").json()
    assert job["state"] == "done", job["error"]
    assert [s["key"] for s in job["steps"]] == list(LifeClockPipeline.steps)
    assert {s["state"] for s in job["steps"]} == {"done"}
    assert job["result"]["alert"]["eta_after_min"] == 660
    assert job["result"]["sync"]["oiom_protected"] is True
    again = client.post("/api/lifeclock-jobs", json=LifeClockRequest().model_dump()).json()
    assert again["id"] == job["id"]


@pytest.mark.parametrize("body", [{"fuel_l": -1}, {"alert_sources": 99}, {"convoy_eta_min": 1}])
def test_rejects_bad_requests(client: TestClient, body: dict) -> None:
    assert client.post("/api/lifeclock-jobs", json=body).status_code == 422


def test_unknown_job_is_404(client: TestClient) -> None:
    assert client.get("/api/lifeclock-jobs/missing").status_code == 404
