"""Routes for submitting and polling tarczapass analysis jobs."""

from typing import Annotated

from fastapi import APIRouter, Body, HTTPException

from demo_api.analyses.tarczapass.models import TarczaPassJob, TarczaPassRequest
from demo_api.analyses.tarczapass.pipeline import TarczaPassPipeline
from demo_api.dependencies import JobsDep
from demo_api.jobs import Job

DEFAULT_REQUEST = TarczaPassRequest()  # empty POST replays the full 90 s story

router = APIRouter(prefix="/tarczapass-jobs", tags=["tarczapass"])


@router.post("", status_code=202)
def create_tarczapass_job(
    jobs: JobsDep,
    request: Annotated[TarczaPassRequest, Body()] = DEFAULT_REQUEST,
) -> TarczaPassJob:
    return _to_model(jobs.submit(TarczaPassPipeline.kind, request))


@router.get("/{job_id}")
def get_tarczapass_job(job_id: str, jobs: JobsDep) -> TarczaPassJob:
    job = jobs.get(TarczaPassPipeline.kind, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown tarczapass job {job_id!r}")
    return _to_model(job)


def _to_model(job: Job) -> TarczaPassJob:
    return TarczaPassJob(
        id=job.id,
        state=job.state,
        steps=job.steps,
        error=job.error,
        request=job.request,
        result=job.result,
    )
