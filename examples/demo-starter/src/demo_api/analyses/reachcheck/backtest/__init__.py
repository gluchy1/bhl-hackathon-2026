"""Offline backtest for Reach-Check: who did the alert / siren never reach, and who to knock first.

Run: `uv run --locked python -m demo_api.analyses.reachcheck.backtest`

SYNTHETIC DATA. There is no public per-address "heard / not heard" dataset for Poland, so every
village is generated. The truth generator is deliberately *not* Reach-Check's model: Reach-Check
never sees siren range, SMS reach, elderly share or who is home. It only sees taps that the
generator emits with three biases that hurt it: (1) unreached residents report less (non-response
bias), (2) taps can be wrong (mis-taps) or spoofed, (3) a "heard" tap covers only one household of a
multi-household address. Common random numbers: every policy faces the same villages, the same
residents at home and the same reports.

Policies for the door-knock decision (same volunteers, same time budget, same street split):

- `walk_all` (today's practice): the sołtys knocks every door in street order, paper list.
- `online_form`: Reach-Check's prioritisation, but reports only arrive over a live network
  (a Kaua'i / BBK-Warntag style web form); during an outage most submissions are lost.
- `reachcheck`: offline-queued taps, QR relay during the outage, G-Set merge, knock `not_heard`
  and `unknown` addresses first, then re-check addresses reported `heard` if time remains.
- `oracle`: knows the truth; an upper bound only.
"""

import argparse
import random
import statistics
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace

from demo_api.analyses.reachcheck import codec
from demo_api.analyses.reachcheck.crdt import (
    Kind,
    Observation,
    ReachState,
    lww_street_tally,
)
from demo_api.analyses.tarczapass.crypto import public_key

WALK_MIN = 0.4  # walking past one house
KNOCK_MIN = 1.5  # knock, explain, tick
STREET_GAP_MIN = 1.0
START_MIN = 5.0  # volunteers start 5 min after the alert
VOLUNTEER_IDS = (251, 252)
SPAMMER_ID = 240
INF = float("inf")
POLICIES = ("walk_all", "soltys_memory", "online_form", "reachcheck", "oracle")


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    note: str
    seed: int
    streets: int = 8
    houses: int = 12
    siren_ok: bool = True
    siren_radius: float = 4.0  # in streets from the siren
    sms_reach: float = 0.8
    elderly: float = 0.25
    night: bool = False
    adoption: float = 0.15
    report_bias: float = 0.5  # P(report | unreached) / P(report | reached)
    outage: tuple[float, float] = (0.0, 0.0)  # network down window, minutes
    relay_p: float = 0.3  # P(an offline tap is QR-relayed to the sołtys) per 10 min
    mistap: float = 0.02
    spam: int = 0  # spoofed "heard" taps from a device enrolled nowhere
    multi_household: float = 0.1
    skew_max: int = 3  # device clock skew, +/- minutes
    deadline: float = 90.0
    volunteers: int = 1
    away: float = 0.15  # P(nobody answers the door)


NAMED: tuple[Case, ...] = (
    Case("typical", "8x12 village, siren + SMS, 15% of households tap", 1),
    Case("partition_30", "network down 0-30 min", 2, outage=(0, 30)),
    Case("partition_120", "network down for the whole event", 3, outage=(0, 120), relay_p=0.2),
    Case("siren_failed", "siren dead, SMS 50%: almost nobody reached", 4, siren_ok=False, sms_reach=0.5),
    Case("high_reach", "strong siren + SMS: most reached", 5, siren_radius=8, sms_reach=0.95),
    Case("adoption_1pct", "BBK-Warntag-like 1% response rate", 6, adoption=0.01),
    Case("adoption_40pct", "optimistic 40% tap rate", 7, adoption=0.4),
    Case("two_volunteers", "2 volunteers, pre-split streets", 8, volunteers=2, deadline=45),
    Case("mistap_10pct", "10% of taps are wrong", 9, mistap=0.10),
    Case("spoof_spam", "60 spoofed 'heard' taps from an unenrolled device", 10, spam=60),
    Case("multi_household", "60% of addresses hold 2 households", 11, multi_household=0.6),
    Case("clock_skew_30", "device clocks off by up to 30 min", 12, skew_max=30),
    Case("night_elderly", "night siren, 50% elderly (fewer phones)", 13, night=True, elderly=0.5),
    Case("strong_nonresponse", "unreached residents almost never tap", 14, report_bias=0.1),
    Case("tight_deadline", "wave in 30 min", 15, deadline=30),
    Case("big_village", "20x15 addresses, 1 volunteer", 16, streets=20, houses=15, deadline=120),
)  # fmt: skip


def _random_cases(n: int, start_seed: int = 100) -> tuple[Case, ...]:
    out: list[Case] = []
    for i in range(n):
        r = random.Random(start_seed + i)
        down = r.choice([0, 0, 20, 60, 120])
        out.append(
            Case(
                f"rand_{i:02d}",
                "random draw",
                start_seed + i,
                streets=r.randint(5, 14),
                houses=r.randint(8, 16),
                siren_ok=r.random() > 0.15,
                siren_radius=r.uniform(2, 8),
                sms_reach=r.uniform(0.4, 0.95),
                elderly=r.uniform(0.1, 0.5),
                night=r.random() < 0.3,
                adoption=r.choice([0.01, 0.05, 0.1, 0.2, 0.3]),
                report_bias=r.uniform(0.1, 0.9),
                outage=(0.0, float(down)),
                relay_p=r.uniform(0.0, 0.4),
                mistap=r.uniform(0.0, 0.08),
                spam=r.choice([0, 0, 20]),
                multi_household=r.uniform(0.0, 0.5),
                skew_max=r.choice([1, 5, 30]),
                deadline=r.choice([30, 45, 60, 90]),
                volunteers=r.choice([1, 1, 2]),
            )
        )
    return tuple(out)


CASES: tuple[Case, ...] = NAMED + _random_cases(24)


@dataclass(slots=True)
class Household:
    addr: int
    reached: bool
    t_reach: float
    device: int | None


@dataclass(slots=True)
class Village:
    case: Case
    street_of: dict[int, int]
    addrs_by_street: list[list[int]]
    households: list[Household]
    home: dict[int, bool]  # someone answers the door at this address
    reports: list[tuple[Observation, float]]  # (tap, true creation time)
    offsets: dict[int, int]
    enrolled: dict[int, int]
    elderly: dict[int, bool]  # the sołtys knows which addresses house elderly people


def build_village(case: Case) -> Village:
    r = random.Random(case.seed)  # truth stream: independent of the tap rate
    rr = random.Random(case.seed + 10_000)  # reporting stream
    street_of: dict[int, int] = {}
    by_street: list[list[int]] = []
    households: list[Household] = []
    home: dict[int, bool] = {}
    enrolled: dict[int, int] = {}
    offsets: dict[int, int] = {}
    reports: list[tuple[Observation, float]] = []
    seq: dict[int, int] = {}
    elderly_addr: dict[int, bool] = {}
    next_device = 1
    addr = 0
    for s in range(case.streets):
        row: list[int] = []
        for h in range(case.houses):
            street_of[addr] = s
            row.append(addr)
            home[addr] = r.random() > case.away
            n_house = 2 if r.random() < case.multi_household else 1
            for _ in range(n_house):
                d = s + h / case.houses
                p_siren = 0.0
                if case.siren_ok:
                    p_siren = min(max(1.1 - d / case.siren_radius, 0.0), 0.95)
                    p_siren *= 0.6 if case.night else 1.0
                old = r.random() < case.elderly
                elderly_addr[addr] = elderly_addr.get(addr, False) or old
                p_sms = case.sms_reach * (0.55 if old else 0.97)
                t_siren, t_sms = r.uniform(0, 3), r.uniform(1, 30)
                heard_siren = r.random() < p_siren
                got_sms = r.random() < p_sms
                times = [t for t, ok in ((t_siren, heard_siren), (t_sms, got_sms)) if ok]
                reached = bool(times)
                device = None
                if rr.random() < case.adoption and next_device < SPAMMER_ID:
                    device = next_device
                    next_device += 1
                    enrolled[device] = addr
                    offsets[device] = rr.randint(-case.skew_max, case.skew_max)
                hh = Household(addr, reached, min(times) if times else INF, device)
                households.append(hh)
                if device is None:
                    continue
                p_report = 0.8 if reached else 0.8 * case.report_bias
                if rr.random() >= p_report:
                    continue
                t_rep = hh.t_reach + rr.expovariate(1 / 5) if reached else rr.uniform(10, 60)
                says_heard = reached != (rr.random() < case.mistap)
                kind = (
                    (Kind.HEARD_SIREN if heard_siren else Kind.HEARD_SMS)
                    if says_heard
                    else Kind.NOT_HEARD
                )
                seq[device] = seq.get(device, 0) + 1
                local = round(t_rep) + offsets[device]
                reports.append((Observation(device, seq[device], addr, kind, local), t_rep))
            addr += 1
        by_street.append(row)
    for i in range(case.spam):
        target = rr.randrange(addr)
        reports.append((Observation(SPAMMER_ID, i + 1, target, Kind.HEARD_SMS, 2), 2.0))
    return Village(
        case, street_of, by_street, households, home, reports, offsets, enrolled, elderly_addr
    )


def _down(case: Case, t: float) -> bool:
    return case.outage[0] <= t < case.outage[1]


def delivery_times(v: Village, policy: str) -> list[float]:
    """When each tap reaches the volunteers' / gmina's merged state under `policy`."""
    r = random.Random(v.case.seed * 7919 + len(policy))
    out: list[float] = []
    for _, t in v.reports:
        if not _down(v.case, t):
            out.append(t)
        elif policy == "online_form":
            out.append(v.case.outage[1] + 5 if r.random() < 0.3 else INF)
        else:
            k, arrive = 1, v.case.outage[1]
            while t + 10 * k < v.case.outage[1]:
                if r.random() < v.case.relay_p:
                    arrive = t + 10 * k
                    break
                k += 1
            out.append(arrive)
    return out


@dataclass(slots=True)
class PolicyOutcome:
    unwarned: int
    false_reached: int  # unwarned households whose address was deprioritised by a "heard" tap
    list_precision: float
    list_recall: float
    knocks: int


def _state(v: Village, delivered: list[float], t: float, own: list[Observation]) -> ReachState:
    st = ReachState(enrolled=dict(v.enrolled), volunteers=frozenset(VOLUNTEER_IDS))
    for (o, _), d in zip(v.reports, delivered, strict=True):
        if d <= t:
            st.add(o)
    for o in own:
        st.add(o)
    return st


def simulate(v: Village, policy: str) -> PolicyOutcome:
    case = v.case
    uses_taps = policy in ("online_form", "reachcheck")
    delivered = delivery_times(v, policy) if uses_taps else [INF] * len(v.reports)
    warned_at: dict[int, float] = {}  # addr -> time someone was warned in person
    knocked: set[int] = set()
    skipped_heard: set[int] = set()
    own: list[Observation] = []
    unreached_addrs = {h.addr for h in v.households if not h.reached}
    n_streets = len(v.addrs_by_street)
    for vi in range(case.volunteers):
        dev = VOLUNTEER_IDS[vi]
        streets = list(range(vi, n_streets, case.volunteers))
        t, seq = START_MIN, 0
        verify_queue: list[int] = []

        def knock(addr: int, now: float, dev: int = dev) -> float:
            nonlocal seq
            now += KNOCK_MIN
            if now > case.deadline:
                return now
            seq += 1
            knocked.add(addr)
            if v.home[addr]:
                warned_at[addr] = now
                own.append(Observation(dev, seq, addr, Kind.WARNED_IN_PERSON, round(now)))
            else:
                own.append(Observation(dev, seq, addr, Kind.NOBODY_HOME, round(now)))
            return now

        while streets and t < case.deadline:
            if policy == "walk_all":
                s = streets.pop(0)
                order = v.addrs_by_street[s]
                pending = set(order)
            elif policy == "soltys_memory":
                s = max(
                    streets, key=lambda s2: (sum(v.elderly[a] for a in v.addrs_by_street[s2]), -s2)
                )
                streets.remove(s)
                order = sorted(v.addrs_by_street[s], key=lambda a: not v.elderly[a])
                pending = set(order)
            else:
                if policy == "oracle":
                    pending_all = unreached_addrs - set(warned_at)
                else:
                    status = _state(v, delivered, t, own).status()
                    pending_all = {a for s2 in streets for a in v.addrs_by_street[s2]}
                    pending_all = {a for a in pending_all if status.get(a, "unknown") != "reached"}

                def score(s2: int, pa: set[int] = pending_all) -> int:
                    return sum((1 + v.elderly[a]) * (a in pa) for a in v.addrs_by_street[s2])

                s = max(streets, key=lambda s2: (score(s2), -s2))
                if score(s) == 0:
                    break
                streets.remove(s)
                pending = {a for a in v.addrs_by_street[s] if a in pending_all}
                # same within-street courtesy as `soltys_memory`: elderly / pending doors first
                order = sorted(
                    v.addrs_by_street[s], key=lambda a: (a not in pending, not v.elderly[a])
                )
            for a in order:
                t += WALK_MIN
                if t > case.deadline:
                    break
                if a in pending:
                    t = knock(a, t)
                elif policy != "oracle":
                    verify_queue.append(a)
            t += STREET_GAP_MIN
        if policy in ("online_form", "reachcheck"):
            # remaining unvisited streets + re-check addresses reported "heard"
            rest = [a for s2 in streets for a in v.addrs_by_street[s2]]
            for a in rest + verify_queue:
                if t + WALK_MIN + KNOCK_MIN > case.deadline:
                    skipped_heard.update(x for x in rest + verify_queue if x not in knocked)
                    break
                t = knock(a, t + WALK_MIN)

    unwarned_hh = [
        h
        for h in v.households
        if not h.reached and not (h.addr in warned_at and warned_at[h.addr] <= case.deadline)
    ]
    unwarned_addrs = {h.addr for h in unwarned_hh}
    status = _state(v, delivered, case.deadline, own).status()
    if policy in ("walk_all", "soltys_memory"):
        listed = {a for a in v.street_of if a not in warned_at}
    else:
        listed = {a for a in v.street_of if status.get(a, "unknown") != "reached"}
    false_reached = sum(1 for h in unwarned_hh if status.get(h.addr) == "reached")
    tp = len(listed & unwarned_addrs)
    return PolicyOutcome(
        unwarned=len(unwarned_hh),
        false_reached=false_reached if uses_taps else 0,
        list_precision=tp / len(listed) if listed else 1.0,
        list_recall=tp / len(unwarned_addrs) if unwarned_addrs else 1.0,
        knocks=len(knocked),
    )


@dataclass(slots=True)
class CaseResult:
    case: Case
    households: int
    truly_unreached: int
    outcomes: dict[str, PolicyOutcome]
    reports: int
    form_reach_err: float  # |online-form reach estimate - truth|, percentage points
    rc_reach_err: float
    ttr_err_raw: float  # median |first reach time error| without skew correction (min)
    ttr_err_fixed: float


def _reach_estimates(v: Village) -> tuple[float, float, float, float]:
    truth = 100 * sum(h.reached for h in v.households) / len(v.households)
    online = delivery_times(v, "online_form")
    rc = delivery_times(v, "reachcheck")
    st_form = ReachState(enrolled=dict(v.enrolled))
    st_rc = ReachState(enrolled=dict(v.enrolled))
    for (o, _), d1, d2 in zip(v.reports, online, rc, strict=True):
        if d1 < INF:
            st_form.add(o)
        if d2 < INF:
            st_rc.add(o)

    def estimate(st: ReachState) -> float:
        s = st.status()
        known = [x for x in s.values() if x in ("reached", "not_heard")]
        return 100 * sum(x == "reached" for x in known) / len(known) if known else 0.0

    true_t = {}
    for h in v.households:
        if h.reached:
            true_t[h.addr] = min(h.t_reach, true_t.get(h.addr, INF))
    raw = st_rc.first_reach_min()
    fixed = st_rc.first_reach_min(v.offsets)
    errs_raw = [abs(raw[a] - true_t[a]) for a in raw if a in true_t]
    errs_fix = [abs(fixed[a] - true_t[a]) for a in fixed if a in true_t]
    return (
        abs(estimate(st_form) - truth),
        abs(estimate(st_rc) - truth),
        statistics.median(errs_raw) if errs_raw else 0.0,
        statistics.median(errs_fix) if errs_fix else 0.0,
    )


def evaluate(case: Case) -> CaseResult:
    v = build_village(case)
    form_err, rc_err, ttr_raw, ttr_fix = _reach_estimates(v)
    return CaseResult(
        case,
        len(v.households),
        sum(not h.reached for h in v.households),
        {p: simulate(v, p) for p in POLICIES},
        len(v.reports),
        form_err,
        rc_err,
        ttr_raw,
        ttr_fix,
    )


# --- merge correctness under random partitions ---------------------------------------------------


@dataclass(frozen=True, slots=True)
class MergeReport:
    trials: int
    acks: int
    lost_crdt: int
    lost_lww: int
    nonconvergent: int


def merge_trials(trials: int = 200, seed: int = 7) -> MergeReport:
    r = random.Random(seed)
    acks = lost_crdt = lost_lww = nonconv = 0
    for _ in range(trials):
        n_dev = r.randint(3, 8)
        street_of = {a: a // 10 for a in range(60)}
        replicas = [ReachState(volunteers=frozenset(range(n_dev))) for _ in range(n_dev)]
        everything: list[Observation] = []
        for d in range(n_dev):
            for s in range(r.randint(5, 25)):
                o = Observation(d, s + 1, r.randrange(60), Kind.WARNED_IN_PERSON, r.randint(0, 120))
                replicas[d].add(o)
                everything.append(o)
        for _ in range(r.randint(0, 30)):  # gossip inside random partitions
            group = r.sample(range(n_dev), r.randint(1, n_dev))
            if len(group) >= 2:
                a, b = r.sample(group, 2)
                replicas[a] = replicas[a].merge(replicas[b])
        order = list(range(n_dev))
        r.shuffle(order)
        gmina = ReachState()
        for d in order:
            gmina = gmina.merge(replicas[d])
        order2 = order[::-1]
        gmina2 = ReachState()
        for d in order2:
            gmina2 = replicas[d].merge(gmina2).merge(replicas[d])
        unique = set(everything)
        acks += len(unique)
        lost_crdt += len(unique - set(gmina.canonical()))
        nonconv += gmina.canonical() != gmina2.canonical()
        kept = lww_street_tally(everything, street_of)
        lost_lww += len({o.addr for o in unique} - kept)
    return MergeReport(trials, acks, lost_crdt, lost_lww, nonconv)


# --- report ------------------------------------------------------------------------------------


@dataclass(slots=True)
class Report:
    results: list[CaseResult]
    merge: MergeReport
    qr: dict[int, int]
    verify_ms: float
    batch_bytes: int
    misses: list[str] = field(default_factory=list)


def feasibility() -> tuple[dict[int, int], float, int]:
    secret = bytes(range(32))
    pub = public_key(secret)
    obs = [Observation(9, i + 1, i, Kind.HEARD_SMS, i % 50) for i in range(20)]
    data = codec.encode_batch(secret, 42, 9, obs)
    t0 = time.perf_counter()
    ok = codec.decode_batch(codec.from_qr_text(codec.to_qr_text(data)), pub, 42)
    ms = (time.perf_counter() - t0) * 1000
    assert ok is not None and ok[1] == obs
    return {v: codec.max_obs_per_qr(v) for v in (10, 15, 20, 25)}, ms, len(data)


def run_backtest(cases: Sequence[Case] = CASES) -> Report:
    results = [evaluate(c) for c in cases]
    qr, ms, size = feasibility()
    report = Report(results, merge_trials(), qr, ms, size)
    for res in results:
        o = res.outcomes
        if o["reachcheck"].unwarned > o["soltys_memory"].unwarned:
            report.misses.append(
                f"`{res.case.case_id}` ({res.case.note}): Reach-Check leaves "
                f"{o['reachcheck'].unwarned} households unwarned vs sołtys memory "
                f"{o['soltys_memory'].unwarned}."
            )
        if o["reachcheck"].false_reached:
            report.misses.append(
                f"`{res.case.case_id}`: {o['reachcheck'].false_reached} unwarned households sat "
                "behind a 'heard' tap at the deadline (false reached)."
            )
    return report


def _sum(rs: Sequence[CaseResult], p: str, f: Callable[[PolicyOutcome], float]) -> float:
    return sum(f(r.outcomes[p]) for r in rs)


def format_markdown(report: Report) -> str:
    rs = report.results
    n = len(rs)
    unreached = sum(r.truly_unreached for r in rs)
    hh = sum(r.households for r in rs)

    def un(p: str, sub: Sequence[CaseResult] = rs) -> str:
        tot = sum(r.truly_unreached for r in sub)
        v = _sum(sub, p, lambda x: x.unwarned)
        return f"{v:.0f}/{tot} ({100 * v / tot:.0f}%)" if tot else "0/0"

    low = [r for r in rs if r.case.adoption <= 0.05]
    high = [r for r in rs if r.case.adoption >= 0.15]
    outage = [r for r in rs if r.case.outage[1] > 0]

    def vs(p: str, sign: int) -> int:
        return sum(
            sign * (r.outcomes[p].unwarned - r.outcomes["soltys_memory"].unwarned) > 0 for r in rs
        )

    wins, losses = vs("reachcheck", -1), vs("reachcheck", 1)
    fw, fl = vs("online_form", -1), vs("online_form", 1)
    m = report.merge

    def mean(f: Callable[[CaseResult], float]) -> float:
        return statistics.fmean(f(r) for r in rs)

    lines = [
        f"Cases: {n} synthetic villages, {hh} households, {unreached} truly not reached by the alert.",
        "",
        "| Metric | n | walk-all | sołtys memory (today) | online form | **Reach-Check** | oracle |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| Households still unwarned at deadline (all) | {n} | {un('walk_all')} | {un('soltys_memory')} | {un('online_form')} | **{un('reachcheck')}** | {un('oracle')} |",
        f"| … adoption ≤ 5% | {len(low)} | {un('walk_all', low)} | {un('soltys_memory', low)} | {un('online_form', low)} | **{un('reachcheck', low)}** | {un('oracle', low)} |",
        f"| … adoption ≥ 15% | {len(high)} | {un('walk_all', high)} | {un('soltys_memory', high)} | {un('online_form', high)} | **{un('reachcheck', high)}** | {un('oracle', high)} |",
        f"| … network outage cases | {len(outage)} | {un('walk_all', outage)} | {un('soltys_memory', outage)} | {un('online_form', outage)} | **{un('reachcheck', outage)}** | {un('oracle', outage)} |",
        f"| False 'reached' (unwarned behind a heard tap) | {n} | 0 | 0 | {_sum(rs, 'online_form', lambda x: x.false_reached):.0f} | **{_sum(rs, 'reachcheck', lambda x: x.false_reached):.0f}** | 0 |",
        f"| Never-reached list precision (mean) | {n} | {mean(lambda r: r.outcomes['walk_all'].list_precision):.2f} | {mean(lambda r: r.outcomes['soltys_memory'].list_precision):.2f} | {mean(lambda r: r.outcomes['online_form'].list_precision):.2f} | **{mean(lambda r: r.outcomes['reachcheck'].list_precision):.2f}** | {mean(lambda r: r.outcomes['oracle'].list_precision):.2f} |",
        f"| Never-reached list recall (mean) | {n} | {mean(lambda r: r.outcomes['walk_all'].list_recall):.2f} | {mean(lambda r: r.outcomes['soltys_memory'].list_recall):.2f} | {mean(lambda r: r.outcomes['online_form'].list_recall):.2f} | **{mean(lambda r: r.outcomes['reachcheck'].list_recall):.2f}** | {mean(lambda r: r.outcomes['oracle'].list_recall):.2f} |",
        f"| Cases better / worse than sołtys memory | {n} | – | – | {fw} / {fl} | **{wins} / {losses}** | – |",
        f"| Gmina reach-% estimate abs error (pp, mean) | {n} | – | – | {mean(lambda r: r.form_reach_err):.1f} | **{mean(lambda r: r.rc_reach_err):.1f}** | – |",
        f"| Time-to-reach median error, raw → skew-corrected (min) | {n} | – | – | – | **{mean(lambda r: r.ttr_err_raw):.1f} → {mean(lambda r: r.ttr_err_fixed):.1f}** | – |",
        f"| Acks lost after merge, {m.trials} random partitions | {m.acks} | {m.lost_lww} (per-street LWW sheet) | – | – | **{m.lost_crdt}** (non-convergent: {m.nonconvergent}) | – |",
        "",
        "#### Feasibility",
        "",
        f"- Signed 20-tap batch: {report.batch_bytes} B; taps per QR at ECC M: "
        + ", ".join(f"v{k}: {v}" for k, v in report.qr.items())
        + ".",
        (
            f"- Pure-Python Ed25519 verify + Base45 decode of one batch: "
            f"{report.verify_ms:.0f} ms (the PWA would use Web Crypto)."
        ),
        "",
        "#### Per case (unwarned households)",
        "",
        "| case | hh | unreached | taps | walk-all | sołtys | form | Reach-Check | oracle |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rs:
        o = r.outcomes
        lines.append(
            f"| {r.case.case_id} | {r.households} | {r.truly_unreached} | {r.reports} | "
            f"{o['walk_all'].unwarned} | {o['soltys_memory'].unwarned} | {o['online_form'].unwarned} | "
            f"**{o['reachcheck'].unwarned}** | {o['oracle'].unwarned} |"
        )
    lines += ["", "#### Honest misses", ""]
    lines += [f"- {x}" for x in report.misses] or ["- none"]
    lines += [
        "",
        f"SYNTHETIC deterministic villages (n={n}); not field data, not an approved claim.",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, printer: Callable[[str], object] = print) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--adoption", type=float, help="override every case's tap rate")
    args = parser.parse_args(argv)
    cases = CASES
    if args.adoption is not None:
        cases = tuple(replace(c, adoption=args.adoption) for c in CASES)
    printer(format_markdown(run_backtest(cases)))
    return 0
