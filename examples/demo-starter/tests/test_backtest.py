import csv
import json
from pathlib import Path

import pytest

from demo_api.backtest import (
    BacktestCase,
    default_sample_dataset,
    format_markdown_report,
    load_dataset,
    main,
    run_backtest,
)


def test_default_backtest_is_deterministic_and_reports_honest_misses() -> None:
    cases = default_sample_dataset()
    first = run_backtest(cases)
    second = run_backtest(cases)

    assert first.n_cases == len(cases)
    assert len(first.models) == 3
    assert [m.mae for m in first.models] == [m.mae for m in second.models]
    assert [m.p90_ae for m in first.models] == [m.p90_ae for m in second.models]

    candidate = next(m for m in first.models if m.is_candidate)
    mean_baseline = next(m for m in first.models if m.name == "Naive mean baseline")
    assert candidate.median_ae < mean_baseline.median_ae
    assert candidate.recall > mean_baseline.recall
    assert len(first.honest_misses) >= 1
    assert any(m.abs_error > first.tolerance for m in first.honest_misses)


def test_markdown_output_contains_table_and_limits() -> None:
    report = run_backtest(default_sample_dataset())
    markdown = format_markdown_report(report)

    assert "| Model | MAE | Median AE | P90 AE |" in markdown
    assert "**SamplePipeline (candidate)**" in markdown
    assert "#### Limits / Honest misses" in markdown
    assert report.honest_misses[0].case_id in markdown


def test_load_dataset_json_and_csv(tmp_path: Path) -> None:
    json_path = tmp_path / "holdout.json"
    json_path.write_text(
        json.dumps(
            [
                {
                    "case_id": "j-1",
                    "text": "Operators verify sensor drift before dispatching technicians.",
                    "expected_score": 65.0,
                    "mode": "quick",
                    "category": "ops",
                }
            ]
        ),
        encoding="utf-8",
    )
    json_cases = load_dataset(json_path)
    assert len(json_cases) == 1
    assert json_cases[0].case_id == "j-1"
    assert json_cases[0].expected_score == 65.0

    csv_path = tmp_path / "holdout.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["case_id", "text", "expected_score", "mode", "min_word_length", "category"],
        )
        writer.writeheader()
        writer.writerow(
            {
                "case_id": "c-1",
                "text": "Short note for triage.",
                "expected_score": "40",
                "mode": "detailed",
                "min_word_length": "3",
                "category": "short",
            }
        )
    csv_cases = load_dataset(csv_path)
    assert len(csv_cases) == 1
    assert csv_cases[0] == BacktestCase(
        case_id="c-1",
        text="Short note for triage.",
        expected_score=40.0,
        mode="detailed",
        min_word_length=3,
        category="short",
        notes="",
    )


def test_cli_writes_json_report_to_requested_path(tmp_path: Path) -> None:
    out_file = tmp_path / "data" / "backtests" / "sample-run.json"
    lines: list[str] = []

    exit_code = main(["--out", str(out_file)], printer=lines.append)

    assert exit_code == 0
    assert out_file.is_file()
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["dataset_name"] == "builtin:sample-holdout"
    assert payload["n_cases"] == len(default_sample_dataset())
    assert len(payload["models"]) == 3
    assert len(payload["honest_misses"]) >= 1
    assert any("| Model | MAE |" in line for line in lines)


def test_load_dataset_rejects_unknown_extension(tmp_path: Path) -> None:
    bad = tmp_path / "holdout.txt"
    bad.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported dataset extension"):
        load_dataset(bad)
