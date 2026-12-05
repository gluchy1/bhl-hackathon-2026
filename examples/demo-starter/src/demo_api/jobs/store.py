"""Run analysis pipelines in the background and track their progress in memory.

A job's id is a hash of `(kind, request)`, so resubmitting the same request returns the same job,
while a failed job reruns cleanly. After a restart the job reruns too; pipelines can cache their
outputs under `out_dir` (`data/processed/<kind>/`) so reruns return immediately.
"""

import dataclasses
import hashlib
import logging
import threading
from collections.abc import Callable, Collection
from concurrent.futures import Executor, Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from demo_api.jobs.pipeline import Pipeline
from demo_api.models import JobState, JobStep

log = logging.getLogger(__name__)
GENERIC_ERROR = "processing failed; the server log has the details"


@dataclass
class Job:
    """Internal store record; routers map it to their analysis's `JobBase` subclass."""

    id: str
    kind: str
    request: Any
    state: JobState
    steps: list[JobStep]
    error: str | None = None
    result: Any = None


class InlineExecutor(Executor):
    """Runs each job in the submitting thread so tests see the final state without polling."""

    def submit[**P, T](self, fn: Callable[P, T], /, *args: P.args, **kwargs: P.kwargs) -> Future[T]:
        future: Future[T] = Future()
        try:
            future.set_result(fn(*args, **kwargs))
        except BaseException as err:  # noqa: BLE001 - handed to the future like a real pool
            future.set_exception(err)
        return future


class JobStore:
    def __init__(
        self,
        data_dir: Path,
        pipelines: Collection[Pipeline[Any, Any]],
        *,
        workers: int = 2,
        executor: Executor | None = None,
    ) -> None:
        self.data_dir = data_dir
        kinds = [p.kind for p in pipelines]
        if len(set(kinds)) != len(kinds):
            raise ValueError(f"duplicate pipeline kinds in {kinds}")
        self._pipelines = {p.kind: p for p in pipelines}
        self._jobs: dict[str, Job] = {}
        self._pending: set[Future[None]] = set()
        self._lock = threading.Lock()
        self._owns_executor = executor is None
        if executor is None:
            executor = (
                InlineExecutor()
                if workers == 0
                else ThreadPoolExecutor(max_workers=workers, thread_name_prefix="job")
            )
        self._executor = executor

    def get(self, kind: str, job_id: str) -> Job | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return _snapshot(job) if job and job.kind == kind else None

    def submit(self, kind: str, request: BaseModel) -> Job:
        pipeline = self._pipelines[kind]
        payload = f"{kind}\n{request.model_dump_json()}"
        job_id = hashlib.sha256(payload.encode()).hexdigest()[:12]
        with self._lock:
            job = self._jobs.get(job_id)
            start = job is None or job.state == "failed"
            if start:
                steps = [
                    JobStep(key=k, label=v, state="pending") for k, v in pipeline.steps.items()
                ]
                self._jobs[job_id] = Job(job_id, kind, request, "queued", steps)
        # outside the lock: an inline executor runs the job right here, and it takes the lock
        if start:
            future = self._executor.submit(self._run, job_id)
            with self._lock:
                self._pending.add(future)
            future.add_done_callback(self._forget)
        with self._lock:
            return _snapshot(self._jobs[job_id])

    def shutdown(self) -> None:
        """Cancel queued jobs; running ones finish in their threads."""
        with self._lock:
            pending, self._pending = self._pending, set()
        for future in pending:
            future.cancel()
        if self._owns_executor:
            self._executor.shutdown(wait=False, cancel_futures=True)

    def _forget(self, future: Future[None]) -> None:
        with self._lock:
            self._pending.discard(future)

    def _run(self, job_id: str) -> None:
        job = self._jobs[job_id]
        pipeline = self._pipelines[job.kind]

        def on_step(key: str) -> None:
            with self._lock:
                job.state = "running"
                for step in job.steps:
                    if step.state == "running":
                        step.state = "done"
                    if step.key == key:
                        step.state = "running"

        try:
            out_dir = self.data_dir / job.kind
            out_dir.mkdir(parents=True, exist_ok=True)
            result = pipeline.run(job.request, out_dir, on_step)
        except Exception as err:
            log.exception("%s job %s failed", job.kind, job.id)
            with self._lock:
                job.state, job.error = "failed", _message(err)
                for step in job.steps:
                    if step.state == "running":
                        step.state = "failed"
            return
        with self._lock:
            for step in job.steps:
                step.state = "done"
            job.state, job.result = "done", result


def _snapshot(job: Job) -> Job:
    return dataclasses.replace(job, steps=[step.model_copy() for step in job.steps])


def _message(err: Exception) -> str:
    """User-facing error text. Pipelines raise ValueError, LookupError, or RuntimeError with safe
    messages; KeyError/IndexError and other exceptions stay in the server log."""
    if isinstance(err, (KeyError, IndexError)):
        return GENERIC_ERROR
    if isinstance(err, (LookupError, ValueError, RuntimeError)):
        return str(err)
    return GENERIC_ERROR
