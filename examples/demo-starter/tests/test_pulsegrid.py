import heapq
import math
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demo_api.analyses import Analysis
from demo_api.analyses.pulsegrid import backtest
from demo_api.analyses.pulsegrid import engine as E
from demo_api.analyses.pulsegrid.models import Load, PulseGridRequest, TabletAction
from demo_api.analyses.pulsegrid.pipeline import PulseGridPipeline, analyze
from demo_api.analyses.pulsegrid.router import router as pulsegrid_router
from demo_api.analyses.pulsegrid.scenarios import DEFAULT_LOADS, DEPOT, HOSPITAL, bot_burst
from demo_api.main import create_app
from demo_api.settings import Settings


@pytest.fixture(scope="module")
def story():
    return analyze(PulseGridRequest())


def test_default_story_goes_from_critical_to_safe(story) -> None:
    assert story.beacon_before == "critical"
    assert story.ttz_before_min == pytest.approx(300.0)
    assert story.eta_min is not None and story.ttz_before_min < story.eta_min
    assert story.beacon_after == "safe"
    assert story.ttz_replan_min >= story.target_min
    # group 2 loads are never shed at any stage
    for ld in story.loads:
        if ld.group == 2:
            assert ld.on_plan and ld.on_merged and ld.on_replan


def test_trust_engine_rejects_bot_burst_but_keeps_real_flood(story) -> None:
    by_edge = {a.edge: a for a in story.alerts}
    flood = by_edge["Wybrzeże Kościuszkowskie (podjazd)"]
    spam = by_edge["Most Świętokrzyski"]
    assert flood.verified and flood.distinct_devices == 4
    assert spam.burst and not spam.verified and spam.naive_verified
    states = {e.label: e.state for e in story.edges}
    assert states["Wybrzeże Kościuszkowskie (podjazd)"] == "blocked"
    assert states["Most Świętokrzyski"] == "rejected_claim"
    assert "Most Świętokrzyski – zach." in story.route.labels
    assert story.naive_eta_min is not None and story.naive_eta_min > story.eta_min


def test_packets_are_small_roundtrip_and_fit_small_qr(story) -> None:
    assert {p.replica for p in story.packets} == {"hq", "maszynownia", "oiom"}
    for p in story.packets:
        assert p.bytes < 90 and p.json_bytes > 5 * p.bytes
        assert p.roundtrip_ok and p.qr_version <= 3
    assert story.total_packet_bytes == sum(p.bytes for p in story.packets)


def test_merge_conflicts_favour_oiom_and_converge(story) -> None:
    alloc = {a.target: a for a in story.allocations}
    assert alloc["OIOM"].granted_l == 250 and alloc["OIOM"].fifo_granted_l < 250
    assert story.reserve_available_l == 350
    kinds = {(c.kind, c.target) for c in story.conflicts}
    assert ("lww", "Windy") in kinds
    assert story.converged and story.merge_orders_checked == 7
    windy = next(ld for ld in story.loads if ld.name == "Windy")
    assert not windy.on_plan and windy.on_merged and windy.on_replan


def test_codec_rejects_corruption() -> None:
    ops = [E.Op(10, 1, 1, "stock", 0, -40), E.Op(20, 1, 2, "route", 0, 0, (0, 4, 5))]
    raw = E.encode_packet(1, ops)
    assert E.decode_packet(raw) == ops
    assert E.unbase45(E.base45(raw)) == raw
    broken = bytearray(raw)
    broken[3] ^= 0xFF
    with pytest.raises(ValueError, match="CRC"):
        E.decode_packet(bytes(broken))


def test_group2_switch_off_is_rejected_by_merge() -> None:
    loads = DEFAULT_LOADS
    off = E.Op(100, 1, 1, "load_off", 0, 0)  # OIOM
    state = E.merge([[off]], loads)
    assert state.loads_on["OIOM"] is True
    assert state.conflicts[0][0] == "guard"


def test_solver_monotonic_and_no_route_sheds_everything() -> None:
    loads = DEFAULT_LOADS
    on = {ld.name for ld in loads}
    ttzs = []
    for target in (200, 300, 400, 500):
        keep = E.plan_shedding(loads, on, 440, 400, target)
        ttzs.append(E.time_to_zero_min(440, E.load_kw(loads, keep), 400))
    assert ttzs == sorted(ttzs)
    keep = E.plan_shedding(loads, on, 440, 400, None)
    assert keep == {ld.name for ld in loads if ld.group == 2}


def _dijkstra_km(blocked: set[int]) -> float:
    dist = {DEPOT: 0.0}
    heap = [(0.0, DEPOT)]
    while heap:
        d, node = heapq.heappop(heap)
        if node == HOSPITAL:
            return d
        if d > dist[node]:
            continue
        for eid, (a, b, _) in enumerate(E.EDGES):
            if eid in blocked or node not in (a, b):
                continue
            nxt = b if node == a else a
            nd = d + E.edge_km(eid)
            if nd < dist.get(nxt, math.inf):
                dist[nxt] = nd
                heapq.heappush(heap, (nd, nxt))
    return math.inf


@pytest.mark.parametrize("blocked", [set(), {4}, {4, 6}, {3, 6, 11}])
def test_astar_matches_dijkstra(blocked: set[int]) -> None:
    route = E.astar(DEPOT, HOSPITAL, blocked)
    assert route.km == pytest.approx(_dijkstra_km(blocked), abs=1e-3)
    assert route.nodes[0] == DEPOT and route.nodes[-1] == HOSPITAL


def test_astar_reports_no_route_when_cut_off() -> None:
    assert not E.astar(DEPOT, HOSPITAL, {5, 13}).found


def test_slow_drip_spam_is_an_acknowledged_false_positive() -> None:
    reports = bot_burst("x", 3, 0, 5, 300)
    clusters = E.cluster_reports(reports)
    assert not clusters[0].burst
    assert E.trusted_blocks(clusters, 1.0) == {3}


def test_custom_request_validation() -> None:
    bad = PulseGridRequest(
        loads=[Load(name="A", kw=1, group=0)],
        tablet_actions=[TabletAction(replica="oiom", t_s=1, action="load_on", target="Nope")],
    )
    with pytest.raises(ValueError, match="unknown load"):
        analyze(bad)


def test_backtest_runs_and_reports_misses() -> None:
    lines: list[str] = []
    assert backtest.main([], printer=lines.append) == 0
    out = "\n".join(lines)
    assert "| PulseGrid | 10 |" in out
    assert "Honest misses:" in out and "citizen_only_flood" in out
    base, cand = backtest.evaluate(backtest.default_cases())
    assert sum(o.survived for o in cand.outcomes) >= sum(o.survived for o in base.outcomes)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    config = Settings(data_dir=tmp_path, workers=0, web_dist=tmp_path / "no-dist")
    app = create_app(config, analyses=[Analysis(PulseGridPipeline(), pulsegrid_router)])
    with TestClient(app) as c:
        yield c


def test_api_runs_default_scenario_with_empty_body(client: TestClient) -> None:
    created = client.post("/api/pulsegrid-jobs", json={})
    assert created.status_code == 202
    job = client.get(f"/api/pulsegrid-jobs/{created.json()['id']}").json()
    assert job["state"] == "done", job["error"]
    assert job["result"]["beacon_after"] == "safe"
    assert job["result"]["cached"] is False
    again = client.post("/api/pulsegrid-jobs", json={}).json()
    assert again["id"] == created.json()["id"]


def test_api_rejects_bad_input_and_unknown_job(client: TestClient) -> None:
    assert client.post("/api/pulsegrid-jobs", json={"fuel_l": -1}).status_code == 422
    assert client.post("/api/pulsegrid-jobs", json={"scenario": "nope"}).status_code == 422
    assert client.get("/api/pulsegrid-jobs/missing").status_code == 404
