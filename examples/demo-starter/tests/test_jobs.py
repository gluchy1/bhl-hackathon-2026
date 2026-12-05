from collections.abc import Callable
from concurrent.futures import Executor, Future
from pathlib import Path
from typing import ClassVar

from pydantic import BaseModel

from demo_api.jobs import JobStore


class Echo(BaseModel):
    text: str


class EchoPipeline:
    steps: ClassVar[dict[str, str]] = {"one": "Step one", "two": "Step two"}

    def __init__(self, kind: str) -> None:
        self.kind = kind

    def run(self, request: Echo, out_dir: Path, on_step: Callable[[str], None]) -> Echo:
        for key in self.steps:
            on_step(key)
        (out_dir / "out.txt").write_text(request.text, encoding="utf-8")
        return request


class HeldExecutor(Executor):
    """Accepts jobs but never starts them, simulating a saturated worker pool."""

    def submit(self, fn, /, *args, **kwargs) -> Future:
        return Future()


def test_jobs_run_inline_under_their_kind_dir(tmp_path: Path) -> None:
    store = JobStore(tmp_path, [EchoPipeline("a")], workers=0)
    job = store.submit("a", Echo(text="hi"))
    assert job.state == "done"
    assert job.result == Echo(text="hi")
    assert [s.state for s in job.steps] == ["done", "done"]
    assert (tmp_path / "a" / "out.txt").read_text(encoding="utf-8") == "hi"


def test_job_ids_are_namespaced_by_kind(tmp_path: Path) -> None:
    store = JobStore(tmp_path, [EchoPipeline("a"), EchoPipeline("b")], workers=0)
    a, b = store.submit("a", Echo(text="hi")), store.submit("b", Echo(text="hi"))
    assert a.id != b.id
    assert store.get("a", a.id) is not None
    assert store.get("b", a.id) is None


def test_snapshots_do_not_change_under_the_caller(tmp_path: Path) -> None:
    store = JobStore(tmp_path, [EchoPipeline("a")], executor=HeldExecutor())
    job = store.submit("a", Echo(text="hi"))
    job.steps[0].state = "failed"
    snapshot = store.get("a", job.id)
    assert snapshot is not None
    assert snapshot.steps[0].state == "pending"


def test_shutdown_cancels_queued_jobs(tmp_path: Path) -> None:
    executor = HeldExecutor()
    store = JobStore(tmp_path, [EchoPipeline("a")], executor=executor)
    store.submit("a", Echo(text="hi"))
    (future,) = store._pending
    store.shutdown()
    assert future.cancelled()
