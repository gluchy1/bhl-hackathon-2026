# 03 — Why and how to solve a chosen problem

Date: 2026-12-05 (cited sources verified 2026-12-05). Research only. Four subagents covered value logic, validation, before/after demos, and the AI-lever/prior-art question. Tags follow [`prep/ideas.md`](../ideas.md): `[verified]` = our own backtest, `[source]` = cited, `[GUESS]` = unverified. All demo numbers below are **synthetic, deterministic, n = 10–12** (run: `cd examples/demo-starter && uv run --locked python -m demo_api.backtest_all`, all 5 passed). None is in [`prep/brief.md#approved-claims`](../brief.md#approved-claims) yet.

## 1. Value logic (hospital continuity vs. TarczaPass)

**LifeClock / Pro**
- **Payer and user:** the hospital director or technical director pays, or the founding authority (powiat or voivodeship). Technical and ward staff use it. 888 general hospitals `[source: approved claim]`.
- **Decision that changes:** which loads to shed, in what order, and when to trigger resupply or transfer. Today that is a binder plus judgment. With LifeClock it is a computed Time-to-Zero with ICU/OR protected.
- **Why now:**
  - Wrocław USK, 2026-03-01: a transformer flooded, the hospital ran about 2 weeks on emergency power and was given 3 generators from state reserves `[source: https://www.rmf24.pl/regiony/wroclaw/news-wroclawski-szpital-dwa-tygodnie-po-awarii-wraca-normalne-zas,nId,8072545]`. A Polish case, fresher than Iberia.
  - NIK audit of 15 hospitals, published 2026-03: all 15 had generators and 13 had UPS, but servicing and test runs were unreliable and 8 directors had no written operating instructions for the energy equipment `[source: https://www.bankier.pl/wiadomosc/Szpitale-maja-agregaty-ale-czy-maja-procedury-NIK-wytyka-bledy-9104642.html]`.
  - NIS2/KSC: the continuity-plan deadline is 2027-04-03 `[source: https://grantthornton.pl/publikacja/nis2-i-uksc-jest-podpis-prezydenta-terminy-obowiazki-i-kogo-dotycza-zmiany/]`.
- **Why software and not a bigger generator:** the binding constraint is knowing and coordinating, not capacity. NIK found 7 of 15 hospitals already had generator capacity above total demand. Software complements hardware. Claim that and no more.
- **Weak points a jury or Kogito would attack:**
  - Hospitals already have generators and (per NIK) mostly written procedures, so it looks like a documentation problem.
  - Public hospitals are slow, grant-driven buyers.
  - The solver needs digitised load and fuel data.
  - It must beat an engineer with a spreadsheet.
  - Penalties are soft until 2028.
  - The multi-station CRDT is the real "why an app" answer, but only if it is shown on screen.

**TarczaPass**
- **Payer and user:** merchants benefit. Banks or schemes would have to issue the signed limits. Gminas and shelters would pay for SafeRoster from the OLiOC budget.
- **Evidence the pain is real:**
  - PL card/BLIK outage 2025-09-13, about 1 hour `[source: https://api.sejm.gov.pl/sejm/term10/interpellations/12541/body]`.
  - PL card outage 2026-04-20 `[source: https://www.wroclaw.pl/dla-mieszkanca/awaria-platnosci-karta-w-poniedzialek-20-kwietnia]`.
  - Spain 2025-04-28: shops went cash-only `[source: https://www.bde.es/wbe/en/inicio/noticias/monitorizacion-del-impacto-del-apagon-el-sistema-financiero.html]`.
  - No quantified zł loss per outage-hour was found. Do not invent one.
- **Biggest weak point:** Mastercard is making offline card payments standard in Europe, with an issuer-set cap up to €200 per transaction. New cards arrive from Feb 2027 and new terminals from May 2027 `[source: https://thepaypers.com/payments/news/mastercard-expands-offline-payments-across-europe]`. The incumbents are delivering the TarczaPay half. SafeRoster (shelter check-in with no PII) has a clearer public buyer and less competition.
- **Other attacks:** no real bank will sign these vouchers; double-spend is only detected after the fact, and someone bears that loss; BLIK and e-Recepta stay unsolved offline.

**Corrections to `prep/` claims (apply before the pitch)**
- "Personal director liability from 2027" is overstated. The fine is capped at 300% of pay, or 100% for public-entity managers, and penalties can first be imposed about April 2028 `[source: https://czasopismo.legeartis.org/2026/04/odpowiedzialnosc-kierownika-podmiotu-kluczowego-waznego-nis2-ustawa-krajowym-systemie-cyberbezpieczenstwa/]`. 2027-04-03 is the implementation deadline.
- "~167 deaths in Spain" is not tied to hospitals or generator failure. The CI is +28 to +300 `[source: https://sciety.org/articles/activity/10.1101/2025.06.03.25328877]`. Eurosurveillance reports 147 (95% CI −35 to 330) and says causes can't be attributed `[source: https://www.eurosurveillance.org/content/10.2807/1560-7917.ES.2025.30.26.2500405]`. Say "excess mortality estimates of 147–167, cause not attributed".
- "5–10% peak-shaving" is unsourced `[GUESS]`. Peak-shaving needs a battery, so it is not software-only.
- The Rozporządzenie §42 (30% peak) and the 0.5 s / 15 s switchover figures could not be verified from a primary source. Cite them only after checking.

## 2. Why software, and where AI does and does not belong
- **No idea needs an LLM.** Every value driver is deterministic: a discrete-time solver with a Group 2 floor, Haversine/time-window dedupe plus A*, Ed25519 plus Bloom/CRDT merge. Dispatch research keeps LLMs away from decisions, with a human in the loop `[source: https://arxiv.org/pdf/2402.10908]`.
- **An on-device LLM would clash with the "<1 MB bundle" claim** and cannot be unit-tested for determinism `[GUESS on size/latency]`.
- **Wording that costs points:** "AI optimizer", "disinfo detector". Say "solver / digital twin" and "transparent rule-based trust score". Polish engineers on the jury will probe false positives.
- **Bloom filter:** frame it as probabilistic, "maybe checked in", never a hard "safe". The demo already shows 3.13% false-safe answers, rising to 25.15% in the 3000-evacuee, 1 KB case `[verified]`.
- **Prior art, one line each, and what we must beat:**
  - Ushahidi is crowd mapping with manual triage and no stated offline mode `[source: https://www.ushahidi.com/]`.
  - Meshtastic needs LoRa radios `[source: https://meshtastic.org/docs/]`.
  - Briar is chat only, with Bluetooth range of about 10 m `[source: https://briarproject.org/how-it-works/]`.
  - Bridgefy had security flaws in its mesh `[source: https://www.usenix.org/conference/usenixsecurity22/presentation/albrecht]`. Our QR transport must show signatures and bounded payloads.
  - Everbridge is cloud push, top-down `[source: https://www.everbridge.com/wp-content/uploads/DS-Mass_Notification.pdf]`.
  - RCB Alert is a one-way SMS broadcast `[source: https://www.gov.pl/web/rcb-en/rcb-alert--faq]`. Our value is the return channel and hospital-side decisions.
  - Hospital SCADA already does priority shedding. Beat it on cost and on drills that don't cut live power `[source: https://www.power-eng.com/operations-maintenance/standby-power-system-at-florida-hospital-covers-all-loads/]`.

## 3. Minimal proof of value (~6 h inside the 24 h)
Smallest loop = input → decision → measurable output, with the manual parts disclosed to the jury (Regulamin §3 needs a working prototype).
- **LifeClock Pro:** fixtures → shed plan → Time-to-Zero stays above ETA + margin while Group 2 stays protected. Two tabs reserve fuel concurrently and a priority merge shows an audit diff. Fake: telemetry sliders and the convoy ETA feed. Risks: reads as a calculator; synthetic fixtures; sync not visible.
- **TarczaPass:** sign a voucher, verify it offline, catch the double-spend on reconnect, then use the same QR for shelter check-in. Fake: bank provisioning. Risks: who is the issuer; the loss bound; QR scan and Web Crypto flakiness.
- **AegisDispatch:** the demo trades false closures for unsafe routes. PulseGrid is a scope risk (two half-products). Both are lower priority for a 6 h proof.

## 4. Fast validation playbook (roles are a GUESS: A = domain/pitch, B = solver/data, C = UI/demo)

| Slot | Technique | Owner | Pass / fail |
|---|---|---|---|
| Sat 12:00–13:00 | 60-min falsification test from the [`ideas.md`](../ideas.md) card; threshold written first | A+B | Numeric |
| Sat 13:00–14:00 | Offline backtest + clickable fake-door ("request a blackout drill") | B / C | Name+role+email left counts; a click alone doesn't |
| Sat 14:30 | Kogito coffee break, Mom-Test mode, no pitching | A (C notes) | ≥1 commitment (time, intro, LOI) |
| Sat afternoon | Mentor checkpoint on real flow; concierge run on a mentor's real tank/load numbers | A, B | Mentor names a decision it changes |
| Sat evening | Wizard-of-Oz: mentor taps UI while B injects the flood alert from a second laptop | C / B | 3+ people finish the task unprompted |
| Sun by 09:30 | "What we learned" slide | A | Numbers tagged |

- **Interview script (10 min):**
  1. Walk me through your last power outage. What happened first?
  2. How do you estimate how long fuel or batteries last?
  3. Who decides, and with what tool (paper, Excel, WhatsApp)?
  4. What did the last drill or incident cost?
  5. What did you try? What did you dislike?
  6. Who owns the budget?
  7. How often does this come up?
  8. (60 s demo) What would stop you using it Monday?
  9. Can I get 15 more minutes with real numbers, or an intro to the decider?
  10. Who else should I talk to?
- **Polish for the key questions:**
  - Q1: "Opowiedz o ostatniej awarii zasilania. Co stało się najpierw?"
  - Q2: "Jak dziś szacujecie, na jak długo starczy paliwa lub baterii?"
  - Q9: "Czy możesz poświęcić 15 minut na realne dane albo przedstawić osobę, która o tym decyduje?"
- **Pass:** specific past incidents, a named workaround or cost, a commitment. **Fail:** "great idea", "I'd use it", no next step. Gate: ≥3 passing interviews incl. 1 domain mentor, or pivot `[GUESS]`. A hackathon audience flatters, so weigh clicks lightly.
- **Datasets (check licences, then log in [`submission/data-ledger.md`](../../submission/data-ledger.md)):** ENTSO-E Iberian incident reports (timeline only) `[source: https://www.entsoe.eu/publications/blackout/28-april-2025-iberian-blackout/]`; IMGW open data `[source: https://danepubliczne.imgw.pl/]`; Copernicus EMSR756 `[source: https://mapping.emergency.copernicus.eu/activations/EMSR756]`, terms unconfirmed. No open Polish hospital backup-power dataset was found, so keep the synthetic fixtures labelled synthetic.

## 5. Before-vs-after demo and falsifiable metrics

| Demo | Baseline → candidate (headline) `[verified, synthetic]` | Honest miss to show | Falsifiable metric |
|---|---|---|---|
| LifeClock (n=12) | Plans reach convoy 11/11 → 10/11; TTZ MAE 14.9 → 9.8 min; Group 2 fuel claims 2/5 → 4/5 | Unsafe over-forecasts 1/12 → 2/12; worn engine off by 33 min | PASS if ≥10/11 survivable plans reach the convoy, MAE ≤ 10 min, Group 2 served ≥ 4/5 |
| TarczaPass (n=10) | Merchants unpaid 16 → 0; sync bytes 7411 → 984 | Legit sales refused 2 → 6; bank absorbs 650 zł; false-safe roster 0% → 3.13% | PASS if unpaid = 0 and merge converges in 10/10, refusals ≤ 6, bank exposure ≤ 650 zł |
| PulseGrid (n=10) | Hospital survives 7/10 → 9/10; sync bytes 1098 → 61 | **Convoy into blocked road 0/10 → 3/10**; block recall 0.86 → 0.57 | PASS if survives ≥ 9/10, delay ≤ 10 min, with the 3/10 shown |
| AegisDispatch (n=11) | False closures 5 → 2 | Missed closures 0 → 3, unsafe routes 0 → 3 | PASS if false closures ≤ 2/11, unsafe ≤ 3/11, listed on screen |

- **Strongest "after" already in code:** LifeClock. Its `SurvivalChart` plots "No action" vs "Shedding plan" against the convoy ETA line. Add a PASS/FAIL chip (green line above ETA).
- **Gaps:** TarczaPass has no baseline lane (add a "naive sync | TarczaPass" toggle with an unpaid counter 1 → 0). AegisDispatch does not show the first-report baseline (add side-by-side maps from the same report stream). PulseGrid needs a baseline bar and a red "convoys into blocked road" counter.
- **Common to all four:** a "run backtest" button printing PASS/FAIL, `merge_orders_checked` on screen, "synthetic, n=10–12, deterministic" on every slide, and a pre-recorded 60 s backup.
- **Pitch craft:** problem 15–20 s, one-sentence solution, live demo 60–90 s `[source: https://angelhack.com/blog/10-tips-to-help-you-rock-your-next-hackathon-demo/]`. Judges want one "now possible" moment plus admitted limits `[source: https://blog.jetbrains.com/ai/2026/06/how-to-win-a-hackathon-notes-from-the-judging-table/]` (read via search summary only).

## 6. Problem → solution → proof canvas (reusable)

```
IDEA: ____            TRACK/SUB-CHALLENGE: ____        OWNER: ____
1 USER & PAYER     who uses it / who signs the PO / their current tool
2 DECISION         the one decision that changes, and its cost today
3 WHY NOW          dated, cited trigger (law, incident, outage)
4 STATUS QUO       substitute it must beat (+ URL)
5 SOLUTION SLICE   input → engine → output, <6 h, what is faked
6 SOFTWARE LEVER   why code (not hardware / not LLM); offline/sync angle
7 BASELINE         the simple rule it is measured against
8 METRIC           numeric PASS threshold, n, command, checkable <60 min
9 HONEST MISS      case where it loses (shown on screen)
10 VALIDATION      interview / fake-door / commitment target + deadline
11 DEMO (90 s)     before shot → trigger → after shot, with the counter
12 KILL CRITERION  result that makes us switch idea
13 JURY MAP        which of 30/20/20/20/10 each element earns
```

### Filled: LifeClock Pro + Convoy Link
1. **User/payer:** hospital technical director / director; founding authority. Tool today: binder plus Excel.
2. **Decision:** which loads to shed and when to call resupply. Today a judgment call.
3. **Why now:** Wrocław USK outage Mar 2026; NIK 2026 findings on test runs and procedures; continuity-plan deadline 2027-04-03 (fines from about 2028).
4. **Status quo:** vendor SCADA, paper procedures. Must beat them on cost and on drills that don't cut live power.
5. **Slice:** fixtures → solver → shed plan → TTZ above ETA + margin; two tabs reserve fuel and a priority merge shows an audit diff. Fake: telemetry, ETA feed.
6. **Lever:** deterministic solver plus CRDT, no LLM; works in airplane mode.
7. **Baseline:** linear burn, shed-all rule, last-write-wins claims.
8. **Metric:** ≥10/11 plans reach the convoy, MAE ≤ 10 min, Group 2 served ≥ 4/5 `[verified in current harness]`.
9. **Honest miss:** unsafe over-forecast 2/12; a worn engine off by 33 min.
10. **Validation:** ask one domain mentor for their real tank and load; target 1 commitment before Sat 18:00 `[GUESS]`.
11. **Demo:** 6h40 vs 11h ETA turns critical → "Optimize" → green line crosses above ETA; two tablets reserve fuel, OIOM wins.
12. **Kill:** no mentor names a decision it changes, or the sync can't be made visible.
13. **Jury:** innovation (solver + CRDT), resilience (offline), practicality (NIS2 story), UX (single chart).

### Filled: TarczaPass (SafeRoster-led)
1. **User/payer:** gminas and shelters (OLiOC budget); merchants as secondary.
2. **Decision:** a shop accepts or refuses an offline payment; a family learns a relative checked in, with zero PII.
3. **Why now:** PL payment outages 2025-09-13 and 2026-04-20; the Iberian blackout caused a cash-only shift.
4. **Status quo:** cash, and Mastercard offline cards (new cards from Feb 2027, ≤ €200 cap). Differentiate on the shelter roster and a citizen pass.
5. **Slice:** sign → offline verify → double-spend caught on reconnect → same QR checks into a shelter Bloom filter. Fake: bank provisioning.
6. **Lever:** crypto plus CRDT, no AI; a probabilistic claim with the FP rate shown.
7. **Baseline:** naive offline sync, plain-list roster.
8. **Metric:** unpaid = 0 and convergence in 10/10, refusals ≤ 6, bank exposure ≤ 650 zł `[verified]`.
9. **Honest miss:** 3.13% false-safe (25.15% at 3000 evacuees in 1 KB); the bank absorbs 650 zł.
10. **Validation:** ask the Kogito VC "who would be the issuer?"; ask a gmina or shelter mentor what the roster would replace.
11. **Demo:** airplane mode; Shop A and Shop B accept the same voucher → reconnect → "unpaid 1 → 0"; roster shows "maybe checked in".
12. **Kill:** the VC or mentors see no issuer and no public buyer for the roster.
13. **Jury:** innovation (Bloom-OR CRDT), resilience, UX; weak on practicality unless SafeRoster leads.

## Recommendations for our team
1. **Lead with LifeClock Pro unless Sat 14:30 interviews say otherwise.** It has the lowest risk, the best existing before/after chart, and the most defensible value story. Make the multi-tablet CRDT visible. Treat TarczaPass as SafeRoster-first, because the Mastercard offline-card rollout weakens TarczaPay.
2. **Fix [`prep/brief.md`](../brief.md) claims today:** director liability (2028), Iberia deaths (attributed to no cause), peak-shaving (unsourced), the §42 and 0.5 s / 15 s figures (verify). Add the Wrocław and NIK facts.
3. **No LLM in the decision path.** If an LLM appears at all, keep it to a labelled optional feature.
4. **Add the PASS/FAIL chip and baseline lane to the chosen demo** (<60 min). Show the honest-miss row on screen and say "synthetic" everywhere.
5. **Run the interview script at 14:30 and the checkpoint.** Aim for 3 passing interviews and 1 commitment. Put "N interviews, 1 quote, 1 commitment, 1 backtest number" on the pitch slide.
6. **Log any dataset used in [`submission/data-ledger.md`](../../submission/data-ledger.md).** Keep the fixtures labelled synthetic.
