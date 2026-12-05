"""Backtest for the LifeClock drill: runtime RANGE vs point forecasts, and single-issuer
fuel reservations vs shared-counter sync under random partitions.

Run: `uv run --locked python -m demo_api.analyses.lifeclock_drill.backtest`
(a package with `__main__.py`, so the shared `*/backtest.py` suite registry stays untouched until
integration).

SYNTHETIC. There is no public field data on hospital genset burn vs datasheet. To keep the
generator from being rigged in the range model's favour:
- the planner sees the published chart row, linearly interpolated; the truth is a least-squares
  quadratic through the same chart points (a different curve) times a hidden wear factor;
- truth noise (wear up to 1.45, load +30 %, gauge -8 %, sump up to 10 %) is drawn from bands that
  are deliberately WIDER than the planner's own bands (1.25 / 10 % / 5 % / 5 %), so the range can
  and does miss; the `adversarial` regime lives mostly outside the planner's bands;
- the seed is fixed and was not tuned; every case is reported.
"""

import argparse
import random
import statistics
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from demo_api.analyses.lifeclock.survival import SOLEC_LOADS, Load, optimize
from demo_api.analyses.lifeclock_drill import ed25519
from demo_api.analyses.lifeclock_drill.fuel_range import (
    DEFAULT_BANDS,
    DSS_CHART_GAL_H,
    GAL_TO_L,
    Bands,
    chart_genset,
    derated,
    runtime_range,
    usable_fuel_low,
)
from demo_api.analyses.lifeclock_drill.ledger import (
    GRANT_BYTES,
    REQ_BYTES,
    SyncOutcome,
    b64_len,
    qr_version_m,
    simulate_partitions,
)

SEED = 2026
UNSAFE_OVERSHOOT_MIN = 15.0
UNSAFE_OVERSHOOT_REL = 0.05  # 5 % of a 20 h runtime is 1 h; a flat 15 min would punish the point
SHED_MARGIN_MIN = 60
REGIMES: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    # regime: (wear range, true/measured load range)
    "nominal": ((0.92, 1.08), (0.90, 1.10)),
    "worn": ((1.08, 1.30), (0.88, 1.15)),
    "adversarial": ((1.25, 1.45), (1.00, 1.30)),
}


@dataclass(frozen=True, slots=True)
class FuelCase:
    case_id: str
    rated_kw: int
    regime: str
    load_frac: float  # measured load / rated
    true_load_mult: float
    wear: float
    tank_l: float
    gauge_l: float
    true_gauge_mult: float  # true fuel in tank / gauge reading
    sump_frac: float  # truly unusable fraction of tank
    eta_mult: float  # convoy ETA / point runtime


def _quad_fit(rated_kw: int) -> Callable[[float], float]:
    """Least-squares a + b*kw + c*kw^2 through the four chart points (normal equations)."""
    xs = [f * rated_kw for f in (0.25, 0.5, 0.75, 1.0)]
    ys = [g * GAL_TO_L for g in DSS_CHART_GAL_H[rated_kw]]
    s = [sum(x**k for x in xs) for k in range(5)]
    t = [sum(y * x**k for x, y in zip(xs, ys, strict=True)) for k in range(3)]
    m = [[s[0], s[1], s[2], t[0]], [s[1], s[2], s[3], t[1]], [s[2], s[3], s[4], t[2]]]
    for i in range(3):
        for j in range(i + 1, 3):
            f = m[j][i] / m[i][i]
            m[j] = [a - f * b for a, b in zip(m[j], m[i], strict=True)]
    c = m[2][3] / m[2][2]
    b = (m[1][3] - m[1][2] * c) / m[1][1]
    a = (m[0][3] - m[0][1] * b - m[0][2] * c) / m[0][0]
    floor = 0.1 * ys[-1]
    return lambda kw: max(a + b * kw + c * kw * kw, floor)


def build_cases(seed: int = SEED) -> list[FuelCase]:
    rng = random.Random(seed)
    cases: list[FuelCase] = []
    for regime, ((w0, w1), (l0, l1)) in REGIMES.items():
        for kw in DSS_CHART_GAL_H:
            full_lph = DSS_CHART_GAL_H[kw][3] * GAL_TO_L
            tank = round(full_lph * rng.uniform(8, 48), -1)
            gauge_mult = {
                "nominal": rng.uniform(0.95, 1.05),
                "worn": rng.uniform(0.92, 1.05),
                "adversarial": rng.uniform(0.88, 1.0),
            }[regime]
            cases.append(
                FuelCase(
                    f"{regime}-{kw}kW",
                    kw,
                    regime,
                    round(rng.uniform(0.25, 0.85), 2),
                    round(rng.uniform(l0, l1), 3),
                    round(rng.uniform(w0, w1), 3),
                    tank,
                    round(tank * rng.uniform(0.15, 0.9), 0),
                    round(gauge_mult, 3),
                    round(
                        rng.uniform(0.0, 0.06) if regime == "nominal" else rng.uniform(0.03, 0.10),
                        3,
                    ),
                    round(rng.uniform(0.6, 1.6), 2),
                )
            )
    # hand-written edge cases
    cases += [
        FuelCase("edge-near-idle", 200, "edge", 0.10, 1.0, 1.05, 2000, 1500, 1.0, 0.05, 1.2),
        FuelCase("edge-overload", 150, "edge", 0.95, 1.15, 1.10, 1500, 900, 1.0, 0.05, 1.0),
        FuelCase("edge-almost-empty", 300, "edge", 0.5, 1.0, 1.0, 3000, 200, 1.0, 0.08, 1.0),
        FuelCase("edge-gauge-stuck-high", 100, "edge", 0.5, 1.0, 1.05, 1000, 800, 0.70, 0.05, 1.0),
        FuelCase("edge-new-engine", 250, "edge", 0.6, 0.95, 0.95, 2500, 2000, 1.03, 0.03, 1.4),
        FuelCase("edge-wet-stacking", 60, "edge", 0.2, 1.0, 1.35, 600, 400, 1.0, 0.05, 1.0),
    ]
    return cases


@dataclass(frozen=True, slots=True)
class FuelOutcome:
    case: FuelCase
    truth_min: float
    point_min: float
    nameplate_min: float
    derate20_min: float  # point forecast / 1.2: the red team's own one-line fix
    low_min: float
    high_min: float
    base_plan_ok: bool
    base_plan_util: float
    base_plan_flagged: bool
    range_plan_ok: bool
    range_plan_util: float
    range_plan_flagged: bool  # planner itself says "cannot reach convoy"
    shedall_ok: bool


def _scaled_loads(measured_kw: float) -> list[Load]:
    total = sum(x.kw for x in SOLEC_LOADS)
    return [Load(x.key, x.name, x.tier, x.kw * measured_kw / total, x.utility) for x in SOLEC_LOADS]


def evaluate(c: FuelCase, bands: Bands = DEFAULT_BANDS) -> FuelOutcome:
    genset = chart_genset(c.rated_kw)
    truth_burn = _quad_fit(c.rated_kw)
    load = c.load_frac * c.rated_kw
    true_fuel = max(c.gauge_l * c.true_gauge_mult - c.sump_frac * c.tank_l, 0.0)

    def truth_runtime(kw: float) -> float:
        return true_fuel / (truth_burn(kw * c.true_load_mult) * c.wear) * 60

    rr = runtime_range(genset, load, c.gauge_l, c.tank_l, bands)
    nameplate = c.gauge_l / genset.burn_lph(genset.rated_kw) * 60
    eta = rr.point_min * c.eta_mult

    loads = _scaled_loads(load)
    total_util = sum(x.utility for x in loads) or 1
    base = optimize(loads, eta, SHED_MARGIN_MIN, c.gauge_l, 0.0, genset)
    cand = optimize(
        loads,
        eta,
        SHED_MARGIN_MIN,
        usable_fuel_low(c.gauge_l, c.tank_l, bands),
        0.0,
        derated(genset, bands),
    )
    g2 = sum(x.kw for x in loads if x.tier == "group2")
    return FuelOutcome(
        c,
        truth_runtime(load),
        rr.point_min,
        nameplate,
        rr.point_min / 1.2,
        rr.low_min,
        rr.high_min,
        truth_runtime(base.load_kw) >= eta,
        1 - base.utility_lost / total_util,
        not base.feasible,
        truth_runtime(cand.load_kw) >= eta,
        1 - cand.utility_lost / total_util,
        not cand.feasible,
        truth_runtime(g2) >= eta,
    )


@dataclass(frozen=True, slots=True)
class SyncCase:
    seed: int
    n_tablets: int
    pool_frac: float
    p_link: float
    issuer_up: float
    forge: bool
    issuer_lost: bool


def build_sync_cases(seed: int = SEED) -> list[SyncCase]:
    rng = random.Random(seed + 1)
    cases = [
        SyncCase(
            rng.randrange(10**6),
            rng.randrange(2, 7),
            round(rng.uniform(0.3, 0.8), 2),
            round(rng.uniform(0.05, 0.6), 2),
            round(rng.uniform(0.1, 0.8), 2),
            i % 4 == 0,
            False,
        )
        for i in range(40)
    ]
    cases += [
        SyncCase(7, 5, 0.5, 0.3, 0.0, True, True),  # issuer destroyed
        SyncCase(8, 6, 0.5, 0.02, 0.9, False, False),  # tablets almost never meet
    ]
    return cases


def run_sync(c: SyncCase) -> SyncOutcome:
    # pool is set relative to expected demand (12 requests x ~383 L mean)
    pool = int(12 * 383 * c.pool_frac)
    return simulate_partitions(
        c.seed, c.n_tablets, pool, 12, 30, c.p_link, c.issuer_up, c.forge, c.issuer_lost
    )


@dataclass(frozen=True, slots=True)
class Report:
    fuel: tuple[FuelOutcome, ...]
    sync: tuple[tuple[SyncCase, SyncOutcome], ...]
    sign_ms: float
    verify_ms: float


def run_backtest(seed: int = SEED) -> Report:
    fuel = tuple(evaluate(c) for c in build_cases(seed))
    sync = tuple((c, run_sync(c)) for c in build_sync_cases(seed))
    sk = bytes(range(32))
    t0 = time.perf_counter()
    sig = ed25519.sign(sk, b"x" * 12)
    t1 = time.perf_counter()
    ed25519.verify(ed25519.public_key(sk), b"x" * 12, sig)
    t2 = time.perf_counter()
    return Report(fuel, sync, (t1 - t0) * 1000, (t2 - t1) * 1000)


def unsafe(decision_min: float, truth_min: float) -> bool:
    return decision_min - truth_min > max(UNSAFE_OVERSHOOT_MIN, UNSAFE_OVERSHOOT_REL * truth_min)


def _lost(decision: float, truth: float) -> float:
    """Share of true runtime the decision value leaves unused (pessimism cost)."""
    return max(truth - decision, 0.0) / truth if truth > 0 else 0.0


def summary(report: Report) -> dict[str, float]:
    f = report.fuel
    s = [o for _, o in report.sync]
    return {
        "n_fuel": len(f),
        "unsafe_point": sum(unsafe(o.point_min, o.truth_min) for o in f),
        "unsafe_nameplate": sum(unsafe(o.nameplate_min, o.truth_min) for o in f),
        "unsafe_derate20": sum(unsafe(o.derate20_min, o.truth_min) for o in f),
        "lost_derate20": statistics.median(_lost(o.derate20_min, o.truth_min) for o in f),
        "base_plan_silent_fail": sum(not o.base_plan_ok and not o.base_plan_flagged for o in f),
        "unsafe_low": sum(unsafe(o.low_min, o.truth_min) for o in f),
        "covered": sum(o.low_min <= o.truth_min <= o.high_min for o in f),
        "lost_point": statistics.median(_lost(o.point_min, o.truth_min) for o in f),
        "lost_nameplate": statistics.median(_lost(o.nameplate_min, o.truth_min) for o in f),
        "lost_low": statistics.median(_lost(o.low_min, o.truth_min) for o in f),
        "width": statistics.median(o.high_min / o.low_min for o in f if o.low_min > 0),
        "base_plan_ok": sum(o.base_plan_ok for o in f),
        "range_plan_ok": sum(o.range_plan_ok for o in f),
        "shedall_ok": sum(o.shedall_ok for o in f),
        "range_plan_silent_fail": sum(not o.range_plan_ok and not o.range_plan_flagged for o in f),
        "base_util": statistics.mean(o.base_plan_util for o in f),
        "range_util": statistics.mean(o.range_plan_util for o in f),
        "n_sync": len(s),
        "cand_double": sum(o.candidate_promised_l > o.pool_l for o in s),
        "counter_double": sum(o.counter_promised_l > o.pool_l for o in s),
        "counter_over_l": sum(max(o.counter_promised_l - o.pool_l, 0) for o in s),
        "alloc_revoked_runs": sum(o.allocate_revoked > 0 for o in s),
        "alloc_revoked": sum(o.allocate_revoked for o in s),
        "forged_accepted": sum(o.forged_accepted for o in s),
        "forged_rejected": sum(o.forged_rejected for o in s),
        "rogue_granted": sum(o.rogue_request_granted for o in s),
        "rogue_runs": sum(c.forge for c, _ in report.sync),
        "pending_end": sum(o.candidate_pending_end for o in s),
        "unseen_end": sum(o.issuer_unseen_end for o in s),
        "requests": 12 * len(s),
        "confirm_median": statistics.median(r for o in s for r in o.candidate_rounds_to_confirm),
        "not_converged": sum(not o.converged for o in s),
    }


def _regime_rows(report: Report) -> list[str]:
    rows = []
    for regime in (*REGIMES, "edge"):
        f = [o for o in report.fuel if o.case.regime == regime]
        rows.append(
            f"| {regime} | {len(f)} | {sum(unsafe(o.point_min, o.truth_min) for o in f)} | "
            f"{sum(unsafe(o.nameplate_min, o.truth_min) for o in f)} | "
            f"{sum(unsafe(o.derate20_min, o.truth_min) for o in f)} | "
            f"**{sum(unsafe(o.low_min, o.truth_min) for o in f)}** | "
            f"**{sum(o.range_plan_ok for o in f)}/{len(f)}** |"
        )
    return rows


def _qr(n_chars: int) -> str:
    v = qr_version_m(n_chars)
    return f"v{v}" if v else "> v40 (split into frames)"


def format_markdown(report: Report) -> str:
    m = summary(report)
    n, k = int(m["n_fuel"]), int(m["n_sync"])
    lines = [
        "### LifeClock drill backtest (SYNTHETIC truth, fixed seed)",
        "",
        (
            "| Metric | n | Point (ASPR-style / LifeClock) | Nameplate 100 % | Point ÷ 1.2 | "
            "**Range (low)** |"
        ),
        "|---|---|---|---|---|---|",
        (
            f"| Unsafe over-forecast (> max(15 min, 5 %)) | {n} | "
            f"{m['unsafe_point']:.0f}/{n} | {m['unsafe_nameplate']:.0f}/{n} | "
            f"{m['unsafe_derate20']:.0f}/{n} | **{m['unsafe_low']:.0f}/{n}** |"
        ),
        (
            f"| Median true runtime left unused | {n} | {m['lost_point']:.0%} | "
            f"{m['lost_nameplate']:.0%} | {m['lost_derate20']:.0%} | **{m['lost_low']:.0%}** |"
        ),
        (
            f"| Truth inside [low, high] | {n} | – | – | – | **{m['covered']:.0f}/{n}** "
            f"(median high/low {m['width']:.2f}×) |"
        ),
        (
            f"| Shedding plan reaches convoy (truth) | {n} | {m['base_plan_ok']:.0f}/{n} | "
            f"shed-all {m['shedall_ok']:.0f}/{n} | – | **{m['range_plan_ok']:.0f}/{n}** |"
        ),
        (
            f"| Mean non-critical utility kept | {n} | {m['base_util']:.0%} | 0% | – | "
            f"**{m['range_util']:.0%}** |"
        ),
        (
            f"| Plan fails without warning | {n} | {m['base_plan_silent_fail']:.0f} | – | – | "
            f"**{m['range_plan_silent_fail']:.0f}** |"
        ),
        "",
        (
            "| Regime | n | unsafe: point | nameplate | point ÷ 1.2 | **range low** | "
            "**range plan reaches convoy** |"
        ),
        "|---|---|---|---|---|---|---|",
        *_regime_rows(report),
        "",
        "| Sync metric | runs | Local counter | Merged allocate (LifeClock) | **Single issuer** |",
        "|---|---|---|---|---|",
        (
            f"| Runs with litres promised > pool | {k} | {m['counter_double']:.0f}/{k} "
            f"(+{m['counter_over_l']:.0f} L) | n/a | **{m['cand_double']:.0f}/{k}** |"
        ),
        (
            f"| Promises shown then revoked | {k} | – | {m['alloc_revoked']:.0f} in "
            f"{m['alloc_revoked_runs']:.0f}/{k} runs | **0 (by design)** |"
        ),
        (
            f"| Forged / replayed grants accepted | {k} | – | – | **{m['forged_accepted']:.0f}** "
            f"({m['forged_rejected']:.0f} rejected) |"
        ),
        (
            f"| Rogue-tablet request granted by issuer (honest miss) | {m['rogue_runs']:.0f} | – | – | "
            f"**{m['rogue_granted']:.0f}/{m['rogue_runs']:.0f}** |"
        ),
        (
            f"| Requests still pending at end (cost) | {m['requests']:.0f} | 0 | 0 | "
            f"**{m['pending_end']:.0f}** ({m['unseen_end']:.0f} never reached issuer) |"
        ),
        f"| Median rounds request→confirmed | – | 0 | 0 | **{m['confirm_median']:.0f}** |",
        f"| Runs not converged after 30 rounds | {k} | – | – | **{m['not_converged']:.0f}** |",
        "",
        "| Payload | bytes | base64url chars | QR version (ECC M, byte mode) |",
        "|---|---|---|---|",
    ]
    for label, nb in (
        ("1 request", REQ_BYTES),
        ("1 signed grant", GRANT_BYTES),
        ("4 grants (one QR delta)", 4 * GRANT_BYTES),
        ("10 requests + 10 grants", 10 * (REQ_BYTES + GRANT_BYTES)),
        ("25 requests + 25 grants", 25 * (REQ_BYTES + GRANT_BYTES)),
    ):
        lines.append(f"| {label} | {nb} | {b64_len(nb)} | {_qr(b64_len(nb))} |")
    lines += [
        "",
        (
            f"Pure-Python Ed25519 (not the browser path): sign {report.sign_ms:.1f} ms, "
            f"verify {report.verify_ms:.1f} ms."
        ),
        "",
        "**Misses (range low over-forecast):** "
        + (
            ", ".join(
                f"{o.case.case_id} (+{o.low_min - o.truth_min:.0f} min)"
                for o in report.fuel
                if unsafe(o.low_min, o.truth_min)
            )
            or "none"
        ),
        "",
        "**Range plans that fail in truth:** "
        + (
            ", ".join(
                o.case.case_id + (" (flagged)" if o.range_plan_flagged else " (silent)")
                for o in report.fuel
                if not o.range_plan_ok
            )
            or "none"
        ),
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, printer: Callable[[str], object] = print) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)
    report = run_backtest(args.seed)
    printer(format_markdown(report))
    m = summary(report)
    ok = (
        m["cand_double"] == 0 and m["forged_accepted"] == 0 and m["unsafe_low"] <= m["unsafe_point"]
    )
    return 0 if ok else 1
