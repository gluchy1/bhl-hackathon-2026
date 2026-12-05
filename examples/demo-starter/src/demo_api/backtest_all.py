"""Run every offline backtest (sample + each demo) under one command.

Each suite runs as its own `python -m <module>` subprocess so one crash cannot hide the others;
the process exits non-zero when any suite fails. Run with `mise run backtest`.
"""

import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Suite:
    name: str
    module: str


SUITES: tuple[Suite, ...] = (
    Suite("Sample Analyzer", "demo_api.backtest"),
    Suite("TarczaPass", "demo_api.analyses.tarczapass.backtest"),
    Suite("LifeClock Pro + Convoy Link", "demo_api.analyses.lifeclock.backtest"),
    Suite("PulseGrid", "demo_api.analyses.pulsegrid.backtest"),
    Suite("AegisDispatch", "demo_api.analyses.aegisdispatch.backtest"),
    Suite("Idea test: Pieczęć", "demo_api.analyses.pieczec.backtest"),
    Suite("Idea test: ReachCheck", "demo_api.analyses.reachcheck.backtest"),
    Suite("Idea test: PukPuk", "demo_api.analyses.pukpuk.backtest"),
    Suite("Idea test: LifeClock Drill", "demo_api.analyses.lifeclock_drill.backtest"),
    Suite("Idea test: Handoff", "demo_api.analyses.handoff.backtest"),
    Suite("Idea test: FloodRoute", "demo_api.analyses.floodroute.backtest"),
    Suite("Idea test: FloodMap", "demo_api.analyses.floodmap.backtest"),
    Suite("Idea test: Coverage", "demo_api.analyses.coverage.backtest"),
)

type Runner = Callable[[Suite], int]


def run_module(suite: Suite) -> int:
    """Run one suite in a fresh interpreter, streaming its output; return its exit code."""
    sys.stdout.flush()
    return subprocess.run([sys.executable, "-m", suite.module], check=False).returncode


def main(
    suites: Sequence[Suite] = SUITES,
    *,
    runner: Runner = run_module,
    printer: Callable[[str], object] = print,
) -> int:
    failed: list[str] = []
    for index, suite in enumerate(suites, start=1):
        printer(f"\n{'=' * 72}\n# [{index}/{len(suites)}] {suite.name} — python -m {suite.module}")
        printer(f"{'=' * 72}\n")
        code = runner(suite)
        if code != 0:
            failed.append(f"{suite.name} (exit {code})")

    printer(f"\n{'=' * 72}")
    if failed:
        printer(f"FAILED {len(failed)}/{len(suites)} backtests: {', '.join(failed)}")
        return 1
    printer(f"All {len(suites)} backtests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
