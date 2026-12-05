"""TarczaPass pipeline: offline vouchers, reconnect clearing, and SafeRoster family lookup."""

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

from demo_api.analyses.tarczapass.engine import scenario_from_request, simulate
from demo_api.analyses.tarczapass.models import TarczaPassRequest, TarczaPassResult


class TarczaPassPipeline:
    kind: ClassVar[str] = "tarczapass"
    steps: ClassVar[dict[str, str]] = {
        "provision": "Bank signs vouchers & passes (online, day before)",
        "offline_pos": "Airplane mode: tills verify Ed25519 offline",
        "clearing": "Reconnect: CRDT merge & double-spend clearing",
        "roster": "SafeRoster: Bloom check-in, OR-merge, family lookup",
    }

    def run(
        self,
        request: TarczaPassRequest,
        out_dir: Path,
        on_step: Callable[[str], None],
    ) -> TarczaPassResult:
        on_step("provision")
        cache_key = hashlib.sha256(request.model_dump_json().encode()).hexdigest()[:16]
        cache_file = out_dir / f"{cache_key}.json"
        if cache_file.is_file():
            payload = json.loads(cache_file.read_text(encoding="utf-8"))
            payload["cached"] = True
            return TarczaPassResult.model_validate(payload)

        scenario = scenario_from_request(request)
        result = simulate(scenario, on_step).result
        if not result.merge_converged:
            raise RuntimeError("CRDT merge diverged across arrival orders")
        cache_file.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        return result
