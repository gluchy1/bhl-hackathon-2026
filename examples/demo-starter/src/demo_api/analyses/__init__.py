"""Registry of every analysis plugin exposed by the API.

Adding a new idea/demo means creating a package under `analyses/<kind>/` (models, pipeline,
router) and appending one `Analysis(...)` entry to `ANALYSES` below.
"""

from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter

from demo_api.analyses.pulsegrid.pipeline import PulseGridPipeline
from demo_api.analyses.pulsegrid.router import router as pulsegrid_router
from demo_api.analyses.sample.pipeline import SamplePipeline
from demo_api.analyses.sample.router import router as sample_router
from demo_api.jobs import Pipeline


@dataclass(frozen=True)
class Analysis:
    """Pairs a background pipeline with the router that submits and reads its jobs."""

    pipeline: Pipeline[Any, Any]
    router: APIRouter


ANALYSES: list[Analysis] = [
    Analysis(SamplePipeline(), sample_router),
    Analysis(PulseGridPipeline(), pulsegrid_router),
]
