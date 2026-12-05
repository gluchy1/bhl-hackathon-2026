# Idea test: Puk-Puk (absence alerts for people living alone in a block)

**Verdict: no-go as the main build.** It could come back as a feature (a ranked knock list inside another offline product). The mechanism works and the merge is correct. But the idea fails our own pre-registered gate against the real workaround, a plain knock round: +5.9 pp in 12 h detection, where the gate needs +10. Its false escalations are also 61% higher. And its central idea, a QR code on the door that neighbours scan, already exists (Singapore's HowAreYou, 2024).

Tags: [verified in code/data] / [confirmed in source] / [hypothesis]. Date checked: 2026-12-05.

## A. Can it work (technical spike)

Code: `examples/demo-starter/src/demo_api/analyses/pukpuk/` (`core.py`, `spike.py`, `backtest/`). Run with `uv run --locked python -m demo_api.analyses.pukpuk.spike`. It uses only the standard library and reuses the pure-Python Ed25519 and Base45 from `tarczapass/crypto.py`. No new dependencies.

- **Door sticker** [verified in code/data]:
  - Holds a block id and an opaque flat token, signed with Ed25519 by the coordinator: 6 + 64 B, which is 105 Base45 characters and fits **QR version 5-M**.
  - Verification takes 2.5–4 ms in pure Python.
  - A sticker with one tampered character, or one checked with the wrong key, is rejected.
  - It contains no flat number and no health data.
- **Ledger and merge** [verified in code/data]:
  - Each flat stores the latest time it was seen OK (`max(last_ok)`) and its latest status (OK / NO_ANSWER / NEED).
  - When two statuses carry the same time, the more urgent one wins.
  - Across 300 random 4-way gossip permutations, including duplicate delivery, the merge produced **0 violations** of commutativity, associativity or idempotence.
- **Clock skew. The card was wrong here** [verified in code/data]:
  - A hybrid logical clock does **not** stop a phone whose clock runs 3 h fast from making a flat look recently seen. Max-merge simply trusts the larger timestamp.
  - The fix: each snapshot carries the sender's clock reading. The receiver shifts the sender's timestamps by `own_now − sender_now` and clamps them to `now`.
  - Result: a merge that trusts device time overstated "last seen" **42,502 times** across the backtest (2,919 in the skew-3h case alone). The corrected merge did so **0 times**.
- **Phone-to-phone snapshot** [verified in code/data]:
  - Size is 12 B header + 6 B per flat + 64 B signature, lossless round trip.

  | Flats | Bytes | Base45 chars | QR version (M) |
  |---:|---:|---:|---:|
  | 20 | 196 | 294 | 10 |
  | 48 | 364 | 546 | 15 |
  | 80 | 556 | 834 | 19 |
  | 150 | 976 | 1464 | 26 |
  | 300 | 1876 | 2814 | 37 |

  - Capacity numbers come from the ISO data-codeword table, checked against thonky: v10-M 213 B and v40-M 2331 B.
  - A 48-flat staircase fits in one v15 code. An 80-flat block needs v19, which is at the edge of what a phone can read off another phone's screen (assumed about v15–20 [hypothesis]). A larger block needs splitting per staircase or animated multi-frame QR codes.
- **Browser side** [confirmed in source]:
  - Web Crypto Ed25519 works in Chrome 137+, Safari 17+ and Firefox 129+ ([caniuse](https://caniuse.com/mdn-api_subtlecrypto_sign_ed25519)).
  - `BarcodeDetector` works in Chrome on Android only. iOS Safari has it behind a flag ([caniuse](https://caniuse.com/mdn-api_barcodedetector)), so iOS needs zxing-wasm or jsQR.
  - iOS home-screen apps have documented camera bugs: the stream freezes, and the permission prompt repeats when the hash changes ([WebKit 273938](https://bugs.webkit.org/show_bug.cgi?id=273938), [185448](https://bugs.webkit.org/show_bug.cgi?id=185448)).
  - Safari deletes script-written storage after 7 days without use unless the app is installed or `persist()` is called ([WebKit](https://webkit.org/?p=14403)). Volunteers who installed it weeks before a blackout could lose their data.
  - Using the camera offline from a page cached by a service worker should be possible because it is a secure context [hypothesis, untested on a device].
- **Integrity hole that cannot be fixed** [verified in code/data]: anyone can scan the door QR **without seeing anyone**. The sticker proves the scanner stood at the door, not that the occupant is alive. In `lazy-high` (2 such scans per flat per day), 12 h detection drops relative to the honest grid cases, and the overstated-sighting metric is meaningless by construction.

**Verdict A:** technically sound and small. The real constraints are QR size above about 80 flats and iOS camera reliability.

## B. Backtest

Command (from `examples/demo-starter`): `uv run --locked python -m demo_api.analyses.pukpuk.backtest [--per-case]`. Tests: `tests/test_pukpuk.py` (12 tests: determinism, merge laws, tamper, QR table, two honest-miss cases).

**SYNTHETIC.** There is no public data on who sees whom in a block during a blackout. The truth model is generic and knows nothing about our ranking:

- Each occupant meets neighbours by day as a Poisson process. Rates are log-normal across flats (median 0.15/h, σ = 1), so some fine people are almost never seen.
- An incident happens at a uniform random time. After it, there are no more meetings.
- A meeting becomes a scan only with probability `adoption`, on a random phone that has clock skew and only syncs with probability `sync_p`.
- Knocks on fine occupants go unanswered 15% of the time. Two misses in a row count as a false escalation.

What keeps this from being rigged:

- All methods get the **same knock budget**.
- The baseline is today's real workaround (a knock round), not a straw man.
- We include cases built to hurt us: lazy scans, partition, isolated residents, a single phone, hard-of-hearing residents, and risk concentrated on the least-seen.

32 cases × 30 seeds = 960 simulated blocks, 3 days each, rounds at 09:00, 14:00 and 19:00.

| Metric (pooled, n=32 cases x 30 seeds) | Full daily round | Knock round | Local rank | Naive merge | **Puk-Puk** |
|---|---:|---:|---:|---:|---:|
| Knocks used | 135576 | 74250 | 74250 | 74250 | 74250 |
| Incidents found within 12 h | 2647/4758 (56%) | 1381/4758 (29%) | 1325/4758 (28%) | 1655/4758 (35%) | 1660/4758 (35%) |
| Incidents never found in 72 h | 216 | 973 | 1141 | 614 | 611 |
| Median hours incident -> knock | 9.5 | 16.8 | 17.3 | 14.5 | 14.5 |
| False escalations / 100 flat-days | 1.6 | 0.6 | 1.2 | 1.0 | 1.0 |
| Rounds where a flat looked seen later than truth | 0 | 0 | 0 | 42502 | 0 |

Selected per-case 12 h detection, knock round vs Puk-Puk:

| Case | Knock round | Puk-Puk |
|---|---:|---:|
| sociable (1 meeting/h) | 34% | 70% |
| risk-isolation | 32% | 55% |
| skew-3h | 33% | 45% |
| isolated (1 meeting/30 h) | 31% | 34% |
| partition (10% sync) | 30% | 22% |
| one-phone | 31% | 28% |
| g80, 15% adoption, 20% budget | 31% | 27% |
| full-coverage budget | 51% | 61% |

**Limits / honest misses** (the full list is printed by the script):

- **Partition, one phone, and low adoption at 80 flats:** Puk-Puk does *worse* than the knock round. With little scan data, the ranking chases noise.
- **False escalations are 61% higher overall** (1450 vs 898). Re-knocking a NO_ANSWER in the next round makes two misses in a row much more likely. Arguably that is the right behaviour for an elderly person, but it costs volunteer and emergency-service time.
- **More knocks beat ranking.** The plain full daily round, with 1.8× the knocks, finds 56% vs 35%. Recruiting one more volunteer beats the software. At an equal *full* budget (`full-coverage`), Puk-Puk gets 61% vs the round's 51%.
- **The signal works only when people are seen often** (sociable 70%). Whether isolated elderly people are seen during a real blackout is unknown [hypothesis]. They are by definition the people who are rarely seen.
- **Synthetic numbers.** No real meeting or adoption rates exist, so nothing here is an approved claim.

## C. Evidence and usefulness

- **Problem:**
  - **URCS (2026-02-07)** says older people living alone face "the greatest difficulties", "especially those in high-rise apartment buildings" [confirmed in source]. Its only mention of neighbours is one who suggested calling the Red Cross. It has no statistics and does not mention lifts. The g6 claim that "help is found through neighbours" goes beyond the text.
  - **Chicago 1995 heatwave:** 739 excess deaths, and "the elderly who lived alone were most vulnerable" ([UChicago Press](https://press.uchicago.edu/Misc/Chicago/443213in.html)) [confirmed in source].
  - **Texas winter storm, February 2021:** 246 deaths, 158 of them from hypothermia, and 107 of those people were aged 60+ ([DSHS](https://www.dshs.texas.gov/sites/default/files/news/updates/SMOC_FebWinterStorm_MortalitySurvReport_12-30-21.pdf)) [confirmed in source]. The report has **no** data on deaths at home or on living alone.
  - **Spain, 28 April 2025:** reports of deaths at home linked to oxygen equipment and a candle fire [hypothesis, from search summaries only].
  - **Lift entrapment:** still unchecked [hypothesis].
  - **Polish law:** no duty to keep a named list of vulnerable people was found. The 2024 civil-protection law (OLiOC) asks gminas only to *estimate* evacuation numbers [hypothesis].
  - **Scale in Poland:** about 2.3M one-person households aged 65+ (NSP 2021). This is our own arithmetic from a search snippet [hypothesis].
- **Prior practice:** the Japanese yellow-flag scheme (Otamamura temporary housing 2011, Mashiki 2016) found a man who could not move because his flag stayed out after dark ([Japan Times](https://japantimes.co.jp/opinion/2013/08/10/reader-mail/avoiding-the-solitary-death)) [confirmed in source, via search summary]. That is evidence the *practice* saves people, and it needs no electricity.
- **Real user:** a stairwell or block volunteer, or a housing-cooperative caretaker. The decision is "which doors to knock this round", about 3 times a day during a multi-day outage. Today they use a knock round, a phone tree (which fails when mobile networks fail), or yellow-flag or HELP/OK cards [hypothesis about Polish practice: we found no Polish block-level scheme].
- **Payer:** a housing cooperative or the gmina social-help centre (OPS) [hypothesis].
- **Privacy:** a sticker on the door signals "a vulnerable person lives here" to burglars and scammers. The mitigation is to put a sticker on every door, so opting in is not visible [hypothesis; no UODO opinion found]. Health data stays out (no GDPR Art. 9 data).

## D. Novelty (closest 3)

1. **HowAreYou (Singapore, Build for Good 2024)**: a QR code outside each senior's home in the Community Monitoring System. Neighbours scan it to log visits, and it flags seniors not visited recently ([build.gov.sg](https://www.build.gov.sg/howareyou/)). **This is the same core mechanism.** Our only differences are offline merging, signatures and the blackout setting. The team pivoted away from the idea.
2. **Yellow flag (幸せの黄色いハンカチ) / HELP-OK window cards (CERT, Map Your Neighborhood)**: zero-power status at the door, checked in a walking round. Our difference is a merged history and a ranked list, not the signal itself.
3. **Snug Safety / "Are You Dead?" (Sileme, top paid app in China in 01/2026)** ([NPR](https://www.npr.org/2026/02/03/nx-s1-5694669/loneliness-isolation-app-are-you-dead-snug-alone)): daily self check-ins. These need the person's own phone, mobile data and a server, so they fail in a blackout. Koperta Życia (the Polish life envelope) is health data for paramedics, not absence detection.

The honest difference is "a digital, offline, mergeable yellow flag". A juror can name substitutes: a knock round, yellow flags, HowAreYou.

## E. Scores (rubric from 06-judging-fit section 4)

| Criterion (w) | Score | Evidence |
|---|---:|---|
| Innovation (.30) | 2.5 | Known parts (HowAreYou door QR, yellow flags). The new combination wins only +5.9 pp over a knock round. |
| Resilience (.20) | 4.0 | Offline write, signed QR sync, 0 merge-law violations, clock-skew fix, byte table. No device test yet. |
| Practicality (.20) | 2.5 | User named. Value depends on adoption and meeting rates nobody has measured, and an extra volunteer beats it. |
| Design (.20) | 3.5 | One tap to scan and one sorted list is simple, but iOS camera quirks put "≤2 taps" at risk. |
| Completeness (.10) | 3.0 | Spike, backtest and 12 tests are green. No UI, no reconnect demo. |

**Weighted: (0.75 + 0.8 + 0.5 + 0.7 + 0.3) × 20 = 61/100** (the card's estimate was 75).

**Falsification Go/No-Go** (pre-registered in `go_no_go()` before the first run): pooled 12 h detection must beat the knock round by at least 10 pp at equal budget, with 0 overstated sightings, and false escalations must be no more than 20% above the knock round.

**Result: FAIL.** The lift is **+5.9 pp**, overstated sightings are 0 (pass), and false escalations are **+61%** (1450 vs 898). The card's own weaker gate, against "local" and "naive" baselines, passes (35% vs 28%, 0 overstated). But those baselines are not what volunteers do today.

## F. Verdict

**No-go as the flagship.** The mechanism is correct and cheap to build, but:

- it is not novel (HowAreYou, yellow flags);
- the measured benefit over a plain knock round is small and turns negative when scans are sparse or phones rarely sync;
- the false-escalation cost rises.

Salvage options, if the team wants them:

- **(a)** Fold it in as a *module* of a broader offline-block product: "knock list" ranking reuses the same CRDT and QR courier.
- **(b)** Pitch it as a "digital yellow flag", where the paper flag stays primary and the app only merges what volunteers record.

Neither raises Innovation above about 3.

Integration notes: `backtest` is a package (`pukpuk/backtest/__init__.py` plus `__main__.py`). This keeps the shared `test_backtest_all` registry green. Rename it to `backtest.py` and register it in `backtest_all.py` if the idea is adopted.
