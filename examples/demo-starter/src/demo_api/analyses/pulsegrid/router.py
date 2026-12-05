"""Routes for submitting and polling PulseGrid jobs."""

from fastapi import APIRouter, HTTPException

from demo_api.analyses.pulsegrid.models import PulseGridJob, PulseGridRequest
from demo_api.analyses.pulsegrid.pipeline import PulseGridPipeline
from demo_api.dependencies import JobsDep
from demo_api.jobs import Job

router = APIRouter(prefix="/pulsegrid-jobs", tags=["pulsegrid"])


@router.post("", status_code=202)
def create_pulsegrid_job(request: PulseGridRequest, jobs: JobsDep) -> PulseGridJob:
    return _to_model(jobs.submit(PulseGridPipeline.kind, request))


@router.get("/{job_id}")
def get_pulsegrid_job(job_id: str, jobs: JobsDep) -> PulseGridJob:
    job = jobs.get(PulseGridPipeline.kind, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown pulsegrid job {job_id!r}")
    return _to_model(job)


def _to_model(job: Job) -> PulseGridJob:
    return PulseGridJob(
        id=job.id,
        state=job.state,
        steps=job.steps,
        error=job.error,
        request=job.request,
        result=job.result,
    )
