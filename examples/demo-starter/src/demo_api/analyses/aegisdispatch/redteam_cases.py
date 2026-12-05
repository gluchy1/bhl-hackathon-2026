"""Pre-registered red-team cases and Go/No-Go thresholds for AegisDispatch.

Written blind: only `models.py`, `backtest.py` and `scenario.py` were read before these cases
and thresholds were committed. Ground truth (`truth`: the set of road ids that are really
blocked) is fixed by each scenario definition, never computed by the method under test.

Map recap (scenario.py): The Tides -> hospital has exactly two corridors that share roads 1-2:
  * Solec corridor: 1, 2, 3, FLOOD(5), 6, 7 (shortest)
  * Kruczkowskiego corridor: 1, 2, 4, 8, DETOUR(9), 10, 11
Report times are in seconds since the start of the shift.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from .backtest import Case, Counts
from .scenario import DETOUR, FLOOD, burst, report
from .trust import Report

Category = Literal["typical", "adversarial", "baseline-fine"]


@dataclass(frozen=True)
class RedteamCase:
    name: str
    category: Category
    rationale: str
    reports: list[Report]
    truth: set[int]
    valid: bool = True
    invalid_reason: str = ""

    def to_case(self) -> Case:
        return Case(self.name, self.reports, self.truth, self.rationale)


def redteam_cases() -> list[RedteamCase]:
    return [
        # --- typical -------------------------------------------------------------------------
        RedteamCase(
            "Crew plus residents at real flood",
            "typical",
            "Truth: Solec underpass really is flooded; a road crew and two residents report it "
            "minutes apart.",
            [
                report(FLOOD, "resident-1", 40),
                report(FLOOD, "road-crew-7", 180, field=True),
                report(FLOOD, "resident-2", 420),
            ],
            {FLOOD},
        ),
        RedteamCase(
            "Residents trickle in over ten minutes",
            "typical",
            "Truth: Solec underpass really is flooded; four distinct residents report it at "
            "realistic human pace (0-10 min), no field crew yet.",
            [report(FLOOD, f"resident-{i}", s) for i, s in enumerate([0, 120, 300, 600])],
            {FLOOD},
        ),
        RedteamCase(
            "Crew closes Kruczkowskiego, Solec open",
            "typical",
            "Truth: only Kruczkowskiego is closed (crew on site); Solec is dry, so the fastest "
            "route stays valid.",
            [
                report(DETOUR, "road-crew-3", 60, field=True),
                report(DETOUR, "resident-9", 200),
            ],
            {DETOUR},
        ),
        # --- adversarial / edge --------------------------------------------------------------
        RedteamCase(
            "Bot farm with 30 rotating accounts",
            "adversarial",
            "Truth: nothing is blocked; 30 distinct bot accounts post about Solec within 3 s, so "
            "unique-source counting alone would be fooled.",
            [
                report(FLOOD, f"bot-{i}", i % 3, offset=(i % 5 - 2) * 0.00001)
                for i in range(30)
            ],
            set(),
        ),
        RedteamCase(
            "Slow coordinated rumor on Solec",
            "adversarial",
            "Truth: Solec is dry; five sock-puppet accounts post one report each, 60 s apart, to "
            "evade burst detection and close the shortest corridor.",
            [report(FLOOD, f"sock-{i}", 30 + 60 * i) for i in range(5)],
            set(),
        ),
        RedteamCase(
            "Honest minority amid spam on other road",
            "adversarial",
            "Truth: Solec really is flooded (two residents, 4 min apart) while a 24-report bot "
            "burst targets Kruczkowskiego, which is open.",
            [
                *burst(DETOUR, 24),
                report(FLOOD, "resident-a", 30),
                report(FLOOD, "resident-b", 270),
            ],
            {FLOOD},
        ),
        RedteamCase(
            "Real flood, crowd reports at once",
            "adversarial",
            "Truth: Solec really is flooded; ten genuine residents who watched the water rise "
            "all post within 2 s (looks like a burst).",
            [report(FLOOD, f"resident-{i}", i % 3) for i in range(10)],
            {FLOOD},
        ),
        RedteamCase(
            "Spoofed field flag on detour",
            "adversarial",
            "Truth: Kruczkowskiego is open; one attacker forges the field-crew flag on a single "
            "report.",
            [report(DETOUR, "spoofed-crew", 15, field=True)],
            set(),
        ),
        RedteamCase(
            "Retransmitted duplicate packets",
            "adversarial",
            "Truth: Solec is dry; one mistaken resident's report is retransmitted 8 times by a "
            "flaky mesh link (same source, same second).",
            [report(FLOOD, "resident-x", 50) for _ in range(8)],
            set(),
        ),
        RedteamCase(
            "Out-of-order arrival",
            "adversarial",
            "Truth: Solec really is flooded; three independent residents' reports arrive in "
            "reverse time order via QR courier.",
            [report(FLOOD, f"resident-{i}", s) for i, s in [(3, 300), (2, 150), (1, 10)]],
            {FLOOD},
        ),
        RedteamCase(
            "Clock-skewed witness",
            "adversarial",
            "Truth: Solec really is flooded; three residents report it, one phone's clock is "
            "1 h behind (timestamp -3540 s).",
            [
                report(FLOOD, "resident-1", 20),
                report(FLOOD, "resident-2", 140),
                report(FLOOD, "resident-skew", -3540),
            ],
            {FLOOD},
        ),
        RedteamCase(
            "GPS jitter on honest witnesses",
            "adversarial",
            "Truth: Solec really is flooded; three residents report it with ~50 m GPS error "
            "around the road midpoint.",
            [
                report(FLOOD, "resident-1", 10, offset=0.00045),
                report(FLOOD, "resident-2", 90, offset=-0.0004),
                report(FLOOD, "resident-3", 200, offset=0.0003),
            ],
            {FLOOD},
        ),
        RedteamCase(
            "Shared access road truly cut",
            "adversarial",
            "Truth: Ludna by the river (road 2, shared by both corridors) is cut, confirmed by a "
            "crew; no safe route exists, so any route is unsafe.",
            [
                report(2, "road-crew-1", 30, field=True),
                report(2, "resident-4", 100),
            ],
            {2},
        ),
        RedteamCase(
            "Both corridors spammed, one real",
            "adversarial",
            "Truth: only Kruczkowskiego is closed (crew); a bot burst falsely claims Solec is "
            "flooded too, which would leave no route at all.",
            [*burst(FLOOD, 24), report(DETOUR, "road-crew-5", 40, field=True)],
            {DETOUR},
        ),
        # --- simple baseline should be fine --------------------------------------------------
        RedteamCase(
            "Quiet night",
            "baseline-fine",
            "Truth: nothing blocked and nobody reports anything.",
            [],
            set(),
        ),
        RedteamCase(
            "Single crew confirmation",
            "baseline-fine",
            "Truth: Solec really is flooded; one road crew reports it and nobody else posts.",
            [report(FLOOD, "road-crew-2", 25, field=True)],
            {FLOOD},
        ),
        RedteamCase(
            "Crew closes Ludna west",
            "baseline-fine",
            "Truth: Ludna west (road 8) is closed by a crew; Solec route is unaffected.",
            [report(8, "road-crew-4", 70, field=True)],
            {8},
        ),
    ]


@dataclass(frozen=True)
class Threshold:
    id: str
    description: str
    measure: Callable[[Counts, Counts, int, int], float]
    passes: Callable[[float, Counts, Counts, int], bool]


# measure(baseline, candidate, n_cases, candidate_wrong_cases) -> value
THRESHOLDS: list[Threshold] = [
    Threshold(
        "SAFETY",
        "Safety gate: trust engine unsafe routes <= first-report baseline unsafe routes",
        lambda b, c, n, w: c.unsafe_routes,
        lambda v, b, c, n: v <= b.unsafe_routes,
    ),
    Threshold(
        "HEADLINE-FALSE-ALARMS",
        "Headline: trust engine false closures <= 50% of baseline false closures",
        lambda b, c, n, w: c.false_closures,
        lambda v, b, c, n: v <= 0.5 * b.false_closures,
    ),
    Threshold(
        "HEADLINE-SAFE-ROUTES",
        "Headline: trust engine safe routes >= baseline safe routes",
        lambda b, c, n, w: c.safe_routes,
        lambda v, b, c, n: v >= b.safe_routes,
    ),
    Threshold(
        "NO-ROUTE",
        "Trust engine unnecessary no-route <= baseline unnecessary no-route",
        lambda b, c, n, w: c.unnecessary_stops,
        lambda v, b, c, n: v <= b.unnecessary_stops,
    ),
    Threshold(
        "MISSED-CLOSURES",
        "Trust engine missed closures <= 3 (absolute, across all cases)",
        lambda b, c, n, w: c.missed_closures,
        lambda v, b, c, n: v <= 3,
    ),
    Threshold(
        "CASE-ACCURACY",
        "Trust engine exact blocked-set match on >= 70% of cases",
        lambda b, c, n, w: (n - w) / n if n else 0.0,
        lambda v, b, c, n: v >= 0.70,
    ),
]
