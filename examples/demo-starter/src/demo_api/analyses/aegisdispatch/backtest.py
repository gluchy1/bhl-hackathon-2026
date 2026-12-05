import argparse
import sys
from dataclasses import dataclass

from .routing import find_route
from .scenario import DETOUR, FLOOD, MAP, burst, report
from .trust import Report, assess


@dataclass(frozen=True)
class Case:
    name: str
    reports: list[Report]
    truth: set[int]
    limitation: str = ""


def cases() -> list[Case]:
    crew = report(FLOOD, "road-crew", 18, field=True)
    return [
        Case("Quiet shift", [], set()),
        Case(
            "Repeated rumor",
            [report(FLOOD, "same-account", 7 * i) for i in range(5)],
            set(),
        ),
        Case("False burst", burst(FLOOD, 24), set()),
        Case("Verified flooding amid detour spam", [*burst(DETOUR, 24), crew], {FLOOD}),
        Case(
            "One honest witness",
            [report(FLOOD, "resident", 8)],
            {FLOOD},
            "One truthful resident is held for review; the first-report baseline closes Solec.",
        ),
        Case(
            "Independent witnesses",
            [report(FLOOD, f"resident-{i}", i * 15) for i in range(3)],
            {FLOOD},
        ),
        Case(
            "Crowd at a real flood",
            [report(FLOOD, f"resident-{i}", 1) for i in range(6)],
            {FLOOD},
            "The burst rule discounts six genuine witnesses and leaves the flooded road open.",
        ),
        Case(
            "Both corridors blocked",
            [crew, report(DETOUR, "second-crew", 35, field=True)],
            {FLOOD, DETOUR},
        ),
        Case(
            "Coordinated slow rumor",
            [report(DETOUR, f"account-{i}", i * 15) for i in range(3)],
            set(),
            "Three accounts posting slowly enough force a false closure on Kruczkowskiego.",
        ),
        Case(
            "Witnesses at opposite ends",
            [
                report(FLOOD, "resident-a", 1, offset=-0.0007),
                report(FLOOD, "resident-b", 25, offset=0.0007),
                report(FLOOD, "resident-c", 47, offset=0.0008),
            ],
            {FLOOD},
            "The 90 m clustering radius splits reports on the same road; neither cluster confirms it.",
        ),
        Case(
            "Bad field confirmation",
            [report(FLOOD, "road-crew", 10, field=True)],
            set(),
            "A wrong field confirmation alone closes Solec and sends the ambulance on a detour.",
        ),
    ]


@dataclass
class Counts:
    false_closures: int = 0
    missed_closures: int = 0
    safe_routes: int = 0
    unsafe_routes: int = 0
    unnecessary_stops: int = 0

    def update(self, predicted: set[int], truth: set[int], can_arrive: bool) -> None:
        self.false_closures += len(predicted - truth)
        self.missed_closures += len(truth - predicted)
        route = find_route(MAP, predicted)
        if route is None:
            self.unnecessary_stops += can_arrive
        elif set(route.road_ids) & truth:
            self.unsafe_routes += 1
        else:
            self.safe_routes += 1


def evaluate(corpus: list[Case]) -> tuple[Counts, Counts, list[str]]:
    baseline, candidate = Counts(), Counts()
    misses = []
    for case in corpus:
        first_report = {report.road_id for report in case.reports}
        trusted = {cluster.road_id for cluster in assess(case.reports) if cluster.confirmed}
        can_arrive = find_route(MAP, case.truth) is not None
        baseline.update(first_report, case.truth, can_arrive)
        candidate.update(trusted, case.truth, can_arrive)
        if trusted != case.truth:
            misses.append(f"{case.name}: {case.limitation}")
    return baseline, candidate, misses


def redteam() -> None:
    """Run the pre-registered red-team cases; only the case set and thresholds differ."""
    from .redteam_cases import THRESHOLDS, redteam_cases

    suite = redteam_cases()
    invalid = [c for c in suite if not c.valid]
    valid = [c for c in suite if c.valid]
    corpus = [c.to_case() for c in valid]
    baseline, candidate, misses = evaluate(corpus)
    print("Red-team suite (pre-registered, blind). Both methods use the same A*.")
    print()
    print("| Case | Category | Truth | First report closes | Trust engine closes |")
    print("| --- | --- | --- | --- | --- |")
    for rc in valid:
        first = sorted({r.road_id for r in rc.reports})
        trusted = sorted({c.road_id for c in assess(rc.reports) if c.confirmed})
        print(f"| {rc.name} | {rc.category} | {sorted(rc.truth)} | {first} | {trusted} |")
    print()
    print(
        "| Method | n | False closures | Missed closures | Safe routes | Unsafe routes | "
        "Unnecessary no-route |"
    )
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, stats in [("First report closes road", baseline), ("Trust engine", candidate)]:
        print(
            f"| {label} | {len(corpus)} | {stats.false_closures} | {stats.missed_closures} | "
            f"{stats.safe_routes} | {stats.unsafe_routes} | {stats.unnecessary_stops} |"
        )
    print("\n### Pre-registered thresholds")
    for t in THRESHOLDS:
        value = t.measure(baseline, candidate, len(corpus), len(misses))
        verdict = "PASS" if t.passes(value, baseline, candidate, len(corpus)) else "FAIL"
        print(f"- {t.id}: {verdict} (measured {value:g}) - {t.description}")
    print("\n### Trust engine misses")
    for miss in misses:
        print(f"- {miss}")
    for rc in invalid:
        print(f"- INVALID {rc.name}: {rc.invalid_reason}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="AegisDispatch backtest")
    parser.add_argument("--suite", choices=["exercise", "redteam"], default="exercise")
    if parser.parse_args(argv or []).suite == "redteam":
        redteam()
        return
    corpus = cases()
    baseline, candidate, misses = evaluate(corpus)
    print(
        "Deterministic exercise cases, not historical incident data. Both methods use the same A*."
    )
    print()
    print(
        "| Method | n | False closures | Missed closures | Safe routes | Unsafe routes | "
        "Unnecessary no-route |"
    )
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, stats in [("First report closes road", baseline), ("Trust engine", candidate)]:
        print(
            f"| {label} | {len(corpus)} | {stats.false_closures} | {stats.missed_closures} | "
            f"{stats.safe_routes} | {stats.unsafe_routes} | {stats.unnecessary_stops} |"
        )
    print("\n### Honest misses")
    for miss in misses:
        print(f"- {miss}")


if __name__ == "__main__":
    main(sys.argv[1:])
