"""Per-app dependencies read from `app.state` so tests can build isolated apps."""

from typing import Annotated

from fastapi import Depends, Request

from demo_api.jobs import JobStore
from demo_api.settings import Settings


def get_jobs(request: Request) -> JobStore:
    return request.app.state.jobs


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


JobsDep = Annotated[JobStore, Depends(get_jobs)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
