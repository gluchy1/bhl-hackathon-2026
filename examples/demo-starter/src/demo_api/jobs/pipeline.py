"""Contract between the generic job runner and an analysis plugin."""

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel


class Pipeline[Req: BaseModel, Res: BaseModel](Protocol):
    @property
    def kind(self) -> str:
        """Names the job-id namespace and output cache dir `<data_dir>/<kind>/`."""
        ...

    @property
    def steps(self) -> dict[str, str]:
        """Step key -> UI label in execution order."""
        ...

    def run(self, request: Req, out_dir: Path, on_step: Callable[[str], None]) -> Res:
        """Execute the analysis, writing any cached files under `out_dir`. Call `on_step(key)` as
        each step begins. Raising ValueError/LookupError/RuntimeError surfaces the message to the
        UI; unexpected exceptions are logged and replaced with a generic error."""
        ...
