"""Runtime configuration loaded from environment variables (mise loads root .env)."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DEMO_", validate_by_name=True)

    data_dir: Path = Field(
        ROOT / "data" / "processed",
        description="Each analysis writes cached artifacts under <data_dir>/<kind>/",
    )
    web_dist: Path = Field(
        ROOT / "web" / "dist",
        description="Built frontend directory, served from / when present",
    )
    workers: int = Field(2, ge=0, description="Background job threads; 0 runs jobs inline (tests)")
