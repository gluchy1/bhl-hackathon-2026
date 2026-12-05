from typing import Annotated

from fastapi import APIRouter, Body, HTTPException

from demo_api.dependencies import JobsDep
from demo_api.jobs import Job

from .models import AegisDispatchJob, AegisDispatchRequest
from .pipeline import AegisDispatchPipeline

router = APIRouter(prefix="/aegisdispatch-jobs", tags=["aegisdispatch"])


@router.post("", status_code=202)
def create_aegisdispatch_job(
    jobs: JobsDep,
    request: Annotated[AegisDispatchRequest, Body(default_factory=AegisDispatchRequest)],
) -> AegisDispatchJob:
    return _to_model(jobs.submit(AegisDispatchPipeline.kind, request))


@router.get("/{job_id}")
def get_aegisdispatch_job(job_id: str, jobs: JobsDep) -> AegisDispatchJob:
    job = jobs.get(AegisDispatchPipeline.kind, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown AegisDispatch job {job_id!r}")
    return _to_model(job)


def _to_model(job: Job) -> AegisDispatchJob:
    return AegisDispatchJob(
        id=job.id,
        state=job.state,
        steps=job.steps,
        error=job.error,
        request=job.request,
        result=job.result,
    )
