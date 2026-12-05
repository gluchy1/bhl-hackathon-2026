import re

from demo_api.analyses.pulsegrid.backtest import main
from demo_api.analyses.pulsegrid.redteam_cases import THRESHOLDS, redteam_cases


def test_redteam_suite_reports_every_case_and_threshold() -> None:
    output: list[str] = []
    assert main(["--suite", "redteam"], printer=output.append) == 0

    report, separator, thresholds = "\n".join(output).partition("Pre-registered thresholds:\n")
    cases = redteam_cases()
    assert f"| PulseGrid | {len(cases)} |" in report
    for case in cases:
        assert f"| {case.case_id} |" in report

    assert separator
    measured = r"(?:undefined|[+-]\d+(?:\.\d+)?(?:e[+-]\d+)?)"
    for line, (label, _, _, _) in zip(thresholds.splitlines(), THRESHOLDS, strict=True):
        assert re.fullmatch(rf"- (PASS|FAIL): {re.escape(label)}; measured {measured}", line)
