import json
from base64 import urlsafe_b64decode
from itertools import combinations, permutations
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demo_api.analyses.aegisdispatch.backtest import cases, evaluate, main
from demo_api.analyses.aegisdispatch.courier import decode, encode, merge
from demo_api.analyses.aegisdispatch.models import AegisDispatchRequest, RoadUpdate
from demo_api.analyses.aegisdispatch.pipeline import AegisDispatchPipeline
from demo_api.analyses.aegisdispatch.routing import find_route
from demo_api.analyses.aegisdispatch.scenario import DETOUR, FLOOD, MAP, ROAD, burst, report
from demo_api.analyses.aegisdispatch.trust import assess
from demo_api.main import create_app
from demo_api.settings import Settings


def test_default_exercise_reroutes_and_syncs(tmp_path: Path) -> None:
    steps: list[str] = []
    pipeline = AegisDispatchPipeline()
    request = AegisDispatchRequest()
    result = pipeline.run(request, tmp_path, steps.append)
    assert steps == list(pipeline.steps)
    assert result == pipeline.run(request, tmp_path, lambda _: None)
    assert result.reports_received == request.burst_reports + 2
    clusters = {cluster.road_id: cluster for cluster in result.clusters}
    spam = clusters[DETOUR]
    assert (spam.unique_sources, spam.duplicates, spam.burst_sources, spam.score) == (6, 18, 6, 0)
    assert not spam.confirmed
    assert clusters[FLOOD].field_verified and clusters[FLOOD].confirmed
    assert result.dispatch_route is not None
    assert FLOOD in result.initial_route.road_ids
    assert FLOOD not in result.dispatch_route.road_ids and DETOUR in result.dispatch_route.road_ids
    assert result.dispatch_route.seconds > result.initial_route.seconds
    assert result.receiver_route == result.initial_route
    assert result.merged_route == result.dispatch_route
    assert result.merged_updates == result.dispatch_updates
    assert result.receiver_updates[0].clock > result.merged_updates[0].clock

    packet = result.courier
    wire = bytes.fromhex(packet.hex)
    assert wire == urlsafe_b64decode(packet.base64url + "=" * (-len(packet.base64url) % 4))
    assert decode(wire, set(ROAD)) == result.dispatch_updates
    same_records = json.dumps(
        [u.model_dump() for u in result.dispatch_updates], separators=(",", ":")
    )
    assert packet.binary_bytes == len(wire) == 7
    assert packet.json_bytes == len(same_records.encode()) > len(wire)


def test_both_corridors_closed(tmp_path: Path) -> None:
    result = AegisDispatchPipeline().run(
        AegisDispatchRequest(scenario="no_detour", burst_reports=4), tmp_path, lambda _: None
    )
    assert result.reports_received == 7
    assert {u.road_id for u in result.merged_updates} == {FLOOD, DETOUR}
    assert result.dispatch_route is result.merged_route is None
    assert result.receiver_route is not None
    assert result.courier.binary_bytes == 12


def test_clusters_respect_distance_time_and_source() -> None:
    reports = [
        *burst(FLOOD, 20),
        report(FLOOD, "patrol", 10, field=True),
        report(FLOOD, "far", 12, offset=0.001),
        report(FLOOD, "late", 121),
    ]
    clusters = assess(reports)
    assert clusters == assess(list(reversed(reports)))
    assert len(clusters) == 3
    trusted, far, late = clusters
    assert trusted.report_count == 21 and trusted.score == 4 and trusted.confirmed
    assert all(c.score == 1 and not c.confirmed for c in (far, late))


def test_a_star_matches_zero_heuristic_and_respects_the_one_way_start() -> None:
    zero_heuristic = MAP.model_copy(update={"max_speed_mps": 1e9})
    for size in (0, 1, 2):
        for roads in combinations(ROAD, size):
            route = find_route(MAP, set(roads))
            oracle = find_route(zero_heuristic, set(roads))
            assert (route.seconds if route else None) == (oracle.seconds if oracle else None)
    reversed_trip = MAP.model_copy(update={"origin": MAP.hospital, "hospital": MAP.origin})
    assert find_route(reversed_trip, set()) is None


def test_join_converges_and_field_can_reopen() -> None:
    close = RoadUpdate(road_id=FLOOD, blocked=True, authority=1, replica=1, clock=5)
    local = RoadUpdate(road_id=FLOOD, blocked=False, authority=0, replica=2, clock=10)
    concurrent = close.model_copy(update={"blocked": False, "replica": 3})
    other_road = close.model_copy(update={"road_id": DETOUR})
    for first, second, third in permutations(([close], [local, other_road], [concurrent])):
        assert merge(first, second, third, first) == [close, other_road]
        assert merge(merge(first, second), third) == merge(first, merge(second, third))
    reopen = close.model_copy(update={"blocked": False, "clock": 6})
    assert merge([close, local, reopen]) == [reopen]
    assert decode(encode([local, close, other_road]), set(ROAD)) == [close, other_road]


@pytest.mark.parametrize(
    "hex_wire",
    [
        "",
        "0200",
        "0101",
        "0101ff03010001",
        "010105ff010001",
        "01010503000001",
        "01010503010000",
        "010205030100010503010002",
    ],
)
def test_rejects_bad_wire(hex_wire: str) -> None:
    with pytest.raises(ValueError, match="Invalid courier"):
        decode(bytes.fromhex(hex_wire), set(ROAD))


def test_backtest_reports_benefits_and_losses(capsys: pytest.CaptureFixture[str]) -> None:
    corpus = cases()
    baseline, candidate, misses = evaluate(corpus)
    assert len(corpus) == 11
    assert candidate.false_closures < baseline.false_closures
    assert candidate.unsafe_routes > baseline.unsafe_routes == 0
    assert len(misses) == 5
    main()
    output = capsys.readouterr().out
    assert "| First report closes road | 11 | 5 | 0 | 9 | 0 | 1 |" in output
    assert "| Trust engine | 11 | 2 | 3 | 7 | 3 | 0 |" in output
    assert "### Honest misses" in output
    assert all(f"- {miss}" in output for miss in misses)


def test_api_accepts_missing_and_empty_body(tmp_path: Path) -> None:
    app = create_app(Settings(data_dir=tmp_path, workers=0, web_dist=tmp_path / "no-dist"))
    with TestClient(app) as client:
        missing = client.post("/api/aegisdispatch-jobs")
        empty = client.post("/api/aegisdispatch-jobs", json={})
        assert missing.status_code == empty.status_code == 202
        job_id = missing.json()["id"]
        assert empty.json()["id"] == job_id
        response = client.get(f"/api/aegisdispatch-jobs/{job_id}")
        assert response.status_code == 200
        job = response.json()
        assert job["request"] == {"scenario": "flood", "burst_reports": 24}
        assert job["state"] == "done", job["error"]
        assert {step["state"] for step in job["steps"]} == {"done"}
        assert job["result"]["merged_route"] == job["result"]["dispatch_route"]
        assert job["result"]["courier"]["binary_bytes"] == 7
        assert client.get("/api/aegisdispatch-jobs/missing").status_code == 404
        for payload in ({"scenario": "invalid"}, {"burst_reports": 61}, {"burst_reports": "24"}):
            assert client.post("/api/aegisdispatch-jobs", json=payload).status_code == 422
