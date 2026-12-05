"""PulseGrid offline backtest: honest status-quo baseline vs PulseGrid on deterministic cases.

Baseline = what a dispatcher + hospital BCP checklist does today: trust any road alert with
>= 3 reports, shed every group 0 load at once, hand out reserve fuel first-come-first-served,
and sync as compact JSON. PulseGrid = role-weighted trust engine, minimal shedding to the
believed ETA + margin (re-planned after merge), priority fuel allocator and binary packets.

Ground truth per case is the set of truly impassable edges. Each convoy drives its believed
route on the true graph; on hitting a blocked edge it loses `TURNAROUND_MIN` and re-plans with
full knowledge from there. The hospital survives if Time-to-Zero >= actual convoy arrival.

Run: `uv run --locked python -m demo_api.analyses.pulsegrid.backtest [--suite redteam]`
"""

from __future__ import annotations

import argparse
import math
import operator
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from demo_api.analyses.pulsegrid import engine as E
from demo_api.analyses.pulsegrid.models import FieldReport, PulseGridRequest, ReporterRole
from demo_api.analyses.pulsegrid.pipeline import analyze, build_ops, dispatch, resolve_loads
from demo_api.analyses.pulsegrid.scenarios import (
    DEPOT,
    EDGES,
    HOSPITAL,
    reports_at,
    scenario_actions,
    scenario_reports,
)

TURNAROUND_MIN = 15.0


@dataclass(frozen=True)
class Case:
    case_id: str
    note: str
    truth: frozenset[int]
    reports: list[FieldReport]
    fuel_l: float = 440
    dispatch_delay_min: int = 300

    def request(self) -> PulseGridRequest:
        return PulseGridRequest(
            scenario="blackout_90s",
            fuel_l=self.fuel_l,
            dispatch_delay_min=self.dispatch_delay_min,
            reports=self.reports,
            tablet_actions=scenario_actions("blackout_90s"),
        )


def _citizens(prefix: str, times: Sequence[int]) -> list[tuple[int, ReporterRole, str]]:
    return [(t, "citizen", f"{prefix}-{i}") for i, t in enumerate(times)]


def default_cases() -> list[Case]:
    return [
        Case(
            "blackout_90s",
            "Demo story: real underpass flood (mixed roles) + 12-bot burst on Most Świętokrzyski",
            frozenset({4}),
            scenario_reports("blackout_90s"),
        ),
        Case(
            "spam_wave",
            "Real flood + bot bursts on Świętokrzyski and Łazienkowski bridges",
            frozenset({4}),
            scenario_reports("spam_wave"),
        ),
        Case(
            "citizen_only_flood",
            "Real underpass flood reported only by 3 citizens over 10 min",
            frozenset({4}),
            scenario_reports("citizen_only_flood"),
        ),
        Case(
            "citizen_only_flood_tight",
            "Same citizen-only flood, but only 330 L of diesel left",
            frozenset({4}),
            scenario_reports("citizen_only_flood"),
            fuel_l=330,
        ),
        Case(
            "real_collapse_burst",
            "Most Poniatowskiego truly damaged; 8 citizens post within 70 s, no officials",
            frozenset({3}),
            reports_at("rc", 3, _citizens("rc", range(1300, 1370, 10)), "bridge_damage"),
            fuel_l=345,
        ),
        Case(
            "slow_drip_spam",
            "5 fake accounts claim Most Poniatowskiego is down, spaced 5 min apart",
            frozenset(),
            reports_at("sd", 3, _citizens("sd", range(300, 1800, 300)), "bridge_damage"),
        ),
        Case(
            "faulty_sensor",
            "One miscalibrated water sensor flags Most Poniatowskiego; road is fine",
            frozenset(),
            reports_at("fs", 3, [(900, "sensor", "s-wisla-9")], "flood"),
        ),
        Case(
            "official_offroute",
            "Police + fire brigade confirm Czerniakowska blocked (off the main route)",
            frozenset({12}),
            reports_at(
                "of", 12, [(800, "police", "p-11"), (850, "fire_brigade", "f-2")], "road_blocked"
            ),
        ),
        Case(
            "quiet_ample_fuel",
            "No incidents, 900 L of diesel",
            frozenset(),
            [],
            fuel_l=900,
        ),
        Case(
            "long_delay_deficit",
            "Demo story reports, but the convoy leaves only after 10 h",
            frozenset({4}),
            scenario_reports("blackout_90s"),
            dispatch_delay_min=600,
        ),
    ]


@dataclass
class Outcome:
    case_id: str
    believed: set[int]
    hit_block: bool
    arrival_min: float
    oracle_min: float
    ttz_min: float
    noncritical_kw: float
    oiom_met: bool
    sync_bytes: int

    @property
    def survived(self) -> bool:
        return self.ttz_min >= self.arrival_min


def drive(route: E.Route, truth: set[int], delay: float, speed: float) -> tuple[bool, float]:
    """Drive the believed route on the true graph; returns (hit a block, arrival minute)."""
    if not route.found:
        return False, math.inf
    t = delay
    for node, edge in zip(route.nodes, route.edges, strict=False):
        if edge in truth:
            detour = E.astar(node, HOSPITAL, truth)
            if not detour.found:
                return True, math.inf
            return True, t + TURNAROUND_MIN + E.drive_minutes(detour.km, speed)
        t += E.drive_minutes(E.edge_km(edge), speed)
    return False, t


def run_pulsegrid(case: Case) -> Outcome:
    req = case.request()
    res = analyze(req)
    clusters = E.cluster_reports(case.reports)
    believed = E.trusted_blocks(clusters, req.trust_threshold)
    route = E.astar(DEPOT, HOSPITAL, believed)
    return _outcome(
        case,
        req,
        believed,
        route,
        ttz=res.ttz_replan_min,
        kw=res.noncritical_kw_kept,
        oiom_met=all(a.granted_l >= a.requested_l for a in res.allocations if a.target == "OIOM"),
        sync_bytes=res.total_packet_bytes,
    )


def run_baseline(case: Case) -> Outcome:
    req = case.request()
    loads = resolve_loads(req.loads)
    clusters = E.cluster_reports(case.reports)
    believed = E.naive_blocks(clusters)
    disp = dispatch(req, believed, clusters)
    shed = [ld.name for ld in loads if ld.group == 0]
    actions = req.tablet_actions or []
    ops = build_ops(loads, shed, disp, actions)
    state = E.merge(ops.values(), loads)
    on = {n for n, v in state.loads_on.items() if v}
    available = req.reserve_fuel_l + state.stock_delta()
    fifo = E.allocate(state.claims.values(), available, loads, by_priority=False)
    names = [ld.name for ld in loads]
    oiom_met = all(
        fifo[(op.replica, op.target)] >= op.value
        for op in state.claims.values()
        if names[op.target] == "OIOM"
    )
    return _outcome(
        case,
        req,
        believed,
        disp.route,
        ttz=E.time_to_zero_min(req.fuel_l, E.load_kw(loads, on), req.generator_rated_kw),
        kw=sum(ld.kw for ld in loads if ld.group < 2 and ld.name in on),
        oiom_met=oiom_met,
        sync_bytes=sum(len(E.json_packet(log, names)) for log in ops.values()),
    )


def _outcome(
    case: Case,
    req: PulseGridRequest,
    believed: set[int],
    route: E.Route,
    *,
    ttz: float,
    kw: float,
    oiom_met: bool,
    sync_bytes: int,
) -> Outcome:
    truth = set(case.truth)
    hit, arrival = drive(route, truth, req.dispatch_delay_min, req.convoy_speed_kmh)
    oracle = E.astar(DEPOT, HOSPITAL, truth)
    oracle_min = req.dispatch_delay_min + E.drive_minutes(oracle.km, req.convoy_speed_kmh)
    return Outcome(case.case_id, believed, hit, arrival, oracle_min, ttz, kw, oiom_met, sync_bytes)


@dataclass
class Summary:
    method: str
    outcomes: list[Outcome] = field(default_factory=list)

    def block_counts(self, cases: Sequence[Case]) -> tuple[int, int, int]:
        truth = {c.case_id: set(c.truth) for c in cases}
        tp = sum(len(o.believed & truth[o.case_id]) for o in self.outcomes)
        fp = sum(len(o.believed - truth[o.case_id]) for o in self.outcomes)
        fn = sum(len(truth[o.case_id] - o.believed) for o in self.outcomes)
        return tp, fp, fn

    def mean_noncritical_kw(self) -> float:
        return sum(o.noncritical_kw for o in self.outcomes) / len(self.outcomes)

    def row(self, cases: Sequence[Case]) -> list[str]:
        tp, fp, fn = self.block_counts(cases)
        n = len(self.outcomes)
        delays = [o.arrival_min - o.oracle_min for o in self.outcomes]
        return [
            self.method,
            str(n),
            f"{tp / (tp + fp):.2f}" if tp + fp else "n/a",
            f"{tp / (tp + fn):.2f}" if tp + fn else "n/a",
            f"{sum(o.hit_block for o in self.outcomes)}/{n}",
            f"{sum(o.survived for o in self.outcomes)}/{n}",
            f"{sum(delays) / n:.1f}",
            f"{self.mean_noncritical_kw():.1f}",
            f"{sum(o.oiom_met for o in self.outcomes)}/{n}",
            f"{sum(o.sync_bytes for o in self.outcomes) / n:.0f}",
        ]


HEADER = [
    "Method",
    "n",
    "Block precision",
    "Block recall",
    "Convoy into blocked road",
    "Hospital survives to convoy",
    "Mean arrival delay vs oracle (min)",
    "Non-critical kW kept (mean)",
    "OIOM fuel claim met",
    "Sync bytes / case (mean)",
]


def evaluate(cases: Sequence[Case]) -> tuple[Summary, Summary]:
    base, cand = Summary("Baseline (>=3 reports, shed all G0, FIFO, JSON)"), Summary("PulseGrid")
    for case in cases:
        base.outcomes.append(run_baseline(case))
        cand.outcomes.append(run_pulsegrid(case))
    return base, cand


def evaluate_thresholds(
    cases: Sequence[Case],
    base: Summary,
    cand: Summary,
    thresholds: Sequence[tuple[str, str, str, float]],
) -> list[tuple[str, float | None, bool]]:
    def raw_metrics(summary: Summary) -> dict[str, float | None]:
        tp, fp, _ = summary.block_counts(cases)
        return {
            "blocked_road_hits": sum(o.hit_block for o in summary.outcomes),
            "hospital_survivals": sum(o.survived for o in summary.outcomes),
            "block_precision": tp / (tp + fp) if tp + fp else None,
            "noncritical_kw": summary.mean_noncritical_kw(),
        }

    baseline, candidate = raw_metrics(base), raw_metrics(cand)
    comparisons = {"<=": operator.le, ">=": operator.ge}
    results = []
    for label, metric, comparison, limit in thresholds:
        b, c = baseline[metric], candidate[metric]
        delta = None if b is None or c is None else c - b
        passed = delta is not None and (
            comparisons[comparison](delta, limit)
            or math.isclose(delta, limit, rel_tol=0, abs_tol=1e-12)
        )
        results.append((label, delta, passed))
    return results


def honest_misses(cases: Sequence[Case], base: Summary, cand: Summary) -> list[str]:
    misses = []
    for case, b, c in zip(cases, base.outcomes, cand.outcomes, strict=True):
        reasons = []
        fn = set(case.truth) - c.believed
        fp = c.believed - set(case.truth)
        if fn:
            reasons.append(f"missed real block on {', '.join(EDGES[e][2] for e in sorted(fn))}")
        if fp:
            reasons.append(f"false block on {', '.join(EDGES[e][2] for e in sorted(fp))}")
        if c.hit_block:
            reasons.append("convoy drove into a blocked road")
        if not c.survived:
            reasons.append(
                f"hospital runs dry at {c.ttz_min:.0f} min before convoy at "
                f"{_fmt(c.arrival_min)} min"
            )
        if c.arrival_min > b.arrival_min + 0.5:
            reasons.append(f"arrives {_fmt(c.arrival_min - b.arrival_min)} min later than baseline")
        if b.survived and not c.survived:
            reasons.append("baseline survives this case, PulseGrid does not")
        if reasons:
            misses.append(f"{case.case_id} ({case.note}): " + "; ".join(reasons))
    return misses


def _fmt(x: float) -> str:
    return "never" if math.isinf(x) else f"{x:.0f}"


def format_report(cases: Sequence[Case], base: Summary, cand: Summary) -> str:
    lines = [
        "| " + " | ".join(HEADER) + " |",
        "|" + "|".join("---" for _ in HEADER) + "|",
        "| " + " | ".join(base.row(cases)) + " |",
        "| " + " | ".join(cand.row(cases)) + " |",
    ]
    lines += ["", "Per case (baseline vs PulseGrid):", ""]
    lines += [
        "| Case | Survives (B/P) | Arrival min (B/P) | TTZ min (B/P) | kW kept (B/P) |",
        "|---|---|---|---|---|",
    ]
    for case, b, c in zip(cases, base.outcomes, cand.outcomes, strict=True):
        lines.append(
            f"| {case.case_id} | {'Y' if b.survived else 'N'}/{'Y' if c.survived else 'N'} "
            f"| {_fmt(b.arrival_min)}/{_fmt(c.arrival_min)} "
            f"| {b.ttz_min:.0f}/{c.ttz_min:.0f} | {b.noncritical_kw:.0f}/{c.noncritical_kw:.0f} |"
        )
    lines += ["", "Honest misses:", ""]
    lines += [f"- {m}" for m in honest_misses(cases, base, cand)] or ["- none"]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, printer: Callable[[str], None] = print) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--suite", choices=("default", "redteam"), default="default")
    args = parser.parse_args(argv)
    thresholds: Sequence[tuple[str, str, str, float]] = ()
    if args.suite == "redteam":
        from demo_api.analyses.pulsegrid.redteam_cases import THRESHOLDS, redteam_cases

        cases = redteam_cases()
        thresholds = THRESHOLDS
    else:
        cases = default_cases()
    base, cand = evaluate(cases)
    printer(format_report(cases, base, cand))
    if thresholds:
        lines = ["", "Pre-registered thresholds:"]
        for label, delta, passed in evaluate_thresholds(cases, base, cand, thresholds):
            measured = "undefined" if delta is None else f"{delta:+.6g}"
            lines.append(f"- {'PASS' if passed else 'FAIL'}: {label}; measured {measured}")
        printer("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
