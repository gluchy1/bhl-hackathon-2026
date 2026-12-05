# Idea test: Reach-Check (who never received the warning)

2026-12-05, kill test. Card: [ideas.md](../../ideas.md#reach-check-who-never-received-the-warning). Code: `examples/demo-starter/src/demo_api/analyses/reachcheck/` (spike; `backtest/` is a package so the shared `backtest_all` test stays untouched. Integration adds a suite and renames it to `backtest.py`). Tags: [verified in code/data], [confirmed in source] (page opened), [snippet] (search excerpt only), [hypothesis].

**Verdict: no-go** as specified. The mechanism works, but it does not change the door-knock decision against today's practice. Weighted score **52/100**.

## A. Can it work (technical spike)

Built in `reachcheck/crdt.py` and `codec.py`:

- **Data model:** every tap is an immutable observation keyed by `(device, seq)` in a G-Set, so merging is a set union. The per-address status (`reached / not_heard / nobody_home / unknown`) is a monotone view. A "heard" tap counts only if it comes from a device enrolled at that address. In-person and nobody-home states count only from volunteer devices.
- **Merge correctness:** 200 random partition and gossip schedules, 16,220 acknowledgements. The G-Set loses **0**, with 0 non-convergent replays. A paper-style sheet per street with last-write-wins loses **4,979** [verified in code/data]. Tests also cover commutativity, associativity and idempotence over all merge orders.
- **Payload:** 5 B header + 7 B per tap + a 64 B Ed25519 signature per batch. A signed batch of 20 taps is 209 B. In Base45 at ECC M, a QR holds **19 taps at v10, 47 at v15 and 128 at v25** [verified in code/data]. Capacities match the ISO 18004 table: 20, 311, 1451 and 3391 alphanumeric characters for v1, v10, v25 and v40. One QR scan per street is realistic; a whole village needs several codes or deltas.
- **Crypto:** a tampered byte or a replay into another campaign is rejected. Pure-Python verify plus decode takes 3–6 ms per batch on a laptop [verified in code/data].
- **Browser, late 2026:** **feasible, but on iOS only if installed.**
  - Web Crypto Ed25519 works in Chrome 137+, Firefox 129+ and Safari/iOS 17+ [confirmed in source, caniuse].
  - iOS deletes a website's storage after 7 days without a visit, unless it is installed to the Home Screen [confirmed in source, WebKit blog 10218/14403].
  - iOS has no `BarcodeDetector` [confirmed in source, caniuse], so it needs jsQR or zxing. The camera is buggy in installed iOS apps [snippet].

## B. Backtest

Run: `uv run --locked python -m demo_api.analyses.reachcheck.backtest` (from `examples/demo-starter`; `--adoption X` sweeps the share of households that tap).

**The data is SYNTHETIC.** No public per-address heard/not-heard data exists for Poland. There are 40 villages: 16 named edge cases and 24 random draws, 5,358 households in total.

- **Truth generator:** siren range decay (worse at night), SMS reach (lower for elderly households), multi-household addresses and who is home. Reach-Check sees only taps, never these parameters.
- **Biases against Reach-Check:** unreached residents tap less (0.1–0.9×), 0–10% mis-taps, spoofed "heard" taps, and multi-household addresses. Truth and taps use separate RNG streams.
- **Decision metric:** households not reached by the alert and still not warned in person at the deadline (30–120 min), with the same volunteers, time per door and street split.

**Baselines:**

- `walk_all`: every door in street order.
- `soltys_memory` (today's realistic practice): the sołtys knocks streets and doors with elderly residents first, using local knowledge and no app.
- `online_form`: Reach-Check's prioritisation, but taps arrive only over a live network, like the Kaua'i or Warntag forms.

**Candidate:** offline queue, QR relay during the outage, G-Set merge, knock `not_heard` and `unknown` addresses first (elderly-weighted), then re-check addresses reported "heard". `oracle` is the upper bound.

| Metric | n | walk-all | sołtys memory (today) | online form | **Reach-Check** | oracle |
|---|---:|---:|---:|---:|---:|---:|
| Households still unwarned at deadline (all) | 40 | 1239/1470 (84%) | 1051/1470 (71%) | 1042/1470 (71%) | **1046/1470 (71%)** | 669/1470 (46%) |
| … adoption ≤ 5% | 9 | 259/316 (82%) | 228/316 (72%) | 228/316 (72%) | **228/316 (72%)** | 136/316 (43%) |
| … adoption ≥ 15% | 25 | 760/897 (85%) | 642/897 (72%) | 633/897 (71%) | **638/897 (71%)** | 383/897 (43%) |
| … network outage cases | 14 | 357/465 (77%) | 308/465 (66%) | 308/465 (66%) | **312/465 (67%)** | 190/465 (41%) |
| False 'reached' (unwarned behind a heard tap) | 40 | 0 | 0 | 22 | **28** | 0 |
| Never-reached list precision (mean) | 40 | 0.34 | 0.28 | 0.30 | **0.31** | 0.15 |
| Never-reached list recall (mean) | 40 | 1.00 | 1.00 | 0.97 | **0.97** | 1.00 |
| Cases better / worse than sołtys memory | 40 | – | – | 9 / 7 | **10 / 9** | – |
| Gmina reach-% estimate abs error (pp, mean) | 40 | – | – | 21.9 | **16.2** | – |
| Time-to-reach median error, raw → skew-corrected (min) | 40 | – | – | – | **6.1 → 4.5** | – |
| Acks lost after merge, 200 random partitions | 16220 | 4979 (per-street LWW sheet) | – | – | **0** (non-convergent: 0) | – |

Tap-rate sweep (all 40 cases, unwarned households, sołtys memory = 1051):

| Tap rate | 1% | 15% (default) | 30% | 60% | 90% |
|---|---:|---:|---:|---:|---:|
| Reach-Check | 1062 | 1046 | 1006 | 965 | 919 |

Reach-Check is 0.5% better than the sołtys at the default rate and 4.3% better at 30%. It needs about 60% of households tapping to save 8%.

**Limits / Honest misses**

- **The decision gain is capped by adoption.** A skipped "heard" door saves only the 1.5 min knock, not the walk. At realistic tap rates (Warntag 2022 drew about 833k responses from about 84M people, roughly 1% [snippet]), Reach-Check matches the no-app sołtys.
- **Offline adds almost nothing over an online form** in this model: 1046 vs 1042 unwarned overall, and 312 vs 308 in outage cases. In `partition_120`, sparse relayed taps that lean towards "heard" made it worse: 16 vs 13.
- **The safety gate fails:** 28 unwarned households sat behind a "heard" tap at the deadline. The causes are mis-taps and multi-household addresses. The baseline has 0 by construction.
- **The "never reached" list has low precision (0.31),** because "unknown" dominates. The demo's "14 addresses never heard it" would be mostly unknowns, which is the red team's circularity point.
- **The gmina reach estimate is still off by 16 pp,** better than the online form's 22 pp. Door-knock answers are not a random sample, because the knocks are prioritised.
- **Not modelled:** geography (a flat 1 min between streets), revisits and the time to enrol. The thresholds were not pre-registered; they were set after the first run.

## C. Evidence & usefulness

**NIK D/25/507, citation conflict settled.** Text was extracted with macOS PDFKit on 2026-12-05. There are three separate documents. Both readings in our docs are correct, but they come from different documents, and **neither one is about residents who did not hear an alert**.

1. **Post-audit letter to the RCB director, 27 Nov 2025** ([PDF](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf)) [confirmed in source]:
   - p. 27: for two of the four operators, the send time was known only from the end-of-campaign report, "nawet po 8 godzinach" (up to 8 hours later). NIK says this raised doubts about "czy alert dotarł i czy stało się to niezwłocznie" (whether the alert arrived, and promptly).
   - p. 27: three of the four operators sent only once, to phones that were in the area at that moment.
   - p. 28: the RCB checklist already records the operator's count of subscribers reached. **So a network-side reach count exists**, though 19 of 22 checklists were incomplete.
   - p. 28: RCB wants to be able to target a single gmina.
   - The letter does not mention sirens at all.
2. **Letter to the Dolnośląski voivode, 19 Dec 2025** ([PDF](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,lwr~d_25_507_202511281209331764328173~id0~02,typ,kj.pdf)) [confirmed in source]: the Stronie Śląskie dam breach "nie dotarł[a] do Rządowego Centrum Bezpieczeństwa i nie zostały podjęte działania w celu ostrzeżenia ludności" (never reached RCB, and nothing was done to warn the population). That is a failure to **send** an alert, not a failure to reach people, and a reach map does not fix it.
3. **Letters to the Stronie Śląskie and Kłodzko mayors** ([Stronie](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,lop~d_25_507_202511281209331764328173~id3~01,typ,kj.pdf), [Kłodzko](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,lop~d_25_507_202511281209331764328173~id1~01,typ,kj.pdf)) [confirmed in source]:
   - The Stronie sirens were not switched on. The fire-station siren could not run on generator power.
   - Kłodzko considered sirens legally unusable for floods.
   - The fallback was loudspeaker cars.
   - Again, the failure was in **sending**, not in reaching people.

**Is reach unknown today?** Only partly.

- Operator delivery counts exist (above) [confirmed in source].
- The June 2025 Małopolska alert that did not arrive was found through complaints, not through monitoring ([Spider's Web](https://spidersweb.pl/2025/06/alert-rcb-nie-dotarl-wyjasnienie.html)) [confirmed in source]. That is a real gap, but it is regional, not per address.
- The two RMF24 articles cited by the card are about message content and night-time delivery, not non-delivery [confirmed in source].
- Cell Broadcast is planned for H2 2027 [snippet].

**The user.** Warning residents is the gmina's statutory task (Act on civil protection, art. 10). Sołtysi "nie są formalnie włączeni w system zarządzania kryzysowego" (are not formally part of crisis management) and in 2024 acted "obok systemu" (alongside the system) ([Batory 2026](https://www.batory.org.pl/wp-content/uploads/2026/02/Soltyski-i-soltysi.pdf)) [confirmed in source]. NIK found sołtys contact lists out of date: 10 of 26 in Nysa [confirmed in source]. We found no news story of a sołtys going door to door with a list. Today they use megaphones, Facebook and their own knowledge [confirmed in source, Batory 2025].

**What decision changes:** which doors to knock first [hypothesis]. Per the backtest, that decision barely moves. How often: real events are rare (a few per decade per gmina), plus siren tests. The real user and decision are **[hypothesis]**: no sołtys or crisis officer was contacted.

## D. Novelty

The three closest:

1. **KoboToolbox / ODK Collect.** Offline per-household forms with GPS, sync on reconnect and a map. Red Cross societies already use it for floods [snippet]. A gmina can build "address / heard / visited" in about an hour. **Difference:** no peer-to-peer QR merge, no "not visited" default, no time-to-reach curve.
2. **Kaua'i and Maui siren-test reporting.** Online heard / not heard / unclear / siren not activating reports, with Maui placing each report by GPS against the nearest siren ([Kaua'i bulletin, 2025-03-25](https://content.govdelivery.com/accounts/HIKAUAICOUNTY/bulletins/3d8afa9) [confirmed in source]). **Difference:** no address denominator, no offline mode, no door-knock list.
3. **National post-alert surveys:** BBK Warntag (2022: about 833k responses, about 53–54% reached by cell broadcast; 2024: 76%), NL-Alert reach surveys (73% among people aged 75+) [snippet], and [RAND RRA2451-1](https://rand.org/pubs/research_reports/RRA2451-1.html) on the US alert test (older and rural people missed more often [confirmed in source]). **Difference:** these are statistical and not actionable per address, but they estimate population reach better than one sołtys's sample.

Also: Everbridge two-way polling and NoiseCapture siren-audibility modelling [snippet]. No Devpost match. **Honest novelty:** offline QR merge plus a "not visited" address list. A juror can name a substitute for every other part (I = 2).

## E. Score (06 §4 rubric) and falsification

| Criterion (w) | Score | Evidence |
|---|---:|---|
| Innovation (.30) | 2 | Known parts (Kobo/ODK, siren forms, Warntag); no measured win over the no-app substitute (1046 vs 1051). |
| Resilience / theme (.20) | 4 | Full offline write, QR sync and signed batches; 0 lost acks vs 4,979 for LWW; bytes measured. iOS works only if installed. |
| Practicality (.20) | 2 | The user (sołtys) is named, but the decision does not change at realistic adoption; the gmina has no measured use for the map; GDPR applies (address + status). |
| Design (.20) | 3 | Two buttons plus a street checklist is plausible but untested; the list is mostly "unknown". |
| Completeness (.10) | 2 | Spike, backtest and 9 tests; no UI or API, not integrated. |
| **Weighted ×20** | **52** | was 73–75 in the synthesis |

**Falsification:**

- **The card's test** was "0 lost acks in N random partitions" and "false reached no worse than baseline".
  - Lost acks: **PASS** (0/16,220 across 200 partitions).
  - False reached: **FAIL** (28 vs 0).
- **Decision test** (defined here, after the first run, so treat it as post-hoc): Reach-Check must leave **≥ 20% fewer** households unwarned than `soltys_memory` at a tap rate ≤ 30%. **FAIL:** 0.5% at the default rate, 4.3% at 30% (1006 vs 1051).

## F. Verdict

**No-go** for Reach-Check as a door-knock and reach-map product.

- The CRDT and QR layer is sound and reusable: 0 lost acks, about 50 taps per v15 QR.
- But the product only helps the decision when most households tap, which no real survey reaches.
- An online form gives the same benefit, so the offline layer is not what creates the value.

**If the team still wants this space ("go with changes")**, pivot down a level to siren reach, measured per village:

- **The change:** one sołtys or OSP tap per village: "siren sounded / did not / test not heard".
- **What it uses:** the same G-Set, QR relay and signed batches.
- **What the powiat sees:** a siren-failure map within minutes.
- **The hook:** on 30 Jul 2026 an air-raid alarm covered 17 powiats, but sirens sounded in only 7 ([prawo.pl](https://prawo.pl/samorzad/alarm-na-lubelszczyznie-ujawnil-luki-w-systemie-ostrzegania,1549690.html) [confirmed in source by sub-agent]).
- **Why it might work:** it needs about 2,500 sołtysi in a województwo rather than 60% of households, so the adoption cap disappears.
- **Before building:** re-test it with a per-siren backtest. A 24 h plan only makes sense after that test passes:
  - **h0–6:** PWA with a two-button campaign card, IndexedDB queue and QR export/import (reuse `codec.py`).
  - **h6–12:** gmina/powiat map and G-Set merge endpoint.
  - **h12–18:** airplane-mode demo with three phones, plus a reconnect conflict.
  - **h18–24:** tests, README, pitch.

Otherwise, fold the G-Set + QR code into the chosen idea as its sync layer.
