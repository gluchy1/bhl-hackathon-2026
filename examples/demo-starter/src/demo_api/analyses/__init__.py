"""Registry of every analysis plugin exposed by the API.

Adding a new idea/demo means creating a package under `analyses/<kind>/` (models, pipeline,
router) and appending one `Analysis(...)` entry to `ANALYSES` below.
"""

from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter

from demo_api.analyses import aegisdispatch
from demo_api.analyses.sample.pipeline import SamplePipeline
from demo_api.analyses.sample.router import router as sample_router
from demo_api.analyses.tarczapass.pipeline import TarczaPassPipeline
from demo_api.analyses.tarczapass.router import router as tarczapass_router
from demo_api.jobs import Pipeline


@dataclass(frozen=True)
class Analysis:
    """Pairs a background pipeline with the router that submits and reads its jobs."""

    pipeline: Pipeline[Any, Any]
    router: APIRouter


ANALYSES: list[Analysis] = [
    Analysis(aegisdispatch.AegisDispatchPipeline(), aegisdispatch.router),
    Analysis(SamplePipeline(), sample_router),
    Analysis(TarczaPassPipeline(), tarczapass_router),
]
