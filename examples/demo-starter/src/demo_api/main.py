"""FastAPI app wiring: JSON API under /api, built frontend (web/dist) everywhere else."""

from collections.abc import AsyncGenerator, Iterable
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.requests import Request

from demo_api.analyses import ANALYSES, Analysis
from demo_api.jobs import JobStore
from demo_api.routers import health
from demo_api.settings import Settings
from demo_api.spa import SpaFiles


def create_app(
    settings: Settings | None = None,
    analyses: Iterable[Analysis] | None = None,
) -> FastAPI:
    settings = settings or Settings()
    analyses = list(ANALYSES if analyses is None else analyses)
    pipelines = [a.pipeline for a in analyses]

    # threads start here, not at import, so openapi.py can export the schema without them
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.jobs = JobStore(settings.data_dir, pipelines, workers=settings.workers)
        try:
            yield
        finally:
            app.state.jobs.shutdown()

    app = FastAPI(
        title="BHL 2026 Demo Workbench API",
        lifespan=lifespan,
        # operationIds become generated client function names: createSampleJob, ...
        generate_unique_id_function=_operation_id,
    )
    app.state.settings = settings
    app.add_exception_handler(RequestValidationError, _validation_error)

    api = APIRouter(prefix="/api")
    api.include_router(health.router)
    for analysis in analyses:
        api.include_router(analysis.router)
    app.include_router(api)

    if settings.web_dist.is_dir():
        app.mount("/", SpaFiles(directory=settings.web_dist, html=True))
    return app


async def _validation_error(_: Request, err: Exception) -> JSONResponse:
    # FastAPI's default echoes rejected input, and JSON cannot encode NaN or Infinity
    assert isinstance(err, RequestValidationError)
    errors = [{k: v for k, v in e.items() if k != "input"} for e in err.errors()]
    return JSONResponse({"detail": jsonable_encoder(errors)}, status_code=422)


def _operation_id(route: APIRoute) -> str:
    head, *rest = route.name.split("_")
    return head + "".join(w.title() for w in rest)


app = create_app()
