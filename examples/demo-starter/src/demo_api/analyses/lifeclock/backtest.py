"""Offline backtest for LifeClock: simple baselines vs the survival engine and CRDT resolver.

Run: `uv run --locked python -m demo_api.analyses.lifeclock.backtest`

Every case is a synthetic but physically plausible facility (no field data). "Truth" is a 1-minute
replay of a smooth fuel curve scaled by an `aging` factor the planner cannot see, so it differs
from the vendor datasheet the engine interpolates. Baselines are what a spreadsheet or a last-
write-wins sync would do:

- TTZ forecast: baseline scales rated fuel burn linearly with load; LifeClock interpolates the
  datasheet table (non-linear idle burn) and adds the UPS tail for Group 2.
- Plan: baseline sheds *every* non-critical load when its forecast misses ETA + margin, otherwise
  sheds nothing; LifeClock searches all subsets for the least utility lost.
- Fuel claims: baseline lets the latest writer claim the pool first (LWW); LifeClock serves
  Group 2 first, then by stamp.
"""

import argparse
import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from demo_api.analyses.lifeclock.redteam_cases import Threshold

from demo_api.analyses.lifeclock.crdt import (
    CONSUMERS,
    Grant,
    ReplicaState,
    Reservation,
    allocate,
    allocate_lww,
)
from demo_api.analyses.lifeclock.survival import (
    SOLEC_LOADS,
    Genset,
    Load,
    datasheet,
    group2_kw,
    optimize,
    replay_ttz_min,
    smooth_curve,
)

UNSAFE_OVERSHOOT_MIN = 15.0


@dataclass(frozen=True, slots=True)
class Claim:
    consumer: str
    liters: int
    stamp_s: int


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    note: str
    rated_kw: float
    idle_lph: float
    linear: float  # L/h per kW
    quad: float  # L/h per kW^2
    aging: float  # truth burn / datasheet burn (unknown to the planner)
    load_scale: float
    fuel_l: float
    battery_kwh: float
    eta_min: int
    margin_min: int
    pool_l: int = 2000
    claims: tuple[Claim, ...] = ()


CASES: tuple[Case, ...] = (
    Case(
        "solec-90s",
        "Demo scenario: flood delays convoy to 11 h",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.0,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=660,
        margin_min=180,
        pool_l=1100,
        claims=(Claim("oiom", 800, 100), Claim("machine_room", 900, 112)),
    ),
    Case(
        "slow-convoy",
        "Convoy only 9 h late, moderate gap",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.0,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=540,
        margin_min=120,
    ),
    Case(
        "long-flood",
        "18 h delay, deep shedding needed",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.0,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=1080,
        margin_min=120,
    ),
    Case(
        "efficient-engine",
        "Engine 12% better than datasheet (new, tuned)",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=0.88,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=540,
        margin_min=60,
    ),
    Case(
        "worn-engine",
        "Engine 10% worse than datasheet (worn injectors)",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.10,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=660,
        margin_min=120,
    ),
    Case(
        "linear-ideal",
        "Ideal linear genset, zero idle burn (baseline's best case)",
        rated_kw=300.0,
        idle_lph=0.0,
        linear=0.22,
        quad=0.0,
        aging=1.0,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=600,
        margin_min=60,
    ),
    Case(
        "oversized-genset",
        "500 kW set at 20% load: heavy idle burn",
        rated_kw=500.0,
        idle_lph=16.0,
        linear=0.17,
        quad=0.0001,
        aging=1.0,
        load_scale=1.0,
        fuel_l=520,
        battery_kwh=25,
        eta_min=660,
        margin_min=120,
        pool_l=1000,
        claims=(Claim("or", 600, 100), Claim("oiom", 700, 105)),
    ),
    Case(
        "small-clinic",
        "Clinic, 40% load scale, 150 kW set",
        rated_kw=150.0,
        idle_lph=3.2,
        linear=0.19,
        quad=0.0003,
        aging=1.0,
        load_scale=0.4,
        fuel_l=160,
        battery_kwh=10,
        eta_min=720,
        margin_min=120,
        pool_l=350,
        claims=(Claim("machine_room", 300, 90), Claim("oiom", 350, 80)),
    ),
    Case(
        "zero-margin",
        "No safety margin, genset 6% worse than datasheet",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.06,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=660,
        margin_min=0,
    ),
    Case(
        "impossible",
        "40 h convoy: no shedding plan can bridge it",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.0,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=2400,
        margin_min=120,
    ),
    Case(
        "ample-fuel",
        "Plenty of diesel: nothing needs shedding",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.0,
        load_scale=1.0,
        fuel_l=1200,
        battery_kwh=25,
        eta_min=660,
        margin_min=120,
    ),
    Case(
        "late-oiom-write",
        "OIOM tablet writes last: LWW happens to be right",
        rated_kw=300.0,
        idle_lph=6.0,
        linear=0.185,
        quad=0.00018,
        aging=1.0,
        load_scale=1.0,
        fuel_l=399,
        battery_kwh=25,
        eta_min=660,
        margin_min=120,
        pool_l=1000,
        claims=(Claim("machine_room", 900, 100), Claim("oiom", 800, 130)),
    ),
)


@dataclass(frozen=True, slots=True)
class CaseOutcome:
    case_id: str
    truth_ttz: float
    best_possible_ttz: float
    base_forecast: float
    method_forecast: float
    survivable: bool
    base_shed: int
    method_shed: int
    base_truth_ttz: float
    method_truth_ttz: float
    base_survives: bool
    method_survives: bool
    base_retained: float
    method_retained: float
    contested: bool
    base_g2_served: int
    method_g2_served: int
    g2_claims: int
    method_starved: tuple[str, ...]
    method_g2_short: tuple[str, ...]


@dataclass(slots=True)
class Report:
    outcomes: list[CaseOutcome]
    misses: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class ThresholdResult:
    threshold: str
    metric: str
    measured: float
    measured_display: str
    limit_display: str
    safety_gate: bool
    passed: bool


def _scaled(loads: Sequence[Load], scale: float) -> list[Load]:
    return [Load(load.key, load.name, load.tier, load.kw * scale, load.utility) for load in loads]


def _g2_served(grants: Sequence[Grant]) -> tuple[int, int, tuple[str, ...]]:
    g2 = [g for g in grants if CONSUMERS[g.consumer].priority_class == 0]
    short = tuple(g.consumer for g in g2 if g.granted_l < g.requested_l)
    return len(g2) - len(short), len(g2), short


def evaluate(case: Case) -> CaseOutcome:
    loads = _scaled(SOLEC_LOADS, case.load_scale)
    g2 = group2_kw(loads)
    full_kw = sum(load.kw for load in loads)
    sheddable_kw = sum(load.kw for load in loads if load.tier == "sheddable")
    utility_total = sum(load.utility for load in loads if load.tier == "sheddable")

    curve = smooth_curve(case.idle_lph, case.linear, case.quad)
    genset = Genset("case genset", case.rated_kw, datasheet(case.rated_kw, curve))
    rated_burn = genset.burn_lph(case.rated_kw)

    def truth_burn(kw: float) -> float:
        return curve(kw) * case.aging

    def naive_burn(kw: float) -> float:
        return rated_burn * kw / case.rated_kw

    def truth_ttz(kw: float) -> float:
        return replay_ttz_min(kw, g2, case.fuel_l, case.battery_kwh, truth_burn)

    def forecast(kw: float, burn: Callable[[float], float]) -> float:
        return replay_ttz_min(kw, g2, case.fuel_l, case.battery_kwh, burn)

    target = case.eta_min + case.margin_min

    # Plans
    base_shed_all = forecast(full_kw, naive_burn) < target
    base_kw = full_kw - (sheddable_kw if base_shed_all else 0.0)
    base_lost = utility_total if base_shed_all else 0
    plan = optimize(loads, case.eta_min, case.margin_min, case.fuel_l, case.battery_kwh, genset)

    survivable = truth_ttz(full_kw - sheddable_kw) >= case.eta_min
    base_truth, method_truth = truth_ttz(base_kw), truth_ttz(plan.load_kw)

    # Fuel claims
    state = ReplicaState()
    state.ledger.deposit("hq", case.pool_l)
    for claim in case.claims:
        replica = "oiom" if claim.consumer == "oiom" else "maszynownia"
        state.reservations.reserve(
            Reservation(claim.consumer, claim.liters, (claim.stamp_s, replica))
        )
    contested = sum(c.liters for c in case.claims) > case.pool_l
    method_grants = allocate(state)
    base_served, _, _ = _g2_served(allocate_lww(state))
    method_served, g2_claims, short = _g2_served(method_grants)
    starved = tuple(g.consumer for g in method_grants if g.granted_l == 0 and g.requested_l > 0)

    return CaseOutcome(
        case_id=case.case_id,
        truth_ttz=truth_ttz(full_kw),
        best_possible_ttz=truth_ttz(full_kw - sheddable_kw),
        base_forecast=forecast(full_kw, naive_burn),
        method_forecast=replay_ttz_min(full_kw, g2, case.fuel_l, case.battery_kwh, genset.burn_lph),
        survivable=survivable,
        base_shed=len(loads) - sum(1 for load in loads if load.tier == "group2")
        if base_shed_all
        else 0,
        method_shed=len(plan.shed),
        base_truth_ttz=base_truth,
        method_truth_ttz=method_truth,
        base_survives=base_truth >= case.eta_min,
        method_survives=method_truth >= case.eta_min,
        base_retained=100.0 * (utility_total - base_lost) / utility_total,
        method_retained=100.0 * (utility_total - plan.utility_lost) / utility_total,
        contested=contested,
        base_g2_served=base_served if contested else 0,
        method_g2_served=method_served if contested else 0,
        g2_claims=g2_claims if contested else 0,
        method_starved=starved if contested else (),
        method_g2_short=short if contested else (),
    )


def run_backtest(cases: Sequence[Case] = CASES) -> Report:
    outcomes = [evaluate(case) for case in cases]
    by_id = {case.case_id: case for case in cases}
    misses: list[str] = []
    for o in outcomes:
        case = by_id[o.case_id]
        base_err, method_err = (
            abs(o.base_forecast - o.truth_ttz),
            abs(o.method_forecast - o.truth_ttz),
        )
        if method_err > base_err + 0.5:
            misses.append(
                f"{o.case_id}: TTZ forecast off by {method_err:.0f} min vs baseline "
                f"{base_err:.0f} min ({case.note})."
            )
        if o.method_forecast - o.truth_ttz > UNSAFE_OVERSHOOT_MIN:
            misses.append(
                f"{o.case_id}: LifeClock over-forecasts Time-to-Zero by "
                f"{o.method_forecast - o.truth_ttz:.0f} min (datasheet unaware of engine wear)."
            )
        if o.survivable and not o.method_survives:
            misses.append(
                f"{o.case_id}: plan misses the convoy in the 1-min truth replay by "
                f"{case.eta_min - o.method_truth_ttz:.0f} min "
                f"(margin {case.margin_min} min, aging x{case.aging})."
            )
        if o.survivable and o.base_survives and o.method_retained < o.base_retained - 0.05:
            misses.append(
                f"{o.case_id}: baseline also survives and keeps {o.base_retained:.0f}% of "
                f"non-critical utility vs LifeClock {o.method_retained:.0f}% "
                "(planner trusted the datasheet, the engine was better)."
            )
        if not o.survivable:
            misses.append(
                f"{o.case_id}: not survivable: shedding every non-critical load reaches only "
                f"{o.best_possible_ttz:.0f} min vs convoy {case.eta_min} min; both methods fail, "
                "LifeClock only flags it early."
            )
        if o.method_g2_short:
            misses.append(
                f"{o.case_id}: two Group 2 claims exceed the pool; "
                f"{', '.join(o.method_g2_short)} is short even with priority resolution "
                f"(baseline served {o.base_g2_served}/{o.g2_claims})."
            )
        if o.method_starved:
            misses.append(
                f"{o.case_id}: priority resolver starves {', '.join(o.method_starved)} to 0 L, "
                "where LWW would have served it."
            )
    return Report(outcomes, misses)


def _pct(num: float, den: float) -> str:
    return f"{100.0 * num / den:.0f}%" if den else "n/a"


def format_markdown(report: Report) -> str:
    o = report.outcomes
    n = len(o)
    base_mae = statistics.fmean(abs(x.base_forecast - x.truth_ttz) for x in o)
    method_mae = statistics.fmean(abs(x.method_forecast - x.truth_ttz) for x in o)
    base_unsafe = sum(x.base_forecast - x.truth_ttz > UNSAFE_OVERSHOOT_MIN for x in o)
    method_unsafe = sum(x.method_forecast - x.truth_ttz > UNSAFE_OVERSHOOT_MIN for x in o)
    surv = [x for x in o if x.survivable]
    base_ok = sum(x.base_survives for x in surv)
    method_ok = sum(x.method_survives for x in surv)
    base_util = statistics.fmean(x.base_retained for x in surv) if surv else 0.0
    method_util = statistics.fmean(x.method_retained for x in surv) if surv else 0.0
    contested = [x for x in o if x.contested]
    base_g2 = sum(x.base_g2_served for x in contested)
    method_g2 = sum(x.method_g2_served for x in contested)
    g2_total = sum(x.g2_claims for x in contested)

    lines = [
        "| Metric | n | Baseline | LifeClock |",
        "|---|---:|---:|---:|",
        (
            f"| TTZ forecast MAE vs 1-min replay (min) | {n} | {base_mae:.1f} | "
            f"**{method_mae:.1f}** |"
        ),
        (
            f"| Unsafe TTZ over-forecasts (> +{UNSAFE_OVERSHOOT_MIN:.0f} min) | {n} | "
            f"{base_unsafe}/{n} | **{method_unsafe}/{n}** |"
        ),
        (
            f"| Plans that reach the convoy (truth replay, survivable cases) | {len(surv)} | "
            f"{base_ok}/{len(surv)} | **{method_ok}/{len(surv)}** |"
        ),
        (
            f"| Non-critical utility retained (survivable cases, mean) | {len(surv)} | "
            f"{base_util:.1f}% | **{method_util:.1f}%** |"
        ),
        (
            f"| Group 2 fuel claims served in full (contested pools) | {len(contested)} | "
            f"{base_g2}/{g2_total} ({_pct(base_g2, g2_total)}) | "
            f"**{method_g2}/{g2_total} ({_pct(method_g2, g2_total)})** |"
        ),
        "",
        "#### Honest misses",
        "",
    ]
    lines += [f"- {m}" for m in report.misses] or ["- none"]
    lines += [
        "",
        (
            f"Synthetic deterministic cases (n={n}); baselines: linear burn scaling + shed-all "
            "rule, last-write-wins fuel claims. Not field data, not an approved claim."
        ),
    ]
    return "\n".join(lines)


def evaluate_thresholds(report: Report, thresholds: Sequence["Threshold"]) -> list[ThresholdResult]:
    o = report.outcomes
    base_mae = statistics.fmean(abs(x.base_forecast - x.truth_ttz) for x in o)
    method_mae = statistics.fmean(abs(x.method_forecast - x.truth_ttz) for x in o)
    base_unsafe = sum(x.base_forecast - x.truth_ttz > UNSAFE_OVERSHOOT_MIN for x in o)
    method_unsafe = sum(x.method_forecast - x.truth_ttz > UNSAFE_OVERSHOOT_MIN for x in o)
    surv = [x for x in o if x.survivable]
    base_ok = sum(x.base_survives for x in surv)
    method_ok = sum(x.method_survives for x in surv)
    base_util = statistics.fmean(x.base_retained for x in surv) if surv else 0.0
    method_util = statistics.fmean(x.method_retained for x in surv) if surv else 0.0
    contested = [x for x in o if x.contested]
    base_g2 = sum(x.base_g2_served for x in contested)
    method_g2 = sum(x.method_g2_served for x in contested)
    g2_total = sum(x.g2_claims for x in contested)
    base_g2_pct = 100.0 * base_g2 / g2_total if g2_total else 0.0
    method_g2_pct = 100.0 * method_g2 / g2_total if g2_total else 0.0

    if base_mae == 0.0:
        mae_ratio = 1.0 if method_mae == 0.0 else float("inf")
    else:
        mae_ratio = method_mae / base_mae

    values: dict[str, tuple[float, str]] = {
        "survivable_plans_delta": (
            float(method_ok - base_ok),
            f"{method_ok - base_ok:+d} ({method_ok}/{len(surv)} vs {base_ok}/{len(surv)})",
        ),
        "unsafe_overforecast_delta": (
            float(method_unsafe - base_unsafe),
            f"{method_unsafe - base_unsafe:+d} ({method_unsafe}/{len(o)} vs {base_unsafe}/{len(o)})",
        ),
        "ttz_mae_ratio": (
            mae_ratio,
            f"{mae_ratio:.3f} ({method_mae:.1f} / {base_mae:.1f} min)",
        ),
        "utility_retained_gain_pp": (
            method_util - base_util,
            f"{method_util - base_util:+.1f} pp ({method_util:.1f}% vs {base_util:.1f}%)",
        ),
        "g2_served_gain_pp": (
            method_g2_pct - base_g2_pct,
            f"{method_g2_pct - base_g2_pct:+.1f} pp ({method_g2}/{g2_total} vs {base_g2}/{g2_total})",
        ),
    }

    results: list[ThresholdResult] = []
    for t in thresholds:
        measured, display = values[t.metric]
        passed = measured >= t.limit if t.op == ">=" else measured <= t.limit
        results.append(
            ThresholdResult(
                threshold=t.name,
                metric=t.metric,
                measured=measured,
                measured_display=display,
                limit_display=f"{t.op} {t.limit}",
                safety_gate=t.safety_gate,
                passed=passed,
            )
        )
    return results


def format_thresholds(results: Sequence[ThresholdResult]) -> str:
    lines = [
        "#### Pre-registered thresholds",
        "",
        "| Threshold | Gate | Measured | Limit | Result |",
        "|---|---|---:|---:|---|",
    ]
    for r in results:
        gate = "SAFETY" if r.safety_gate else "HEADLINE"
        verdict = "PASS" if r.passed else "FAIL"
        lines.append(
            f"| {r.threshold} | {gate} | {r.measured_display} | {r.limit_display} | **{verdict}** |"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, printer: Callable[[str], object] = print) -> int:
    parser = argparse.ArgumentParser(description="LifeClock offline backtest")
    parser.add_argument(
        "--suite",
        choices=("default", "redteam"),
        default="default",
        help="Case suite to evaluate (default or pre-registered redteam)",
    )
    args = parser.parse_args(argv)
    if args.suite == "redteam":
        from demo_api.analyses.lifeclock.redteam_cases import REDTEAM_CASES, THRESHOLDS

        report = run_backtest(REDTEAM_CASES)
        threshold_results = evaluate_thresholds(report, THRESHOLDS)
        printer(f"{format_markdown(report)}\n\n{format_thresholds(threshold_results)}")
        return 0
    printer(format_markdown(run_backtest()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
