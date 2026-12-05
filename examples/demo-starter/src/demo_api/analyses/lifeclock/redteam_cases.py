"""Pre-registered red-team cases and Go/No-Go thresholds for LifeClock Pro + Convoy Link.

Authored blind to `survival.py`, `crdt.py`, `codec.py`, `pipeline.py`, and `tests/test_lifeclock.py`.
Every case defines its own physical reality (true burn curve with unknown `aging`, convoy ETA,
and reserve fuel claims) independent of the method under test.
"""

from dataclasses import dataclass
from typing import Literal

from demo_api.analyses.lifeclock.backtest import Case, Claim

CaseCategory = Literal["typical", "adversarial", "baseline_ok"]
ThresholdMetric = Literal[
    "survivable_plans_delta",
    "unsafe_overforecast_delta",
    "ttz_mae_ratio",
    "utility_retained_gain_pp",
    "g2_served_gain_pp",
]


@dataclass(frozen=True, slots=True)
class RedTeamCase:
    case: Case
    category: CaseCategory
    ground_truth: str
    rationale: str


@dataclass(frozen=True, slots=True)
class Threshold:
    name: str
    metric: ThresholdMetric
    op: Literal[">=", "<="]
    limit: float
    safety_gate: bool
    rationale: str


REDTEAM_SPECS: tuple[RedTeamCase, ...] = (
    # --- Typical cases (4) ---
    RedTeamCase(
        case=Case(
            "rt-typical-regional-hospital",
            "Regional hospital, 12 h detour, slight wear, two-tablet fuel conflict",
            rated_kw=350.0,
            idle_lph=7.5,
            linear=0.185,
            quad=0.00015,
            aging=1.03,
            load_scale=1.1,
            fuel_l=480.0,
            battery_kwh=30.0,
            eta_min=720,
            margin_min=120,
            pool_l=1200,
            claims=(Claim("oiom", 750, 90), Claim("machine_room", 700, 115)),
        ),
        category="typical",
        ground_truth=(
            "True burn is 1.03x datasheet on a 350 kW genset, convoy arrives at 720 min, and "
            "the 1200 L pool can fully cover OIOM (750 L) but not both claims (1450 L)."
        ),
        rationale="Typical mid-size hospital blackout with mild genset wear and late machine-room write.",
    ),
    RedTeamCase(
        case=Case(
            "rt-typical-pharma-coldchain",
            "Smaller clinic / cold-chain depot (60% scale), 10 h outage, tuned engine",
            rated_kw=200.0,
            idle_lph=4.5,
            linear=0.19,
            quad=0.00022,
            aging=0.98,
            load_scale=0.6,
            fuel_l=240.0,
            battery_kwh=18.0,
            eta_min=600,
            margin_min=90,
            pool_l=1500,
            claims=(Claim("oiom", 400, 50), Claim("machine_room", 500, 65)),
        ),
        category="typical",
        ground_truth=(
            "True burn is 0.98x datasheet at 60% load scale, convoy arrives at 600 min, and "
            "both claims (900 L total) fit inside the 1500 L pool."
        ),
        rationale="Typical smaller facility where selective shedding should bridge a 10 h outage.",
    ),
    RedTeamCase(
        case=Case(
            "rt-typical-winter-peak",
            "Winter storm peak load (125% scale), 14 h snow delay, three-way pool conflict",
            rated_kw=400.0,
            idle_lph=9.0,
            linear=0.18,
            quad=0.00014,
            aging=1.05,
            load_scale=1.25,
            fuel_l=620.0,
            battery_kwh=35.0,
            eta_min=840,
            margin_min=150,
            pool_l=1200,
            claims=(
                Claim("oiom", 600, 80),
                Claim("or", 450, 95),
                Claim("machine_room", 650, 110),
            ),
        ),
        category="typical",
        ground_truth=(
            "True burn is 1.05x datasheet under winter load, convoy arrives at 840 min, and "
            "the 1200 L pool covers both Group 2 units (1050 L) but not all three claims (1700 L)."
        ),
        rationale="Typical winter crisis combining elevated load with two Group 2 wards vs machine room.",
    ),
    RedTeamCase(
        case=Case(
            "rt-typical-hospital-his-ups",
            "Hospital with larger 60 kWh UPS wing, 8 h outage, nominal genset",
            rated_kw=300.0,
            idle_lph=6.2,
            linear=0.185,
            quad=0.00018,
            aging=1.0,
            load_scale=0.85,
            fuel_l=290.0,
            battery_kwh=60.0,
            eta_min=480,
            margin_min=90,
        ),
        category="typical",
        ground_truth=(
            "True burn equals datasheet (aging 1.0); 290 L fuel plus 60 kWh UPS must cover 480 min."
        ),
        rationale="Typical facility with sizeable UPS buffer where selective load shedding adds value.",
    ),
    # --- Adversarial and edge cases (9) ---
    RedTeamCase(
        case=Case(
            "rt-adv-worn-tight-margin",
            "Fouled injectors (+22% burn) with tight 45 min safety margin",
            rated_kw=300.0,
            idle_lph=6.0,
            linear=0.185,
            quad=0.00018,
            aging=1.22,
            load_scale=1.0,
            fuel_l=399.0,
            battery_kwh=25.0,
            eta_min=630,
            margin_min=45,
        ),
        category="adversarial",
        ground_truth=(
            "True burn is 1.22x datasheet and convoy arrives at 630 min; deep shedding survives, "
            "while datasheet-tight partial shedding risks fuel exhaustion."
        ),
        rationale="Targets datasheet-blind optimization risk on worn hardware with tight safety margin.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-severe-wear-moderate-margin",
            "Cold-soaked neglected genset (+30% burn) despite standard 120 min margin",
            rated_kw=300.0,
            idle_lph=6.5,
            linear=0.185,
            quad=0.00018,
            aging=1.30,
            load_scale=1.0,
            fuel_l=460.0,
            battery_kwh=25.0,
            eta_min=720,
            margin_min=120,
        ),
        category="adversarial",
        ground_truth=(
            "True burn is 1.30x datasheet and convoy arrives at 720 min; the unmodeled 30% burn "
            "penalty exceeds a 120 min datasheet cushion."
        ),
        rationale="Tests whether a standard 2 h margin fails under severe uncalibrated engine wear.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-zero-margin-slight-wear",
            "Operator sets 0 min margin on an 8% degraded genset",
            rated_kw=300.0,
            idle_lph=6.0,
            linear=0.185,
            quad=0.00018,
            aging=1.08,
            load_scale=1.0,
            fuel_l=410.0,
            battery_kwh=25.0,
            eta_min=690,
            margin_min=0,
        ),
        category="adversarial",
        ground_truth=(
            "True burn is 1.08x datasheet with zero safety margin; any plan sized tightly to "
            "690 min on datasheet burn runs dry before the convoy."
        ),
        rationale="Stress-tests zero-margin fragility when an operator demands minimal load shedding.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-oversized-light-load",
            "Small 45% load facility on oversized 600 kW genset with 22 L/h idle draw",
            rated_kw=600.0,
            idle_lph=22.0,
            linear=0.17,
            quad=0.00008,
            aging=1.02,
            load_scale=0.45,
            fuel_l=420.0,
            battery_kwh=15.0,
            eta_min=600,
            margin_min=90,
        ),
        category="adversarial",
        ground_truth=(
            "True burn is dominated by 22 L/h idle draw at very low load factor; convoy arrives "
            "at 600 min and linear burn scaling severely over-forecasts TTZ."
        ),
        rationale="Stresses low-load extrapolation where oversized standby gensets waste fuel at idle.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-high-quad-worn",
            "Low-idle, steep-quadratic genset curve with 12% wear",
            rated_kw=300.0,
            idle_lph=1.5,
            linear=0.15,
            quad=0.00055,
            aging=1.12,
            load_scale=1.0,
            fuel_l=430.0,
            battery_kwh=25.0,
            eta_min=600,
            margin_min=60,
        ),
        category="adversarial",
        ground_truth=(
            "True burn is strongly convex with 1.12x wear and tiny idle burn; linear scaling from "
            "rated load overestimates partial-load burn, accidentally cushioning the wear."
        ),
        rationale="Adversarial curve shape where linear scaling is conservative and can rival the datasheet.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-clock-skew-3way",
            "Maszynownia tablet clock skewed +1 h ahead of OIOM and OR during 3-way conflict",
            rated_kw=300.0,
            idle_lph=6.0,
            linear=0.185,
            quad=0.00018,
            aging=1.0,
            load_scale=1.0,
            fuel_l=420.0,
            battery_kwh=25.0,
            eta_min=780,
            margin_min=120,
            pool_l=1100,
            claims=(
                Claim("oiom", 550, 100),
                Claim("or", 500, 120),
                Claim("machine_room", 900, 3700),
            ),
        ),
        category="adversarial",
        ground_truth=(
            "Pool of 1100 L covers both Group 2 units (1050 L total) despite Maszynownia's "
            "+3600 s clock skew; convoy arrives at 780 min."
        ),
        rationale="Tests severe offline clock skew on a non-critical tablet attempting to starve Group 2.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-overloaded-g2-pool",
            "Overloaded pool: OIOM + OR alone exceed 800 L tank while machine room writes last",
            rated_kw=300.0,
            idle_lph=6.0,
            linear=0.185,
            quad=0.00018,
            aging=1.0,
            load_scale=1.0,
            fuel_l=399.0,
            battery_kwh=25.0,
            eta_min=660,
            margin_min=120,
            pool_l=800,
            claims=(
                Claim("oiom", 600, 100),
                Claim("or", 550, 110),
                Claim("machine_room", 500, 130),
            ),
        ),
        category="adversarial",
        ground_truth=(
            "Two Group 2 claims (1150 L) exceed the 800 L pool, so at most one Group 2 consumer "
            "can be fully served while machine_room receives 0 L."
        ),
        rationale="Tests overloaded Group 2 triage where even priority resolution cannot satisfy everyone.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-ooo-and-tie-claims",
            "Out-of-order stale OIOM packet + exact timestamp tie between OR and machine_room",
            rated_kw=300.0,
            idle_lph=6.0,
            linear=0.185,
            quad=0.00018,
            aging=1.0,
            load_scale=1.0,
            fuel_l=399.0,
            battery_kwh=25.0,
            eta_min=660,
            margin_min=120,
            pool_l=1050,
            claims=(
                Claim("oiom", 650, 150),
                Claim("oiom", 200, 90),
                Claim("machine_room", 700, 150),
                Claim("or", 400, 150),
            ),
        ),
        category="adversarial",
        ground_truth=(
            "Stale OIOM claim (t=90) must not overwrite newer 650 L claim (t=150), and Group 2 "
            "claims (650 + 400 = 1050 L) exactly fit the 1050 L pool despite the t=150 tie."
        ),
        rationale="Probes out-of-order CRDT packet arrival and equal-timestamp tie-breaking.",
    ),
    RedTeamCase(
        case=Case(
            "rt-adv-barely-impossible",
            "24 h regional blackout with 320 L diesel and 5% engine wear (unsurvivable)",
            rated_kw=300.0,
            idle_lph=6.0,
            linear=0.185,
            quad=0.00018,
            aging=1.05,
            load_scale=1.0,
            fuel_l=320.0,
            battery_kwh=20.0,
            eta_min=1440,
            margin_min=120,
        ),
        category="adversarial",
        ground_truth=(
            "Unsurvivable: 320 L fuel and 20 kWh UPS at 1.05x burn cannot bridge 1440 min even "
            "after shedding every non-critical load."
        ),
        rationale="Tests unfeasible long outage to ensure the planner flags deficit honestly.",
    ),
    # --- Baseline-friendly cases (3) ---
    RedTeamCase(
        case=Case(
            "rt-base-ample-modern",
            "Modern low-idle genset with 1600 L tank, 9 h outage, uncontested pool",
            rated_kw=300.0,
            idle_lph=2.0,
            linear=0.20,
            quad=0.00005,
            aging=1.0,
            load_scale=1.0,
            fuel_l=1600.0,
            battery_kwh=30.0,
            eta_min=540,
            margin_min=120,
            pool_l=2000,
            claims=(Claim("oiom", 500, 100), Claim("machine_room", 600, 110)),
        ),
        category="baseline_ok",
        ground_truth=(
            "Ample 1600 L tank easily covers 540 + 120 min at full load with near-linear burn; "
            "1100 L total claims fit inside the 2000 L pool."
        ),
        rationale="Simple baseline is fine: zero shedding needed and near-linear fuel curve.",
    ),
    RedTeamCase(
        case=Case(
            "rt-base-linear-g2-last",
            "Near-linear genset and Group 2 tablets happen to write last in contested pool",
            rated_kw=300.0,
            idle_lph=0.5,
            linear=0.21,
            quad=0.0,
            aging=1.0,
            load_scale=1.0,
            fuel_l=399.0,
            battery_kwh=25.0,
            eta_min=540,
            margin_min=60,
            pool_l=1200,
            claims=(
                Claim("machine_room", 700, 50),
                Claim("or", 500, 100),
                Claim("oiom", 600, 120),
            ),
        ),
        category="baseline_ok",
        ground_truth=(
            "True burn is nearly linear (0.5 L/h idle, 0 quad) and Group 2 writes are latest "
            "(t=100, t=120 > t=50), so LWW also serves both Group 2 claims."
        ),
        rationale="Baseline-friendly case where linear burn and LWW ordering match the true outcome.",
    ),
    RedTeamCase(
        case=Case(
            "rt-base-ups-heavy-short",
            "Short 4 h outage on a clinic with 160 kWh UPS and small 90 L day tank",
            rated_kw=200.0,
            idle_lph=3.5,
            linear=0.19,
            quad=0.00012,
            aging=1.0,
            load_scale=0.6,
            fuel_l=90.0,
            battery_kwh=160.0,
            eta_min=240,
            margin_min=30,
        ),
        category="baseline_ok",
        ground_truth=(
            "Large 160 kWh UPS dominates total survival past 240 min even after the 90 L tank "
            "runs dry; both baseline and LifeClock survive."
        ),
        rationale="UPS-dominated short outage where fuel-curve nonlinearity barely affects survival.",
    ),
)

REDTEAM_CASES: tuple[Case, ...] = tuple(spec.case for spec in REDTEAM_SPECS)

THRESHOLDS: list[Threshold] = [
    Threshold(
        name="Safety gate: survivable plans reaching convoy (LifeClock - Baseline >= 0)",
        metric="survivable_plans_delta",
        op=">=",
        limit=0.0,
        safety_gate=True,
        rationale=(
            "LifeClock must never let more survivable facilities run dry before the convoy "
            "than the simple shed-all baseline."
        ),
    ),
    Threshold(
        name="Safety gate: unsafe TTZ over-forecasts > +15 min (LifeClock - Baseline <= 0)",
        metric="unsafe_overforecast_delta",
        op="<=",
        limit=0.0,
        safety_gate=True,
        rationale=(
            "LifeClock must produce no more dangerously optimistic TTZ forecasts (> +15 min "
            "over truth) than the linear baseline."
        ),
    ),
    Threshold(
        name="Headline claim: TTZ forecast MAE ratio (LifeClock / Baseline <= 0.65)",
        metric="ttz_mae_ratio",
        op="<=",
        limit=0.65,
        safety_gate=False,
        rationale=(
            "Non-linear datasheet modeling should cut mean absolute TTZ forecast error by at "
            "least 35% versus linear scaling across mixed typical and adversarial cases."
        ),
    ),
    Threshold(
        name="Headline claim: non-critical utility retained gain (LifeClock - Baseline >= +15.0 pp)",
        metric="utility_retained_gain_pp",
        op=">=",
        limit=15.0,
        safety_gate=False,
        rationale=(
            "Selective load shedding should preserve at least 15 percentage points more "
            "non-critical hospital utility than shed-all on survivable cases."
        ),
    ),
    Threshold(
        name="Headline claim: Group 2 fuel served in contested pools (LifeClock - LWW >= +20.0 pp)",
        metric="g2_served_gain_pp",
        op=">=",
        limit=20.0,
        safety_gate=False,
        rationale=(
            "Priority-aware CRDT conflict resolution should serve at least 20 percentage points "
            "more Group 2 fuel claims in full than LWW across contested multi-tablet pools."
        ),
    ),
]
