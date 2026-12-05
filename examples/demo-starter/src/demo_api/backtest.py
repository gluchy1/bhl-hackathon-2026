"""Reproducible offline backtest harness comparing baselines against candidate methods.

Run via `mise run backtest` (or `uv run --locked python -m demo_api.backtest`).
Outputs a Markdown table ready for `solution/docs/data.md`, explicitly lists
honest misses (largest errors / edge cases), and optionally writes a JSON report
under `data/backtests/`.
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import math
import statistics
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

from demo_api.analyses.sample.models import AnalysisMode, SampleRequest
from demo_api.analyses.sample.pipeline import SamplePipeline

DEFAULT_TOLERANCE = 10.0
DEFAULT_POSITIVE_THRESHOLD = 60.0
DEFAULT_HONEST_MISS_LIMIT = 3


@dataclass(frozen=True, slots=True)
class BacktestCase:
    """Single holdout evaluation record."""

    case_id: str
    text: str
    expected_score: float
    mode: AnalysisMode = "quick"
    min_word_length: int = 4
    category: str = "general"
    notes: str = ""


class ScorePredictor(Protocol):
    """Extensible predictor interface for backtesting baselines vs candidates."""

    name: str
    is_candidate: bool

    def predict(self, case: BacktestCase) -> float: ...


@dataclass(frozen=True, slots=True)
class CasePrediction:
    case_id: str
    category: str
    expected: float
    predicted: float
    abs_error: float
    signed_error: float
    latency_ms: float
    notes: str


@dataclass(frozen=True, slots=True)
class ModelSummary:
    name: str
    is_candidate: bool
    n_cases: int
    mae: float
    median_ae: float
    p90_ae: float
    within_tolerance_pct: float
    precision: float
    recall: float
    p50_latency_ms: float
    predictions: tuple[CasePrediction, ...]


@dataclass(frozen=True, slots=True)
class HonestMiss:
    case_id: str
    category: str
    expected: float
    predicted: float
    abs_error: float
    baseline_abs_error: float | None
    notes: str


@dataclass(frozen=True, slots=True)
class BacktestReport:
    dataset_name: str
    n_cases: int
    tolerance: float
    positive_threshold: float
    models: tuple[ModelSummary, ...]
    honest_misses: tuple[HonestMiss, ...]


class ConstantMeanBaseline:
    """Naive baseline predicting the mean target score of the evaluation split."""

    def __init__(self, mean_score: float, name: str = "Naive mean baseline") -> None:
        self.name = name
        self.is_candidate = False
        self._mean_score = mean_score

    def predict(self, case: BacktestCase) -> float:
        return self._mean_score


class WordCountHeuristicBaseline:
    """Simple length-only heuristic baseline ignoring lexical diversity and terms."""

    name = "Length-only heuristic"
    is_candidate = False

    def predict(self, case: BacktestCase) -> float:
        words = len(case.text.split())
        return round(min(100.0, (min(words, 45) / 45.0) * 100.0), 1)


class SamplePipelineCandidate:
    """Candidate evaluator wrapping the real `SamplePipeline`."""

    name = "SamplePipeline (candidate)"
    is_candidate = True

    def __init__(self, work_dir: Path) -> None:
        self._pipeline = SamplePipeline()
        self._work_dir = work_dir

    def predict(self, case: BacktestCase) -> float:
        req = SampleRequest(
            text=case.text,
            mode=case.mode,
            min_word_length=case.min_word_length,
        )
        # Use a per-case subdir so disk cache never masks real compute latency.
        case_dir = self._work_dir / case.case_id
        case_dir.mkdir(parents=True, exist_ok=True)
        result = self._pipeline.run(req, case_dir, lambda _step: None)
        return result.readiness_score


def default_sample_dataset() -> list[BacktestCase]:
    """Small deterministic offline holdout set with normal and edge cases."""
    return [
        BacktestCase(
            case_id="brief-strong-01",
            category="clear_brief",
            expected_score=84.0,
            mode="detailed",
            text=(
                "Emergency dispatch teams need reliable triage routing when ambulance capacity "
                "drops during winter storms. Our service combines hospital intake feeds, travel "
                "time estimates, and protocol checklists into a ranked handoff recommendation "
                "verified on historical regional incident logs."
            ),
            notes="Well-structured problem statement with concrete user and data.",
        ),
        BacktestCase(
            case_id="brief-strong-02",
            category="clear_brief",
            expected_score=78.0,
            mode="quick",
            text=(
                "Grid operators monitor transformer load spikes across suburban substations "
                "using smart meter telemetry and weather forecasts to schedule preventive "
                "maintenance before feeder outages cascade into residential blackouts."
            ),
            notes="Focused operational brief with clear metrics.",
        ),
        BacktestCase(
            case_id="brief-medium-01",
            category="medium_brief",
            expected_score=64.0,
            mode="quick",
            text=(
                "Clinic schedulers lose hours reconciling canceled appointments across phone "
                "logs and patient portals. Automated waitlist ranking can fill open slots "
                "before morning intake."
            ),
            notes="Solid mid-length note with moderate detail.",
        ),
        BacktestCase(
            case_id="brief-medium-02",
            category="medium_brief",
            expected_score=58.0,
            mode="quick",
            text=(
                "Warehouse supervisors review daily pallet delays using barcode scan exports "
                "to spot recurring bottlenecks on loading docks."
            ),
            notes="Concise operational description.",
        ),
        BacktestCase(
            case_id="brief-short-01",
            category="short_note",
            expected_score=38.0,
            mode="quick",
            text="Build dashboard for local energy billing alerts.",
            notes="Under-specified one-liner.",
        ),
        BacktestCase(
            case_id="brief-short-02",
            category="short_note",
            expected_score=32.0,
            mode="quick",
            text="Track bus delays in real time.",
            notes="Very brief note without user or decision.",
        ),
        BacktestCase(
            case_id="edge-keyword-stuffing",
            category="edge_repetition",
            expected_score=22.0,
            mode="quick",
            text=(
                "platform platform platform analytics analytics analytics workflow workflow "
                "platform analytics workflow platform analytics workflow platform analytics "
                "workflow platform analytics workflow platform analytics workflow"
            ),
            notes="Repetitive buzzword stuffing; length inflates naive heuristics.",
        ),
        BacktestCase(
            case_id="edge-short-dense-acronym",
            category="edge_short_dense",
            expected_score=76.0,
            mode="quick",
            min_word_length=4,
            text="ICU bed SLA: p95 wait < 12m via HL7 ADT feed + triage API.",
            notes="High-signal terse spec with short acronyms; length penalty under-scores it.",
        ),
        BacktestCase(
            case_id="edge-long-vague-prose",
            category="edge_vague_prose",
            expected_score=35.0,
            mode="detailed",
            text=(
                "Modern organizations everywhere face evolving strategic challenges across "
                "dynamic ecosystems where collaborative stakeholders seek transformative "
                "synergies, scalable paradigms, holistic frameworks, adaptive workflows, "
                "seamless experiences, and innovative outcomes throughout every quarter."
            ),
            notes="High lexical diversity buzzword prose; surface metrics over-score it.",
        ),
        BacktestCase(
            case_id="brief-strong-03",
            category="clear_brief",
            expected_score=80.0,
            mode="detailed",
            text=(
                "Municipal water engineers inspect acoustic leak sensors along aging cast-iron "
                "mains. Ranking pipe segments by nighttime flow anomalies and repair history "
                "cuts field crew dispatch time and reduces non-revenue water loss."
            ),
            notes="Clear buyer, sensor input, and measurable operational decision.",
        ),
    ]


def _parse_case_row(row: dict[str, Any], index: int) -> BacktestCase:
    mode_raw = str(row.get("mode") or "quick").strip().lower()
    mode: AnalysisMode = "detailed" if mode_raw == "detailed" else "quick"
    return BacktestCase(
        case_id=str(row.get("case_id") or f"case-{index:03d}"),
        text=str(row["text"]),
        expected_score=float(row["expected_score"]),
        mode=mode,
        min_word_length=int(row.get("min_word_length") or 4),
        category=str(row.get("category") or "general"),
        notes=str(row.get("notes") or ""),
    )


def load_dataset(path: Path) -> list[BacktestCase]:
    """Load holdout cases from JSON, JSONL, CSV, or Parquet (if pyarrow/pandas installed)."""
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    suffix = path.suffix.lower()
    rows: list[dict[str, Any]]
    if suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and isinstance(payload.get("cases"), list):
            rows = payload["cases"]
        elif isinstance(payload, list):
            rows = payload
        else:
            raise ValueError("JSON dataset must be a list of objects or {'cases': [...]}.")
    elif suffix == ".jsonl":
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    elif suffix == ".csv":
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
    elif suffix == ".parquet":
        rows = _load_parquet_rows(path)
    else:
        raise ValueError(
            f"Unsupported dataset extension {suffix!r}. Use .json, .jsonl, .csv, or .parquet."
        )

    cases = [_parse_case_row(row, idx) for idx, row in enumerate(rows, start=1)]
    if not cases:
        raise ValueError(f"Dataset {path} contains zero evaluation cases.")
    return cases


def _load_parquet_rows(path: Path) -> list[dict[str, Any]]:
    try:
        pq = importlib.import_module("pyarrow.parquet")
    except ImportError:
        try:
            pd = importlib.import_module("pandas")
        except ImportError as exc:
            raise RuntimeError(
                "Loading .parquet datasets requires `pyarrow` or `pandas` in the environment."
            ) from exc
        return pd.read_parquet(path).to_dict(orient="records")
    return pq.read_table(path).to_pylist()


def percentile(values: Sequence[float], pct: float) -> float:
    """Compute linear-interpolated percentile in [0, 100]."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def evaluate_predictor(
    predictor: ScorePredictor,
    cases: Sequence[BacktestCase],
    *,
    tolerance: float = DEFAULT_TOLERANCE,
    positive_threshold: float = DEFAULT_POSITIVE_THRESHOLD,
) -> ModelSummary:
    """Run a predictor over all cases and compute regression, classification, and latency metrics."""
    predictions: list[CasePrediction] = []
    tp = fp = fn = 0

    for case in cases:
        t0 = time.perf_counter()
        pred = float(predictor.predict(case))
        latency_ms = (time.perf_counter() - t0) * 1000.0
        signed_err = pred - case.expected_score
        abs_err = abs(signed_err)

        pred_pos = pred >= positive_threshold
        exp_pos = case.expected_score >= positive_threshold
        if pred_pos and exp_pos:
            tp += 1
        elif pred_pos and not exp_pos:
            fp += 1
        elif not pred_pos and exp_pos:
            fn += 1

        predictions.append(
            CasePrediction(
                case_id=case.case_id,
                category=case.category,
                expected=case.expected_score,
                predicted=round(pred, 2),
                abs_error=round(abs_err, 2),
                signed_error=round(signed_err, 2),
                latency_ms=round(latency_ms, 3),
                notes=case.notes,
            )
        )

    abs_errors = [p.abs_error for p in predictions]
    latencies = [p.latency_ms for p in predictions]
    within_tol = sum(1 for err in abs_errors if err <= tolerance)
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    return ModelSummary(
        name=predictor.name,
        is_candidate=predictor.is_candidate,
        n_cases=len(cases),
        mae=round(statistics.fmean(abs_errors), 2),
        median_ae=round(percentile(abs_errors, 50.0), 2),
        p90_ae=round(percentile(abs_errors, 90.0), 2),
        within_tolerance_pct=round((within_tol / len(cases)) * 100.0, 1),
        precision=round(precision, 2),
        recall=round(recall, 2),
        p50_latency_ms=round(percentile(latencies, 50.0), 3),
        predictions=tuple(predictions),
    )


def run_backtest(
    cases: Sequence[BacktestCase],
    predictors: Sequence[ScorePredictor] | None = None,
    *,
    dataset_name: str = "builtin:sample-holdout",
    tolerance: float = DEFAULT_TOLERANCE,
    positive_threshold: float = DEFAULT_POSITIVE_THRESHOLD,
    honest_miss_limit: int = DEFAULT_HONEST_MISS_LIMIT,
) -> BacktestReport:
    """Compare baselines and candidate predictors on holdout cases."""
    if not cases:
        raise ValueError("Backtest requires at least one case.")

    with tempfile.TemporaryDirectory(prefix="demo_backtest_") as tmp_dir:
        active_predictors: Sequence[ScorePredictor]
        if predictors is not None:
            active_predictors = predictors
        else:
            mean_target = round(statistics.fmean(c.expected_score for c in cases), 2)
            active_predictors = (
                ConstantMeanBaseline(mean_target),
                WordCountHeuristicBaseline(),
                SamplePipelineCandidate(Path(tmp_dir)),
            )

        summaries = tuple(
            evaluate_predictor(
                predictor,
                cases,
                tolerance=tolerance,
                positive_threshold=positive_threshold,
            )
            for predictor in active_predictors
        )

    candidate = next((m for m in summaries if m.is_candidate), summaries[-1])
    baselines = [m for m in summaries if not m.is_candidate]
    best_baseline = min(baselines, key=lambda m: m.mae) if baselines else None
    baseline_err_by_case = (
        {p.case_id: p.abs_error for p in best_baseline.predictions} if best_baseline else {}
    )

    worst_predictions = sorted(
        candidate.predictions,
        key=lambda p: p.abs_error,
        reverse=True,
    )
    failing = [p for p in worst_predictions if p.abs_error > tolerance]
    selected_misses = (failing or worst_predictions)[:honest_miss_limit]

    honest_misses = tuple(
        HonestMiss(
            case_id=p.case_id,
            category=p.category,
            expected=p.expected,
            predicted=p.predicted,
            abs_error=p.abs_error,
            baseline_abs_error=baseline_err_by_case.get(p.case_id),
            notes=p.notes,
        )
        for p in selected_misses
    )

    return BacktestReport(
        dataset_name=dataset_name,
        n_cases=len(cases),
        tolerance=tolerance,
        positive_threshold=positive_threshold,
        models=summaries,
        honest_misses=honest_misses,
    )


def format_markdown_report(report: BacktestReport) -> str:
    """Render a concise Markdown block ready to paste into `solution/docs/data.md`."""
    lines = [
        f"### Backtest (`{report.dataset_name}`, n={report.n_cases})",
        "",
        (
            f"| Model | MAE | Median AE | P90 AE | Within ±{report.tolerance:g} | "
            f"Precision / Recall (>={report.positive_threshold:g}) | P50 latency (ms) |"
        ),
        "|---|---|---|---|---|---|---|",
    ]
    for model in report.models:
        label = f"**{model.name}**" if model.is_candidate else model.name
        mae = f"**{model.mae:.2f}**" if model.is_candidate else f"{model.mae:.2f}"
        med = f"**{model.median_ae:.2f}**" if model.is_candidate else f"{model.median_ae:.2f}"
        p90 = f"**{model.p90_ae:.2f}**" if model.is_candidate else f"{model.p90_ae:.2f}"
        tol = (
            f"**{model.within_tolerance_pct:.1f}%**"
            if model.is_candidate
            else f"{model.within_tolerance_pct:.1f}%"
        )
        pr = f"{model.precision:.2f} / {model.recall:.2f}"
        lines.append(
            f"| {label} | {mae} | {med} | {p90} | {tol} | {pr} | {model.p50_latency_ms:.3f} |"
        )

    lines.extend(["", "#### Limits / Honest misses", ""])
    if not report.honest_misses:
        lines.append("- None recorded.")
    else:
        for miss in report.honest_misses:
            baseline_part = (
                f", best baseline err={miss.baseline_abs_error:.2f}"
                if miss.baseline_abs_error is not None
                else ""
            )
            note_part = f" — {miss.notes}" if miss.notes else ""
            lines.append(
                f"- `{miss.case_id}` ({miss.category}): expected `{miss.expected:.1f}`, "
                f"predicted `{miss.predicted:.1f}` (abs err `{miss.abs_error:.2f}`"
                f"{baseline_part}){note_part}"
            )
    return "\n".join(lines)


def report_to_dict(report: BacktestReport) -> dict[str, Any]:
    """Serialize a `BacktestReport` to JSON-compatible dicts."""
    return asdict(report)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m demo_api.backtest",
        description="Run reproducible offline backtests (Baseline vs Candidate).",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Path to holdout dataset (.json, .jsonl, .csv, or .parquet). Defaults to offline sample.",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=DEFAULT_TOLERANCE,
        help=f"Absolute error tolerance for accuracy/miss flagging (default: {DEFAULT_TOLERANCE}).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_POSITIVE_THRESHOLD,
        help=(
            "Positive class score threshold for precision/recall "
            f"(default: {DEFAULT_POSITIVE_THRESHOLD})."
        ),
    )
    parser.add_argument(
        "--misses",
        type=int,
        default=DEFAULT_HONEST_MISS_LIMIT,
        help=f"Maximum number of honest misses to list (default: {DEFAULT_HONEST_MISS_LIMIT}).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional path to save JSON report (e.g., data/backtests/sample.json).",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    printer: Callable[[str], None] = print,
) -> int:
    args = build_parser().parse_args(argv)
    if args.dataset is not None:
        cases = load_dataset(args.dataset)
        dataset_name = str(args.dataset)
    else:
        cases = default_sample_dataset()
        dataset_name = "builtin:sample-holdout"

    report = run_backtest(
        cases,
        dataset_name=dataset_name,
        tolerance=args.tolerance,
        positive_threshold=args.threshold,
        honest_miss_limit=args.misses,
    )
    printer(format_markdown_report(report))

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(report_to_dict(report), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        printer(f"\nSaved JSON report to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
