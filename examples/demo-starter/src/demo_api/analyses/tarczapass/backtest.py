"""Offline backtest: naive offline sync baseline vs TarczaPass on deterministic blackout cases.

Run: `uv run --locked python -m demo_api.analyses.tarczapass.backtest [--suite redteam]`

Baseline ("naive offline sync") uses the same Ed25519 checks at the till (no strawman), but
    - no offline floor limit at the till,
    - stock synced as last-writer-wins snapshots per shop,
    - first-arrival-wins clearing (a later receipt for a seen serial is refused payment),
    - JSON wire format,
    - SafeRoster as an exact list of 8-byte pass tags (0 false positives, 8 B per evacuee).
TarczaPass uses floor limit + PN-Counter + deterministic clearing that pays every merchant whose
receipt passed offline checks + binary packets + a fixed-size Bloom filter.
"""

from __future__ import annotations

import argparse
import operator
import sys
from collections.abc import Sequence
from dataclasses import dataclass

from demo_api.analyses.tarczapass.engine import (
    Simulation,
    baseline_scenario,
    scenario_from_request,
    simulate,
)
from demo_api.analyses.tarczapass.models import TarczaPassRequest
from demo_api.analyses.tarczapass.redteam_cases import THRESHOLDS, build_cases


@dataclass(frozen=True)
class Case:
    case_id: str
    request: TarczaPassRequest
    notes: str


CASES: tuple[Case, ...] = (
    Case("blackout_90s", TarczaPassRequest(), "Default 90 s demo story"),
    Case(
        "double_spend_burst",
        TarczaPassRequest(scenario="double_spend_burst"),
        "One copied voucher spent at 5 tills",
    ),
    Case("last_insulin_vial", TarczaPassRequest(insulin_stock=1), "Two tills sell the last vial"),
    Case("no_insulin", TarczaPassRequest(insulin_stock=0), "Pharmacy empty before blackout"),
    Case(
        "tight_floor_limit",
        TarczaPassRequest(offline_floor_limit_pln=100),
        "100 zł per-till offline cap",
    ),
    Case(
        "burst_tight_limit",
        TarczaPassRequest(scenario="double_spend_burst", offline_floor_limit_pln=100),
        "Burst attack vs 100 zł cap",
    ),
    Case(
        "overloaded_shelter",
        TarczaPassRequest(evacuees_szkola=3000),
        "3000 evacuees in a 1 KB filter",
    ),
    Case(
        "overloaded_big_filter",
        TarczaPassRequest(evacuees_szkola=3000, bloom_bytes=4096, bloom_hashes=7),
        "3000 evacuees in a 4 KB filter",
    ),
    Case(
        "tiny_shelters",
        TarczaPassRequest(evacuees_szkola=40, evacuees_hala=20),
        "60 evacuees total",
    ),
    Case(
        "single_hash_bloom",
        TarczaPassRequest(bloom_hashes=1),
        "Mis-tuned Bloom (k=1)",
    ),
)


@dataclass(frozen=True)
class Row:
    case_id: str
    notes: str
    double_spends: tuple[int, int]
    caught: int
    legit_refused: tuple[int, int]
    unpaid: tuple[int, int]
    exposure: tuple[float, float]
    stock_err: tuple[int, int]
    hidden_oversell: tuple[int, int]
    false_safe: tuple[int, int]
    probes: int
    sync_bytes: tuple[int, int]
    roster_bytes: tuple[int, int]


def evaluate(case: Case) -> Row:
    scenario = scenario_from_request(case.request)
    cand: Simulation = simulate(scenario)
    base: Simulation = simulate(baseline_scenario(scenario))
    c, b = cand.result, base.result

    def stock_error(sim: Simulation, use_lww: bool) -> tuple[int, int]:
        err = hidden = 0
        for row, truth in zip(sim.result.stock, sim.truth.true_stock.values(), strict=True):
            reported = row.lww_remaining if use_lww else row.crdt_remaining
            err += abs(reported - truth)
            hidden += int(truth < 0 and reported >= 0)
        return err, hidden

    b_err, b_hidden = stock_error(base, use_lww=True)
    c_err, c_hidden = stock_error(cand, use_lww=False)
    return Row(
        case_id=case.case_id,
        notes=case.notes,
        double_spends=(base.truth.double_spend_serials, cand.truth.double_spend_serials),
        caught=c.double_spends_caught,
        legit_refused=(base.truth.legit_refused, cand.truth.legit_refused),
        unpaid=(b.baseline_merchants_unpaid, c.merchants_unpaid),
        exposure=(0.0, c.bank_exposure_pln),
        stock_err=(b_err, c_err),
        hidden_oversell=(b_hidden, c_hidden),
        false_safe=(0, cand.truth.probe_false_positives + cand.truth.family_false_safe),
        probes=cand.truth.probes_checked + len(c.family_checks),
        sync_bytes=(b.total_json_bytes, c.total_sync_bytes),
        roster_bytes=(base.truth.tag_list_bytes, cand.truth.bloom_packet_bytes),
    )


def summary_table(rows: list[Row]) -> str:
    n = len(rows)
    probes = sum(r.probes for r in rows)

    def tot(attr: str, i: int) -> float:
        return sum(getattr(r, attr)[i] for r in rows)

    head = (
        "| Method | n | Double spends caught / occurred | Legit sales refused | Merchants unpaid | "
        "Bank exposure (zł) | Stock abs error (units) | Hidden oversells | "
        "False 'safe' answers | Sync bytes | Roster bytes |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|"
    )
    lines = [head]
    for i, name in enumerate(("Baseline: naive offline sync", "TarczaPass")):
        total_ds = sum(r.double_spends[i] for r in rows)
        # first-arrival clearing also sees every repeated serial, so it detects all of them
        caught = total_ds if i == 0 else sum(r.caught for r in rows)
        fs = int(tot("false_safe", i))
        lines.append(
            f"| {name} | {n} | {caught}/{total_ds} | {int(tot('legit_refused', i))} | "
            f"{int(tot('unpaid', i))} | {tot('exposure', i):.0f} | {int(tot('stock_err', i))} | "
            f"{int(tot('hidden_oversell', i))} | {fs}/{probes} ({fs / probes * 100:.2f}%) | "
            f"{int(tot('sync_bytes', i))} | {int(tot('roster_bytes', i))} |"
        )
    return "\n".join(lines)


def case_table(rows: list[Row]) -> str:
    lines = [
        (
            "| Case | Notes | Unpaid B/C | Exposure C (zł) | Stock err B/C | Legit refused B/C | "
            "False safe C | Sync B/C (bytes) | Roster B/C (bytes) |"
        ),
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r.case_id} | {r.notes} | {r.unpaid[0]}/{r.unpaid[1]} | {r.exposure[1]:.0f} | "
            f"{r.stock_err[0]}/{r.stock_err[1]} | {r.legit_refused[0]}/{r.legit_refused[1]} | "
            f"{r.false_safe[1]}/{r.probes} | {r.sync_bytes[0]}/{r.sync_bytes[1]} | "
            f"{r.roster_bytes[0]}/{r.roster_bytes[1]} |"
        )
    return "\n".join(lines)


def honest_misses(rows: list[Row]) -> list[str]:
    """Cases where TarczaPass is worse than the baseline or fails outright, grouped by cause."""
    grouped: dict[str, list[str]] = {}

    def add(case_id: str, message: str) -> None:
        grouped.setdefault(message, []).append(case_id)

    for r in rows:
        if r.exposure[1] > 0:
            add(
                r.case_id,
                f"bank absorbs {r.exposure[1]:.0f} zł of double-spend losses (baseline pushes "
                "them onto merchants); per-till floor limits do not cap an attacker visiting "
                "many tills",
            )
        if r.legit_refused[1] > r.legit_refused[0]:
            add(
                r.case_id,
                f"{r.legit_refused[1] - r.legit_refused[0]} legitimate purchase(s) refused "
                "offline by the floor limit that the baseline accepts",
            )
        if r.false_safe[1] > 0:
            rate = r.false_safe[1] / r.probes * 100
            add(
                r.case_id,
                f"{r.false_safe[1]}/{r.probes} SafeRoster lookups for people NOT in the shelter "
                f"answered 'possibly safe' ({rate:.2f}%, Bloom false positives; exact list: 0)",
            )
        if r.roster_bytes[1] > r.roster_bytes[0]:
            add(
                r.case_id,
                f"fixed-size Bloom roster costs {r.roster_bytes[1]} B vs {r.roster_bytes[0]} B "
                "for an exact 8 B tag list",
            )
        if r.case_id == "last_insulin_vial":
            add(
                r.case_id,
                "both offline tills sell the last vial; PN-Counter reports stock -1 only after "
                "reconnect, it does not prevent the oversell",
            )
    return [f"{', '.join(cases)}: {message}." for message, cases in grouped.items()]


def render(cases: tuple[Case, ...] = CASES) -> tuple[str, list[str], list[Row]]:
    rows = [evaluate(case) for case in cases]
    table = summary_table(rows) + "\n\n" + case_table(rows)
    return table, honest_misses(rows), rows


def evaluate_thresholds(rows: list[Row]) -> list[tuple[str, float | None, bool]]:
    occurred = sum(r.double_spends[1] for r in rows)
    measurements = (
        sum(r.false_safe[1] - r.false_safe[0] for r in rows),
        100 * sum(r.caught for r in rows) / occurred if occurred else None,
        sum(r.unpaid[1] for r in rows),
    )
    compare = {"<=": operator.le, ">=": operator.ge}
    return [
        (f"{metric} {op} {limit}", value, value is not None and compare[op](value, limit))
        for (metric, op, limit), value in zip(THRESHOLDS, measurements, strict=True)
    ]


def main(argv: Sequence[str] = ()) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("default", "redteam"), default="default")
    args = parser.parse_args(argv)
    redteam = args.suite == "redteam"

    table, misses, rows = render(build_cases(Case) if redteam else CASES)
    print("## TarczaPass backtest (deterministic, offline)\n")
    print(table)
    print("\n### Honest misses\n")
    for miss in misses:
        print(f"- {miss}")

    if redteam:
        print("\n### Pre-registered thresholds\n")
        for criterion, value, passed in evaluate_thresholds(rows):
            measured = "not measured" if value is None else f"{value:g}"
            print(f"- {criterion}: {measured} ({'PASS' if passed else 'FAIL'})")


if __name__ == "__main__":
    main(sys.argv[1:])
