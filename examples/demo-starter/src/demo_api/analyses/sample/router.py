"""Routes for submitting and polling sample analysis jobs."""

from fastapi import APIRouter, HTTPException

from demo_api.analyses.sample.models import SampleJob, SampleRequest
from demo_api.analyses.sample.pipeline import SamplePipeline
from demo_api.dependencies import JobsDep
from demo_api.jobs import Job

router = APIRouter(prefix="/sample-jobs", tags=["sample"])


@router.post("", status_code=202)
def create_sample_job(request: SampleRequest, jobs: JobsDep) -> SampleJob:
    return _to_model(jobs.submit(SamplePipeline.kind, request))


@router.get("/{job_id}")
def get_sample_job(job_id: str, jobs: JobsDep) -> SampleJob:
    job = jobs.get(SamplePipeline.kind, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Unknown sample job {job_id!r}")
    return _to_model(job)


def _to_model(job: Job) -> SampleJob:
    return SampleJob(
        id=job.id,
        state=job.state,
        steps=job.steps,
        error=job.error,
        request=job.request,
        result=job.result,
    )
