"""Routes for submitting and polling LifeClock jobs."""

from fastapi import APIRouter, HTTPException

from demo_api.analyses.lifeclock.models import LifeClockJob, LifeClockRequest
from demo_api.analyses.lifeclock.pipeline import LifeClockPipeline
from demo_api.dependencies import JobsDep
from demo_api.jobs import Job

router = APIRouter(prefix="/lifeclock-jobs", tags=["lifeclock"])


@router.post("", status_code=202)
def create_lifeclock_job(request: LifeClockRequest, jobs: JobsDep) -> LifeClockJob:
    return _to_model(jobs.submit(LifeClockPipeline.kind, request))


@router.get("/{job_id}")
def get_lifeclock_job(job_id: str, jobs: JobsDep) -> LifeClockJob:
    job = jobs.get(LifeClockPipeline.kind, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown lifeclock job {job_id!r}")
    return _to_model(job)


def _to_model(job: Job) -> LifeClockJob:
    return LifeClockJob(
        id=job.id,
        state=job.state,
        steps=job.steps,
        error=job.error,
        request=job.request,
        result=job.result,
    )
