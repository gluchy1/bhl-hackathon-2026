"""Models shared by every analysis. The frontend's typed client is generated from the routes'
models (`mise run gen`); each analysis keeps its own models in `analyses/<kind>/models.py`."""

from typing import Literal

from pydantic import BaseModel

JobState = Literal["queued", "running", "done", "failed"]
StepState = Literal["pending", "running", "done", "failed"]


class JobStep(BaseModel):
    key: str
    label: str
    state: StepState


class JobBase(BaseModel):
    """Progress of one background job. Each analysis subclasses it with typed `request` and
    `result`, keeping the OpenAPI schema flat without generic wrapper names."""

    id: str
    state: JobState
    steps: list[JobStep]
    error: str | None
