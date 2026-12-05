import re

import pytest

from demo_api.analyses.tarczapass import backtest
from demo_api.analyses.tarczapass.redteam_cases import THRESHOLDS, build_cases


def test_redteam_suite_reports_every_case_and_threshold(capsys: pytest.CaptureFixture[str]) -> None:
    backtest.main(["--suite", "redteam"])
    output = capsys.readouterr().out

    cases = build_cases(backtest.Case)
    assert len(cases) >= 12
    assert f"| TarczaPass | {len(cases)} |" in output
    for case in cases:
        assert f"| {case.case_id} |" in output

    _, separator, report = output.partition("### Pre-registered thresholds\n\n")
    assert separator
    lines = report.splitlines()
    assert len(lines) == len(THRESHOLDS)
    for line, (metric, op, limit) in zip(lines, THRESHOLDS, strict=True):
        prefix = re.escape(f"- {metric} {op} {limit}: ")
        assert re.fullmatch(rf"{prefix}-?\d+(?:\.\d+)? \((?:PASS|FAIL)\)", line)
