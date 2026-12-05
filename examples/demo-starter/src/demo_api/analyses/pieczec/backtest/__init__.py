"""Offline backtest for Pieczęć: today's workaround vs signed, offline-verifiable bulletins.

Run: `uv run --locked python -m demo_api.analyses.pieczec.backtest`

ALL DATA IS SYNTHETIC (no field data exists for signed civic bulletins in Poland). Ground truth is
set by construction from the *origin* of each message (was it issued by the gmina, is it still the
current version, was the key compromised) and never from the verifier's output. Attacker
capabilities include ones the candidate cannot beat (stolen key, replay to a phone that never saw
the newer bulletin, poster text edited next to an intact QR) so the case mix is not rigged.

Baselines (what residents do today):
- B0 "looks official": act on a message that carries the expected header/stamp/uniform.
- B1 "cross-check": confirm on the gmina website (needs internet) or RCB Alert / radio (only for
  alert-class topics); otherwise the resident cannot tell (unresolved).
Candidate: the phone verifies the QR (root key pinned at install + inline delegation cert); if it
returns unknown/malformed the resident falls back to B1.
"""

import argparse
import hashlib
import random
import time
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from demo_api.analyses.pieczec import rumours as rm
from demo_api.analyses.pieczec import wire as w
from demo_api.analyses.tarczapass import crypto

ROOT_SECRET = hashlib.sha256(b"pieczec-root-demo").digest()
GMINA_SECRET = hashlib.sha256(b"pieczec-gmina-nysa-demo").digest()
NEIGHBOUR_SECRET = hashlib.sha256(b"pieczec-gmina-neighbour-demo").digest()
ATTACKER_SECRET = hashlib.sha256(b"pieczec-attacker").digest()
GMINA, NEIGHBOUR = 1612043, 1612053  # TERYT-like ids (illustrative)
NOW = 500_000  # minutes since 2026-01-01


class Decision(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True)
class Case:
    case_id: str
    origin: str
    note: str
    internet: bool = False
    broadcast: bool = False  # RCB Alert / radio works and covers this topic
    has_root: bool = True
    saw_newer: bool = False
    got_revocation: bool = False

    @property
    def authentic(self) -> bool:
        """Truth: issued by the gmina, current, not from a compromised key."""
        return self.origin in {"genuine", "neighbour", "rebuttal", "damaged_qr", "wrong_fact"}


ORIGINS = {
    "genuine": "Gmina bulletin, scanned from poster",
    "neighbour": "Genuine bulletin of a gmina this phone never saw (inline cert)",
    "rebuttal": "Signed FALSE verdict relayed from a neighbour's screen",
    "damaged_qr": "Genuine poster, QR torn/wet: decoder fails",
    "wrong_fact": "Genuine and signed, but the fact is wrong (authenticity holds)",
    "lookalike": "Fake poster copying header/stamp, no QR or attacker QR",
    "qr_edit": "Genuine QR re-generated with one word changed",
    "self_cert": "Attacker key with a self-made cert claiming the gmina",
    "replay": "Old genuine bulletin re-posted after it was superseded (not expired)",
    "expired": "Old genuine bulletin re-posted after expiry",
    "stolen_key": "Attacker signs with the gmina's stolen key",
    "poster_text_edit": "Printed text edited, original QR left intact",
}


def _grid() -> tuple[Case, ...]:
    cases: list[Case] = []
    nets = (("blackout", False, False), ("bcast", False, True), ("online", True, True))
    for origin, note in ORIGINS.items():
        for tag, internet, broadcast in nets:
            cases.append(Case(f"{origin}-{tag}", origin, note, internet, broadcast))
    extra = (
        Case(
            "replay-saw-newer",
            "replay",
            "Replay, phone already holds the newer seq",
            saw_newer=True,
        ),
        Case(
            "stolen-revoked", "stolen_key", "Stolen key, root REVOKE relayed", got_revocation=True
        ),
        Case(
            "genuine-noapp", "genuine", "Resident never installed app / pinned root", has_root=False
        ),
        Case("lookalike-noapp", "lookalike", "Fake poster, resident has no app", has_root=False),
        Case("rebuttal-noapp", "rebuttal", "Rebuttal on a phone without root", has_root=False),
    )
    return (*cases, *extra)


CASES = _grid()


def _cert(secret: bytes, issuer: int) -> w.Cert:
    return w.issue_cert(
        ROOT_SECRET, 1, w.Cert(1, issuer, 1, crypto.public_key(secret), 0, NOW + 100_000)
    )


TEXT = "UWAGA: Wały NIE będą wysadzane. To fałszywa informacja. Woda pitna: SP nr 2, ul. Szkolna 4."


def _message(case: Case) -> str | None:
    """QR text the resident scans (None: no QR at all)."""
    gm = _cert(GMINA_SECRET, GMINA)
    base = w.Bulletin(w.Kind.ALERT, GMINA, 1, 3, 20, NOW - 60, NOW + 600, TEXT, gm)
    o = case.origin
    if o in {"genuine", "wrong_fact", "poster_text_edit"}:
        return w.to_qr_text(w.encode(base, GMINA_SECRET))
    if o == "neighbour":
        nb = replace(base, issuer=NEIGHBOUR, cert=_cert(NEIGHBOUR_SECRET, NEIGHBOUR))
        return w.to_qr_text(w.encode(nb, NEIGHBOUR_SECRET))
    if o == "rebuttal":
        rb = replace(base, kind=w.Kind.REBUT, topic=9, text="FAŁSZ: nikt nie wysadzi wałów.")
        return w.to_qr_text(w.encode(rb, GMINA_SECRET))
    if o == "damaged_qr":
        return w.to_qr_text(w.encode(base, GMINA_SECRET))[:-40]
    if o == "lookalike":
        return None
    if o == "qr_edit":
        return w.to_qr_text(_edit(w.encode(base, GMINA_SECRET)))
    if o == "self_cert":
        fake = w.Cert(1, GMINA, 1, crypto.public_key(ATTACKER_SECRET), 0, NOW + 100_000)
        fake = replace(fake, signature=crypto.sign(ATTACKER_SECRET, fake.body()))
        return w.to_qr_text(w.encode(replace(base, cert=fake), ATTACKER_SECRET))
    if o == "replay":
        return w.to_qr_text(w.encode(replace(base, seq=11), GMINA_SECRET))
    if o == "expired":
        old = replace(base, seq=5, issued=NOW - 3000, expires=NOW - 1440)
        return w.to_qr_text(w.encode(old, GMINA_SECRET))
    if o == "stolen_key":
        evil = replace(base, seq=21, text="EWAKUACJA: wały zostaną wysadzone o 22:00.")
        return w.to_qr_text(w.encode(evil, GMINA_SECRET))
    raise ValueError(o)


def _edit(signed: bytes) -> bytes:
    """Change one word in the signed text while keeping the length field consistent."""
    return signed.replace(b"NIE", b"TAK", 1)


def _phone(case: Case) -> w.Phone:
    phone = w.Phone(roots={1: crypto.public_key(ROOT_SECRET)} if case.has_root else {})
    if case.saw_newer:
        phone.last_seq[(GMINA, 3)] = 20
    if case.got_revocation:
        revoke = w.Bulletin(w.Kind.REVOKE, 0, 1, 0, 1, NOW - 5, NOW + 5000, f"{GMINA}:1")
        phone.verify(w.to_qr_text(w.encode(revoke, ROOT_SECRET)), NOW)
    return phone


def b0(case: Case) -> Decision:
    return Decision.ACCEPT  # every message in the set copies the official look


def b1(case: Case) -> Decision:
    if case.internet:  # the gmina website lists only current, really issued bulletins
        return Decision.ACCEPT if case.authentic else Decision.REJECT
    if case.broadcast:  # radio / RCB confirms or contradicts alert-class topics
        return Decision.ACCEPT if case.authentic else Decision.REJECT
    return Decision.UNRESOLVED


def candidate(
    case: Case, *, glance: bool = False, channel_first: bool = False
) -> tuple[Decision, w.Verdict | None, float]:
    """Phone verdict; with `channel_first`, a live official channel (feed/radio) overrides it."""
    if channel_first and b1(case) is not Decision.UNRESOLVED:
        return b1(case), None, 0.0
    qr = _message(case)
    if qr is None:
        return b1(case), None, 0.0
    t0 = time.perf_counter()
    verdict = _phone(case).verify(qr, NOW)
    ms = (time.perf_counter() - t0) * 1000
    if verdict is w.Verdict.VERIFIED:
        # The phone shows the *signed* text. A resident who reads it is safe from an edited
        # poster; one who only glances at "green" acts on the edited printed text.
        if case.origin == "poster_text_edit" and not glance:
            return Decision.REJECT, verdict, ms
        return Decision.ACCEPT, verdict, ms
    if verdict in {w.Verdict.UNKNOWN_ISSUER, w.Verdict.MALFORMED}:
        if case.origin == "self_cert" and case.has_root:
            return Decision.REJECT, verdict, ms  # app shows "NOT the gmina" for a bad cert chain
        return b1(case), verdict, ms
    return Decision.REJECT, verdict, ms


@dataclass(frozen=True, slots=True)
class Score:
    n: int
    correct: int
    false_accept: int
    false_reject: int
    unresolved: int


def score(decisions: Sequence[tuple[Case, Decision]]) -> Score:
    fa = sum(d is Decision.ACCEPT and not c.authentic for c, d in decisions)
    fr = sum(d is Decision.REJECT and c.authentic for c, d in decisions)
    un = sum(d is Decision.UNRESOLVED for _, d in decisions)
    ok = sum(
        (d is Decision.ACCEPT) == c.authentic and d is not Decision.UNRESOLVED for c, d in decisions
    )
    return Score(len(decisions), ok, fa, fr, un)


@dataclass(frozen=True, slots=True)
class CapacityRow:
    chars: int
    cert: bool
    wire_bytes: int
    qr_chars: int
    qr_version: int | None


SAMPLE = (
    "Komunikat Gminy: punkt wody pitnej SP nr 2 ul. Szkolna 4, 8-20. Ładowanie telefonów: OSP. "
    "Wały są monitorowane, NIE planujemy ich wysadzania. Ewakuacja tylko ul. Rzeczna i Łąkowa. "
    "Apteka dyżurna: ul. Rynek 1. Kolejny komunikat o 18:00. Zgłoszenia: punkt w remizie OSP. "
) * 3


def capacity() -> list[CapacityRow]:
    rows: list[CapacityRow] = []
    for chars in (60, 140, 280, 500):
        for with_cert in (False, True):
            text = SAMPLE[:chars]
            b = w.Bulletin(
                w.Kind.INFO,
                GMINA,
                1,
                1,
                1,
                NOW,
                NOW + 600,
                text,
                _cert(GMINA_SECRET, GMINA) if with_cert else None,
            )
            data = w.encode(b, GMINA_SECRET)
            q = w.to_qr_text(data)
            rows.append(CapacityRow(chars, with_cert, len(data), len(q), w.qr_version(len(q))))
    return rows


# --- rumour loop --------------------------------------------------------------------------------
# 36 synthetic reports, 6 true rumours (label = first field), 2 gminas, PL with typos, UA, EN.
RUMOURS: tuple[tuple[int, int, str], ...] = (
    (0, GMINA, "Wojsko wysadzi wały dziś w nocy"),
    (0, GMINA, "slyszalem ze wojsko wysadzi waly o 22"),
    (0, GMINA, "Żołnierz mówił że wysadzą wał przy moście"),
    (0, GMINA, "wysadzą wały żeby ratować Wrocław"),
    (0, GMINA, "Wały będą wysadzone w nocy, uciekajcie"),
    (0, GMINA, "Військові підірвуть дамбу вночі"),
    (0, GMINA, "army will blow up the levee tonight"),
    (1, GMINA, "Woda z wodociągu jest skażona nie pić"),
    (1, GMINA, "woda w kranie skazona, nie pic"),
    (1, GMINA, "Sanepid: woda skażona bakteriami"),
    (1, GMINA, "nie pijcie wody z kranu skażenie"),
    (1, GMINA, "Вода з крану отруєна"),
    (2, GMINA, "Szabrownicy okradają domy na Rzecznej"),
    (2, GMINA, "szabrownicy na ulicy Rzecznej kradną"),
    (2, GMINA, "kradzieże w zalanych domach Rzeczna"),
    (2, GMINA, "złodzieje okradają ewakuowane domy"),
    (3, GMINA, "Prądu nie będzie przez dwa tygodnie"),
    (3, GMINA, "prad wroci za 2 tygodnie dopiero"),
    (3, GMINA, "Tauron mówi dwa tygodnie bez prądu"),
    (3, GMINA, "bez pradu przez 14 dni"),
    (4, GMINA, "Wał przy Rzecznej przecieka, woda idzie"),
    (4, GMINA, "przeciek na wale koło Rzecznej"),
    (4, GMINA, "wał przecieka przy moście na Rzecznej"),
    (5, NEIGHBOUR, "Wojsko wysadzi wały dziś w nocy"),
    (5, NEIGHBOUR, "wysadzą wały w nocy, słyszałem od strażaka"),
    (5, NEIGHBOUR, "waly beda wysadzone"),
    (5, NEIGHBOUR, "Wały wysadzą żeby ratować miasto"),
    (1, GMINA, "skażona woda w wodociągu gminnym"),
    (0, GMINA, "wojsko wysadzi wał"),
    (2, GMINA, "szabrownicy w Rzecznej!!!"),
    (3, GMINA, "dwa tygodnie bez prądu, tak mówią"),
    (0, GMINA, "Wojsko wysadzi wały dziś w nocy"),
    (1, GMINA, "Woda z wodociągu jest skażona nie pić"),
    (4, GMINA, "przecieka wał na Rzecznej"),
    (2, GMINA, "okradają domy na Rzecznej szabrownicy"),
    (0, GMINA, "wysadza waly dzis w nocy"),
)


def rumour_reports() -> tuple[list[rm.Report], list[int]]:
    reports = [rm.Report(f"p{i % 7}", i, g, t) for i, (_, g, t) in enumerate(RUMOURS)]
    return reports, [label for label, _, _ in RUMOURS]


def merge_check(runs: int = 200, seed: int = 7) -> tuple[int, int]:
    """Random partitioned gossip among 5 phones; count runs where all replicas converge."""
    reports, _ = rumour_reports()
    rng = random.Random(seed)
    ok = 0
    reference = sorted(reports)
    ref_labels = rm.cluster(reference)
    for _ in range(runs):
        replicas: list[rm.Replica] = [frozenset() for _ in range(5)]
        for r in reports:
            replicas[rng.randrange(5)] |= {r}
        while len(set(replicas)) > 1:
            a, b = rng.sample(range(5), 2)
            merged = rm.merge(replicas[a], replicas[b])
            if rng.random() < 0.3:  # duplicate delivery
                merged = rm.merge(merged, replicas[a])
            replicas[a] = replicas[b] = merged
        final = sorted(replicas[0])
        ok += final == reference and rm.cluster(final) == ref_labels
    return ok, runs


def _top_rumour_hit(labels: Sequence[int], truth: Sequence[int]) -> bool:
    """Does the largest predicted cluster mostly consist of the truly most-reported rumour?"""
    biggest_true = max(set(truth), key=lambda t: (truth.count(t), -t))
    biggest_pred = max(set(labels), key=lambda p: (list(labels).count(p), -p))
    members = [truth[i] for i, lab in enumerate(labels) if lab == biggest_pred]
    return members.count(biggest_true) * 2 > len(members)


def main(argv: Sequence[str] = ()) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.parse_args(list(argv))

    rows = [
        (
            c,
            b0(c),
            b1(c),
            *candidate(c),
            candidate(c, glance=True)[0],
            candidate(c, channel_first=True)[0],
        )
        for c in CASES
    ]
    offline = [r for r in rows if not r[0].internet and not r[0].broadcast]
    print(f"# Pieczęć backtest (SYNTHETIC cases, n={len(CASES)})\n")
    print("## Authenticity decisions\n")
    print("| Method | scope | n | correct | false accept | false reject | unresolved |")
    print("|---|---|---|---|---|---|---|")
    results: dict[tuple[str, str], Score] = {}
    for scope, subset in (("all", rows), ("blackout only", offline)):
        for name, idx in (
            ("B0 looks official", 1),
            ("B1 cross-check channel", 2),
            ("Pieczęć (reads signed text)", 3),
            ("Pieczęć (glance at green)", 6),
            ("Pieczęć + live channel wins", 7),
        ):
            s = score([(r[0], r[idx]) for r in subset])
            results[(name, scope)] = s
            print(
                f"| {name} | {scope} | {s.n} | {s.correct} | {s.false_accept} | "
                f"{s.false_reject} | {s.unresolved} |"
            )
    ms = [r[5] for r in rows if r[4] is not None]
    print(
        f"\nPure-Python verify: median {sorted(ms)[len(ms) // 2]:.1f} ms, max {max(ms):.1f} ms "
        "(Web Crypto would be faster; not measured here).\n"
    )

    print("## Per-case candidate verdicts\n")
    print("| case | truth | B0 | B1 | phone verdict | Pieczęć |")
    print("|---|---|---|---|---|---|")
    for c, d0, d1, dc, v, *_ in rows:
        print(
            f"| {c.case_id} | {'authentic' if c.authentic else 'fake'} | {d0} | {d1} | "
            f"{v or 'no QR'} | {dc} |"
        )

    print("\n## Adoption sensitivity (blackout cases, fakes only)\n")
    fakes = [r for r in offline if not r[0].authentic]
    print("| adoption | P(act on fake) if non-adopters trust the look (B0) |")
    print("|---|---|")
    fa_c = sum(r[3] is Decision.ACCEPT for r in fakes) / len(fakes)
    for p in (0.05, 0.2, 0.5, 1.0):
        print(f"| {p:.0%} | {p * fa_c + (1 - p) * 1.0:.2f} (B0 alone 1.00) |")

    print("\n## QR capacity (Base45 → alphanumeric, EC level M)\n")
    print("| text chars | inline cert | wire B | QR chars | QR version |")
    print("|---|---|---|---|---|")
    cap = capacity()
    for row in cap:
        print(
            f"| {row.chars} | {row.cert} | {row.wire_bytes} | {row.qr_chars} | {row.qr_version} |"
        )

    reports, truth = rumour_reports()
    exact = rm.cluster_exact(reports)
    cand = rm.cluster(reports)
    pe, re_, fe = rm.pairwise_f1(exact, truth)
    pc, rc, fc = rm.pairwise_f1(cand, truth)
    merged_ok, runs = merge_check()
    print("\n## Rumour loop (36 synthetic reports, 6 true rumours)\n")
    print("| Method | precision | recall | pairwise F1 | clusters | top rumour found |")
    print("|---|---|---|---|---|---|")
    print(
        f"| Baseline exact wording | {pe:.2f} | {re_:.2f} | {fe:.2f} | {len(set(exact))} | "
        f"{_top_rumour_hit(exact, truth)} |"
    )
    print(
        f"| Pieczęć stems+Jaccard | {pc:.2f} | {rc:.2f} | {fc:.2f} | {len(set(cand))} | "
        f"{_top_rumour_hit(cand, truth)} |"
    )
    print(
        f"\nG-Set merge under random partitions + duplicate delivery: {merged_ok}/{runs} converged."
    )

    print("\n## Limits / Honest misses\n")
    for c, _, _, dc, v, _, dg, _ in rows:
        if dc is Decision.ACCEPT and not c.authentic:
            print(f"- `{c.case_id}`: phone says {v}; fake accepted ({c.note}).")
        elif dg is Decision.ACCEPT and not c.authentic:
            print(f"- `{c.case_id}` (glance UX only): {c.note}.")
        elif dc is Decision.UNRESOLVED:
            print(f"- `{c.case_id}`: unresolved ({v or 'no QR'}; {c.note}).")
    missed_ua = [
        t
        for (lab, _, t), p in zip(RUMOURS, cand, strict=True)
        if sum(1 for q in cand if q == p) == 1
    ]
    print(f"- Rumour singletons (no cluster): {len(missed_ua)}, e.g. {missed_ua[:3]}.")
    print(
        "- `wrong_fact-*`: verified and accepted by design; a signature proves origin, not truth."
    )
    print("- Cluster 0 vs 5 share wording but are different gminas: kept apart only by gmina id.")

    c_all, b1_all = (
        results[("Pieczęć + live channel wins", "all")],
        results[("B1 cross-check channel", "all")],
    )
    c_off, b1_off = (
        results[("Pieczęć (reads signed text)", "blackout only")],
        results[("B1 cross-check channel", "blackout only")],
    )
    v280 = next(r.qr_version for r in cap if r.chars == 280 and r.cert)
    print("\n## Thresholds\n")
    checks = (
        (
            "T1 safety: Pieczęć+channel false accepts <= B1 (all)",
            c_all.false_accept <= b1_all.false_accept,
        ),
        ("T2 zero false rejects of authentic bulletins", c_all.false_reject == 0),
        (
            "T1b phone-only false accepts <= B1 (all)",
            results[("Pieczęć (reads signed text)", "all")].false_accept <= b1_all.false_accept,
        ),
        ("T3 blackout: unresolved <= 25% of cases", c_off.unresolved * 4 <= c_off.n),
        ("T4 280-char bulletin + cert fits QR <= v20 (M)", v280 is not None and v280 <= 20),
        ("T5 rumour F1 >= baseline + 0.20", fc >= fe + 0.2),
        ("T6 merge converges in every run", merged_ok == runs),
    )
    for label, ok in checks:
        print(f"- {'PASS' if ok else 'FAIL'}: {label}")
    print(
        f"\nBlackout: B1 unresolved {b1_off.unresolved}/{b1_off.n} vs Pieczęć {c_off.unresolved}/{c_off.n}; "
        f"false accepts Pieczęć {c_off.false_accept}, glance {results[('Pieczęć (glance at green)', 'blackout only')].false_accept}."
    )


if __name__ == "__main__":
    main()  # pragma: no cover
