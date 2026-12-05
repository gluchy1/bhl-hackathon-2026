"""Tests for the pre-registered LifeClock red-team suite.

Verifies that the suite runs cleanly and evaluates every pre-registered threshold without asserting
that thresholds pass.
"""

from demo_api.analyses.lifeclock.backtest import (
    evaluate_thresholds,
    main,
    run_backtest,
)
from demo_api.analyses.lifeclock.redteam_cases import (
    REDTEAM_CASES,
    REDTEAM_SPECS,
    THRESHOLDS,
)


def test_redteam_suite_composition_and_thresholds() -> None:
    assert len(REDTEAM_SPECS) >= 12
    assert len(REDTEAM_CASES) == len(REDTEAM_SPECS)
    assert len({spec.case.case_id for spec in REDTEAM_SPECS}) == len(REDTEAM_SPECS)

    categories = [spec.category for spec in REDTEAM_SPECS]
    assert categories.count("typical") >= 3
    assert categories.count("adversarial") >= 4
    assert categories.count("baseline_ok") >= 2

    for spec in REDTEAM_SPECS:
        assert spec.ground_truth.strip()
        assert spec.rationale.strip()

    assert any(t.safety_gate for t in THRESHOLDS)
    assert any(not t.safety_gate for t in THRESHOLDS)


def test_redteam_suite_runs_and_evaluates_every_threshold() -> None:
    first = run_backtest(REDTEAM_CASES)
    second = run_backtest(REDTEAM_CASES)
    assert first.outcomes == second.outcomes
    assert len(first.outcomes) == len(REDTEAM_CASES)

    results = evaluate_thresholds(first, THRESHOLDS)
    assert len(results) == len(THRESHOLDS)
    for threshold, result in zip(THRESHOLDS, results, strict=True):
        assert result.threshold == threshold.name
        assert result.metric == threshold.metric
        assert result.safety_gate == threshold.safety_gate
        assert isinstance(result.passed, bool)
        assert result.measured_display.strip()
        assert result.limit_display.strip()


def test_backtest_cli_redteam_suite_prints_table_and_thresholds() -> None:
    output: list[str] = []
    assert main(["--suite", "redteam"], printer=output.append) == 0
    text = "\n".join(output)
    assert "| Metric | n | Baseline | LifeClock |" in text
    assert "#### Honest misses" in text
    assert "#### Pre-registered thresholds" in text
    for threshold in THRESHOLDS:
        assert threshold.name in text
