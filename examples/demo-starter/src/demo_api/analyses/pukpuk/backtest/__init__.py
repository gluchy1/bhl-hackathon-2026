"""Offline backtest for Puk-Puk: which doors should a block volunteer knock first?

Run: `uv run --locked python -m demo_api.analyses.pukpuk.backtest`

SYNTHETIC — there is no public dataset of who-saw-whom in a blacked-out block. The truth model is a
generic one that does not know about our ranking:

- Each flat's occupant meets neighbours as a daytime (07-22 h) Poisson process with a heterogeneous
  rate (log-normal across flats, so some people are almost never seen even when fine).
- An "incident" (fall, hypothermia, medical) happens at a uniform random minute with probability
  `incident_p`; afterwards the occupant is never met again. Some cases correlate risk with isolation
  (Klinenberg 1995: living alone and rarely seen is itself the risk factor), which hurts us.
- A meeting becomes a scan only with probability `adoption`, on a random neighbour phone with its own
  clock skew; phones reach the volunteer only when `sync_p` lets them. `lazy_per_day` adds scans of the
  door sticker without seeing anyone (the QR cannot tell), which can mask an incident.
- A knock on a fine occupant gets an answer with `answer_p`, else NO_ANSWER; two NO_ANSWERs in a row on
  a fine occupant is a false escalation. Any knock after an incident detects it.

Every method gets the same knock budget (`budget` x flats per round, rounds at 09, 14, 19 h):

- `round`  today's workaround: a knock round in fixed door order that continues where it stopped.
- `local`  Puk-Puk ranking on the volunteer's own phone only (no merge).
- `naive`  ranking on a merge that trusts each phone's clock (last-writer-wins on device time).
- `pukpuk` ranking on the offset-corrected, clamped max-merge (`core.Ledger`).

A daily full knock round (every door at 09 h, 1x budget of N per day) is reported as a reference.
"""

import argparse
import math
import random
import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from demo_api.analyses.pukpuk.core import Ledger, Status

HORIZON_MIN = 72 * 60
ROUND_HOURS = (9, 14, 19)
DETECT_WINDOW_MIN = 12 * 60
OVERSTATE_TOL_MIN = 5
SEEDS = 30
METHODS = ("full", "round", "local", "naive", "pukpuk")


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    note: str
    flats: int = 48
    adoption: float = 0.5
    budget: float = 0.2
    median_per_h: float = 0.15
    sigma: float = 1.0
    incident_p: float = 0.1
    risk_isolation: bool = False
    devices: int = 6
    sync_p: float = 0.7
    skew_min: int = 30
    big_skew: int = 0  # minutes added to the clocks of two phones
    lazy_per_day: float = 0.0
    answer_p: float = 0.85
    night_only: bool = False


def _grid() -> list[Case]:
    cases = []
    for flats in (24, 48, 80):
        for adoption in (0.15, 0.5, 0.85):
            for budget in (0.1, 0.2):
                cases.append(
                    Case(
                        f"g{flats}-a{int(adoption * 100)}-b{int(budget * 100)}",
                        "grid",
                        flats=flats,
                        adoption=adoption,
                        budget=budget,
                    )
                )
    return cases


CASES: tuple[Case, ...] = (
    *_grid(),
    Case("lazy-low", "1 door-only scan per flat per 2 days", lazy_per_day=0.5),
    Case(
        "lazy-high", "2 door-only scans per flat per day (QR scanned, nobody seen)", lazy_per_day=2
    ),
    Case("skew-3h", "two phones' clocks 3 h fast", big_skew=180),
    Case("partition", "phones reach the volunteer in 10% of rounds", sync_p=0.1),
    Case("isolated", "everyone rarely seen (median 1 meeting / 30 h)", median_per_h=0.033),
    Case("sociable", "median 1 meeting / h", median_per_h=1.0),
    Case(
        "risk-isolation", "incident risk concentrated on the least-seen flats", risk_isolation=True
    ),
    Case("cold-snap", "40% of flats have an incident", incident_p=0.4),
    Case("no-incidents", "nobody is in trouble: only false-alarm cost", incident_p=0.0),
    Case("night", "incidents only between 22 and 07 h", night_only=True),
    Case("tiny", "8 opted-in flats, 1 knock per round", flats=8, budget=0.125),
    Case("hard-of-hearing", "fine occupants answer only half the knocks", answer_p=0.5),
    Case("full-coverage", "budget covers every door each day", budget=0.34),
    Case("one-phone", "only the volunteer scans", devices=1, adoption=0.3),
)


@dataclass(slots=True)
class Tally:
    incidents: int = 0
    detected_12h: int = 0
    missed: int = 0
    delays_h: list[float] = field(default_factory=list)
    false_escalations: int = 0
    knocks: int = 0
    overstated: int = 0
    flat_days: float = 0.0


@dataclass(frozen=True, slots=True)
class CaseOutcome:
    case: Case
    tallies: dict[str, Tally]


@dataclass(frozen=True, slots=True)
class Report:
    outcomes: list[CaseOutcome]
    misses: list[str]


def _daytime(minute: int) -> bool:
    return 7 * 60 <= minute % 1440 < 22 * 60


def _poisson_times(rng: random.Random, per_h: float, until: int, daytime: bool) -> list[int]:
    out, t = [], 0.0
    if per_h <= 0:
        return out
    while True:
        t += rng.expovariate(per_h / 60)
        if t >= until:
            return out
        if not daytime or _daytime(int(t)):
            out.append(int(t))


@dataclass(frozen=True, slots=True)
class World:
    incident: list[float]  # minute or inf
    contacts: list[list[int]]  # true meetings (minute) per flat
    scans: list[tuple[int, int, int]]  # (true minute, flat, device) incl. lazy scans
    skews: list[int]
    knock_rng_seed: int


def make_world(case: Case, seed: int) -> World:
    rng = random.Random(f"{case.case_id}:{seed}")
    n = case.flats
    rates = [case.median_per_h * math.exp(rng.gauss(0, case.sigma)) for _ in range(n)]
    incident: list[float] = []
    order = sorted(range(n), key=lambda i: rates[i])
    rank = {flat: r for r, flat in enumerate(order)}
    for i in range(n):
        p = case.incident_p
        if case.risk_isolation:  # least-seen quartile carries ~3x the risk
            p = min(1.0, case.incident_p * (2.5 if rank[i] < n / 4 else 0.5))
        if rng.random() < p:
            while True:
                t = rng.uniform(0, HORIZON_MIN - 12 * 60)
                if not case.night_only or not _daytime(int(t)):
                    break
            incident.append(t)
        else:
            incident.append(math.inf)
    contacts, scans = [], []
    for i in range(n):
        meet = [m for m in _poisson_times(rng, rates[i], HORIZON_MIN, True) if m < incident[i]]
        contacts.append(meet)
        for m in meet:
            if case.devices > 1 and rng.random() < case.adoption:
                scans.append((m, i, rng.randrange(1, case.devices)))
        for m in _poisson_times(rng, case.lazy_per_day / 24, HORIZON_MIN, True):
            scans.append((m, i, rng.randrange(1, max(2, case.devices))))
    skews = [0] + [rng.randint(-case.skew_min, case.skew_min) for _ in range(case.devices - 1)]
    for d in (1, 2):
        if d < len(skews):
            skews[d] += case.big_skew
    scans.sort()
    return World(incident, contacts, scans, skews, rng.randrange(2**31))


def simulate(case: Case, world: World, method: str) -> Tally:
    n = case.flats
    tally = Tally(flat_days=n * HORIZON_MIN / 1440)
    tally.incidents = sum(t < math.inf for t in world.incident)
    knock_rng = random.Random(world.knock_rng_seed)
    coord = Ledger()  # volunteer's own knocks (device 0, true clock)
    phones = [Ledger() for _ in world.skews]
    scan_i = 0
    true_last_ok = [-1] * n  # truth: last real meeting or answered knock
    detected: dict[int, int] = {}
    misses_in_row = [0] * n
    pointer = 0
    k = max(1, round(case.budget * n)) if method != "full" else n
    rounds = [
        d * 1440 + h * 60
        for d in range(3)
        for h in ((9,) if method == "full" else ROUND_HOURS)
        if d * 1440 + h * 60 < HORIZON_MIN
    ]
    contact_i = [0] * n
    for now in rounds:
        for i in range(n):  # advance truth
            c = world.contacts[i]
            while contact_i[i] < len(c) and c[contact_i[i]] <= now:
                true_last_ok[i] = max(true_last_ok[i], c[contact_i[i]])
                contact_i[i] += 1
        while scan_i < len(world.scans) and world.scans[scan_i][0] <= now:
            t, flat, dev = world.scans[scan_i]
            phones[dev].record(flat, Status.OK, t + world.skews[dev])
            scan_i += 1
        view = Ledger(dict(coord.entries))
        if method in ("naive", "pukpuk"):
            for dev in range(1, len(phones)):
                if knock_rng.random() < case.sync_p:
                    if method == "pukpuk":
                        phone_now = now + world.skews[dev]
                        view.merge(phones[dev], offset=now - phone_now, now=now)
                    else:
                        view.merge(phones[dev])
            for flat, e in view.entries.items():  # safety gate: never claim a later sighting
                lazy_free = case.lazy_per_day == 0
                if lazy_free and e.last_ok > true_last_ok[flat] + OVERSTATE_TOL_MIN:
                    tally.overstated += 1
        open_flats = [i for i in range(n) if i not in detected]
        if method in ("round", "full"):
            order = [(pointer + j) % n for j in range(n)]
            order = [i for i in order if i not in detected]
            pointer = (pointer + k) % n
        else:
            order = view.ranking(open_flats, now)
        for flat in order[:k]:
            tally.knocks += 1
            if now >= world.incident[flat]:
                detected[flat] = now
                coord.record(flat, Status.NEED, now)
                continue
            if knock_rng.random() < case.answer_p:
                misses_in_row[flat] = 0
                true_last_ok[flat] = now
                coord.record(flat, Status.OK, now)
            else:
                misses_in_row[flat] += 1
                coord.record(flat, Status.NO_ANSWER, now)
                if misses_in_row[flat] >= 2:
                    tally.false_escalations += 1
                    misses_in_row[flat] = 0
                    true_last_ok[flat] = now  # services checked: fine
                    coord.record(flat, Status.OK, now)
    for flat, t in enumerate(world.incident):
        if t == math.inf:
            continue
        if flat in detected:
            delay = detected[flat] - t
            tally.delays_h.append(delay / 60)
            tally.detected_12h += delay <= DETECT_WINDOW_MIN
        else:
            tally.missed += 1
    return tally


def _add(a: Tally, b: Tally) -> None:
    a.incidents += b.incidents
    a.detected_12h += b.detected_12h
    a.missed += b.missed
    a.delays_h += b.delays_h
    a.false_escalations += b.false_escalations
    a.knocks += b.knocks
    a.overstated += b.overstated
    a.flat_days += b.flat_days


def evaluate(case: Case, seeds: int = SEEDS) -> CaseOutcome:
    tallies = {m: Tally() for m in METHODS}
    for seed in range(seeds):
        world = make_world(case, seed)
        for m in METHODS:
            _add(tallies[m], simulate(case, world, m))
    return CaseOutcome(case, tallies)


def recall(t: Tally) -> float:
    return t.detected_12h / t.incidents if t.incidents else math.nan


def run_backtest(cases: Sequence[Case] = CASES, seeds: int = SEEDS) -> Report:
    outcomes = [evaluate(c, seeds) for c in cases]
    misses = []
    for o in outcomes:
        p, r = o.tallies["pukpuk"], o.tallies["round"]
        if p.incidents and recall(p) + 0.02 < recall(r):
            misses.append(
                f"{o.case.case_id}: Puk-Puk detects fewer incidents within 12 h than the plain "
                f"knock round ({recall(p):.0%} vs {recall(r):.0%}) - {o.case.note}"
            )
        if p.false_escalations > 1.2 * r.false_escalations + 2:
            misses.append(
                f"{o.case.case_id}: more false escalations than the knock round "
                f"({p.false_escalations} vs {r.false_escalations}) - {o.case.note}"
            )
        if o.tallies["naive"].overstated and o.case.big_skew:
            misses.append(
                f"{o.case.case_id}: trusting phone clocks overstates last-seen "
                f"{o.tallies['naive'].overstated}x (offset-corrected merge: {p.overstated})"
            )
    return Report(outcomes, misses)


def _pct(x: float) -> str:
    return "n/a" if math.isnan(x) else f"{x:.0%}"


def _median(xs: list[float]) -> str:
    return f"{statistics.median(xs):.1f}" if xs else "n/a"


def format_markdown(report: Report, per_case: bool = False) -> str:
    total = {m: Tally() for m in METHODS}
    for o in report.outcomes:
        for m in METHODS:
            _add(total[m], o.tallies[m])
    n = len(report.outcomes)
    head = "| Metric (pooled, n={} cases x {} seeds) | Full daily round | Knock round | Local rank "
    head += "| Naive merge | **Puk-Puk** |"
    lines = [head.format(n, SEEDS), "|---|---:|---:|---:|---:|---:|"]

    def row(label: str, fn: Callable[[Tally], str]) -> None:
        lines.append(f"| {label} | " + " | ".join(fn(total[m]) for m in METHODS) + " |")

    row("Knocks used", lambda t: str(t.knocks))
    row(
        "Incidents found within 12 h",
        lambda t: f"{t.detected_12h}/{t.incidents} ({_pct(recall(t))})",
    )
    row("Incidents never found in 72 h", lambda t: str(t.missed))
    row("Median hours incident -> knock", lambda t: _median(t.delays_h))
    row(
        "False escalations / 100 flat-days",
        lambda t: f"{100 * t.false_escalations / t.flat_days:.1f}",
    )
    row("Rounds where a flat looked seen later than truth", lambda t: str(t.overstated))
    if per_case:
        lines += [
            "",
            "| Case | Round 12 h | Local | Naive | Puk-Puk | Note |",
            "|---|---:|---:|---:|---:|---|",
        ]
        for o in report.outcomes:
            t = o.tallies
            lines.append(
                f"| {o.case.case_id} | {_pct(recall(t['round']))} | {_pct(recall(t['local']))} | "
                f"{_pct(recall(t['naive']))} | **{_pct(recall(t['pukpuk']))}** | {o.case.note} |"
            )
    lines += ["", "#### Honest misses", ""]
    lines += [f"- {m}" for m in report.misses] or ["- none"]
    lines += [
        "",
        (
            "SYNTHETIC deterministic cases (generic Poisson meeting model, not field data, not an "
            "approved claim). Same knock budget for Knock round / Local / Naive / Puk-Puk; the full "
            "daily round uses its own (larger) budget."
        ),
    ]
    return "\n".join(lines)


def go_no_go(report: Report) -> tuple[bool, str]:
    """Pre-registered gate: pooled 12 h recall >= knock round + 10 pp at equal budget, zero
    overstated sightings (lazy-free cases), false escalations no worse than knock round + 20%."""
    p, r = Tally(), Tally()
    for o in report.outcomes:
        _add(p, o.tallies["pukpuk"])
        _add(r, o.tallies["round"])
    lift = recall(p) - recall(r)
    fe_ok = p.false_escalations <= 1.2 * r.false_escalations
    ok = lift >= 0.10 and p.overstated == 0 and fe_ok
    msg = (
        f"recall lift {lift * 100:+.1f} pp (need >= +10), overstated {p.overstated} (need 0), "
        f"false escalations {p.false_escalations} vs {r.false_escalations} (need <= +20%)"
    )
    return ok, msg


def main(argv: Sequence[str] | None = None, printer: Callable[[str], object] = print) -> int:
    parser = argparse.ArgumentParser(description="Puk-Puk offline backtest (synthetic)")
    parser.add_argument("--per-case", action="store_true", help="also print per-case recall")
    args = parser.parse_args(argv)
    report = run_backtest()
    ok, msg = go_no_go(report)
    printer(
        f"{format_markdown(report, args.per_case)}\n\nGo/No-Go: {'PASS' if ok else 'FAIL'} - {msg}"
    )
    return 0
