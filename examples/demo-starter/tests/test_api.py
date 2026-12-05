from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from demo_api.analyses import Analysis
from demo_api.analyses.sample.models import SampleRequest, SampleResult
from demo_api.analyses.sample.pipeline import SamplePipeline
from demo_api.analyses.sample.router import router as sample_router
from demo_api.main import create_app
from demo_api.settings import Settings
from demo_api.spa import _is_navigation

REQUEST = {
    "text": "Rapid prototyping lets teams test multiple hackathon ideas with real metrics.",
    "mode": "quick",
    "min_word_length": 4,
}


class FailingSample:
    """Runs sample steps up to `stop` (or all steps if None), then raises `err`."""

    kind = "sample"
    steps = SamplePipeline.steps

    def __init__(self, err: Exception, stop: str | None = None) -> None:
        self.err, self.stop, self.runs = err, stop, 0

    def run(
        self,
        request: SampleRequest,
        out_dir: Path,
        on_step: Callable[[str], None],
    ) -> SampleResult:
        self.runs += 1
        for key in self.steps:
            on_step(key)
            if key == self.stop:
                break
        raise self.err


MakeClient = Callable[..., TestClient]


@pytest.fixture
def make_client(tmp_path: Path) -> Iterator[MakeClient]:
    with ExitStack() as stack:

        def make(*pipelines, web_dist: Path | None = None) -> TestClient:
            config = Settings(
                data_dir=tmp_path,
                workers=0,
                web_dist=web_dist or tmp_path / "no-dist",
            )
            active = pipelines or (SamplePipeline(),)
            app = create_app(config, analyses=[Analysis(p, sample_router) for p in active])
            return stack.enter_context(TestClient(app))

        yield make


@pytest.fixture
def client(make_client: MakeClient) -> TestClient:
    return make_client()


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_sample_job_runs_and_caches_on_disk(make_client: MakeClient) -> None:
    first_client = make_client()
    created = first_client.post("/api/sample-jobs", json=REQUEST)
    assert created.status_code == 202
    job = first_client.get(f"/api/sample-jobs/{created.json()['id']}").json()
    assert job["state"] == "done", job["error"]
    assert {s["state"] for s in job["steps"]} == {"done"}
    assert job["result"]["word_count"] == 11
    assert job["result"]["cached"] is False
    assert len(job["result"]["top_terms"]) > 0

    # A fresh app (simulating a server restart) hits the disk cache in data_dir/sample/
    restarted_client = make_client()
    rerun = restarted_client.post("/api/sample-jobs", json=REQUEST).json()
    assert rerun["state"] == "done"
    assert rerun["result"]["cached"] is True


def test_same_request_returns_same_job(client: TestClient) -> None:
    first = client.post("/api/sample-jobs", json=REQUEST).json()
    second = client.post("/api/sample-jobs", json=REQUEST).json()
    assert first["id"] == second["id"]


def test_failure_is_reported(make_client: MakeClient) -> None:
    client = make_client(FailingSample(ValueError("input text is empty"), "validate"))
    job = client.post("/api/sample-jobs", json=REQUEST).json()
    assert job["state"] == "failed"
    assert job["error"] == "input text is empty"
    assert [s["state"] for s in job["steps"]] == ["failed", "pending", "pending"]


@pytest.mark.parametrize("err", [TypeError("/srv/secret/path"), KeyError("/srv/secret/path")])
def test_unexpected_errors_stay_in_the_log(make_client: MakeClient, err: Exception) -> None:
    client = make_client(FailingSample(err))
    error = client.post("/api/sample-jobs", json=REQUEST).json()["error"]
    assert error == "processing failed; the server log has the details"


def test_failed_job_reruns(make_client: MakeClient) -> None:
    pipeline = FailingSample(RuntimeError("upstream timeout"))
    client = make_client(pipeline)
    first = client.post("/api/sample-jobs", json=REQUEST).json()
    second = client.post("/api/sample-jobs", json=REQUEST).json()
    assert first["id"] == second["id"]
    assert pipeline.runs == 2


@pytest.mark.parametrize(
    "body",
    [
        {"text": "hi", "mode": "quick", "min_word_length": 4},
        {"text": "valid text here", "mode": "unknown", "min_word_length": 4},
        {"text": "valid text here", "mode": "quick", "min_word_length": 99},
    ],
)
def test_rejects_bad_requests(client: TestClient, body: dict) -> None:
    assert client.post("/api/sample-jobs", json=body).status_code == 422


def test_non_finite_input_is_422(client: TestClient) -> None:
    body = '{"text": "hello world", "mode": "quick", "min_word_length": Infinity}'
    response = client.post(
        "/api/sample-jobs", content=body, headers={"content-type": "application/json"}
    )
    assert response.status_code == 422


def test_unknown_job_is_404(client: TestClient) -> None:
    assert client.get("/api/sample-jobs/missing").status_code == 404


def test_spa_falls_back_only_for_page_navigations(make_client: MakeClient, tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>app</html>", encoding="utf-8")
    client = make_client(web_dist=dist)
    html = {"accept": "text/html"}
    assert client.get("/some/page", headers=html).text == "<html>app</html>"
    for path in ("/api", "/api/", "/api/nope", "/assets/old-chunk.js"):
        assert client.get(path, headers=html).status_code == 404, path
    assert client.get("/some/page", headers={"accept": "*/*"}).status_code == 404


@pytest.mark.parametrize("path", ["api", "api\\nope", "assets\\old-chunk.js", "api/nope"])
def test_spa_never_treats_api_or_asset_paths_as_navigation(path: str) -> None:
    # Windows StaticFiles paths use backslashes; cover them on every OS.
    scope = {"headers": [(b"accept", b"text/html")]}
    assert not _is_navigation(path, scope)
