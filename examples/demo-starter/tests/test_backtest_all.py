import importlib
from pathlib import Path

from demo_api import backtest_all
from demo_api.backtest_all import SUITES, Suite, main

ANALYSES = Path(backtest_all.__file__).parent / "analyses"


def test_combined_runner_covers_sample_and_every_demo_backtest() -> None:
    demos = {p.parent.name for p in ANALYSES.glob("*/backtest.py")}
    modules = [suite.module for suite in SUITES]

    idea_tests = {p.parent.parent.name for p in ANALYSES.glob("*/backtest/__main__.py")}

    assert len(SUITES) == 13
    assert modules[0] == "demo_api.backtest"
    assert set(modules[1:]) == {f"demo_api.analyses.{d}.backtest" for d in demos | idea_tests}
    assert demos == {"tarczapass", "lifeclock", "pulsegrid", "aegisdispatch"}
    assert idea_tests == {
        "pieczec",
        "reachcheck",
        "pukpuk",
        "lifeclock_drill",
        "handoff",
        "floodroute",
        "floodmap",
        "coverage",
    }
    for module in modules:
        assert callable(importlib.import_module(module).main)


def test_runs_every_suite_with_headings_and_fails_if_any_fails() -> None:
    ran: list[str] = []
    lines: list[str] = []

    def runner(suite: Suite) -> int:
        ran.append(suite.module)
        return 3 if suite.name == "PulseGrid" else 0

    assert main(runner=runner, printer=lines.append) == 1
    assert ran == [suite.module for suite in SUITES]
    output = "\n".join(lines)
    for suite in SUITES:
        assert suite.name in output
    assert "FAILED 1/13 backtests: PulseGrid (exit 3)" in output


def test_passes_when_every_suite_passes() -> None:
    lines: list[str] = []
    assert main(runner=lambda _: 0, printer=lines.append) == 0
    assert lines[-1] == "All 13 backtests passed."
