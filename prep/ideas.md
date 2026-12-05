# Ideas

Shortlist of candidate & unified hybrid ideas before locking MVP scope and priority hierarchy with the full team. Scored against official Software judging weights in [event.md](event.md#judging): Innovation **30%**, Resilience **20%**, Practicality **20%**, Design/UX **20%**, Completeness/Sync **10%**, plus VC / peacetime ROI potential.

Agent research swarm (input only, not decisions): [research/README.md](research/README.md).
CER law, prior art, offline data, and pitch notes (desk research): [research/07-cer-prior-art-and-pitch-notes.md](research/07-cer-prior-art-and-pitch-notes.md).

## Current status

> **FINAL TEAM DECISION LOCKED (2026-12-05, late evening).** We build only the **B2B2B Offline Flood Engine SDK**: an on-device flood-field forecast plus a flood-aware 3-zone A\* router, sold to navigation, TMS and fleet-telematics platforms (B2), which embed it for logistics, courier and field-service fleets (B3). It is demoed as a 100% offline map sandbox. The decision overrides the judge's `Handoff` recommendation below. Owner of the decision: [brief.md#decisions](brief.md#decisions); stack: [methods.md](methods.md#locked-architecture); build target: `solution/` only.
>
> **Why this is not the failed `floodroute` / `floodmap` again:**
>
> - `floodroute` failed because (1) the gauge rule only switched static ISOK zones on or off, so it inherited ISOK's 9.1 % precision and 45/80 needless cut-offs, and (2) its only leak-free input, the 14.09 daily mean, was below warning ([floodroute.md](research/idea-tests/floodroute.md), [review](research/idea-tests/floodroute-review.md)). The SDK changes both: terrain (Copernicus DEM → relative elevation + hydraulic spill level) decides *where* water goes for a given stage, a damped stage trend that includes the data age decides *when*, and ISOK only raises risk (CAUTION penalty), so it can never cut a route off on its own.
> - `floodmap` failed as a product because SAR misses 78 % of urban flooding and GFM/EMS already exist ([floodmap.md](research/idea-tests/floodmap.md)). We do not sell a map; Sentinel-1 GFM enters only as an optional, one-sided observation (it may raise risk, never lower it) and as permanent-water / SAR-blind masks.
> - Whether this works is decided by the pre-registered, cross-validated backtest (Nysa ↔ Krapkowice) in `solution/docs/data.md`, not by this banner. Until it runs, the card below stays `hypothesis`.
>
> **Rejected for good:** Handoff/Pokwitowanie, Pieczęć, LifeClock (all variants), TarczaPass, PulseGrid, AegisDispatch, any B2C alert app, crisis-HQ panel, CER/hospital reports, shelter maps, citizen reports, anti-disinformation, QR/CRDT/Ed25519 and blockchain. Reasons: [archive](archive/README.md).

## Claim tagging

Tag every substantive claim in candidate evaluations and backtests:

- `[verified in code/data]` — directly measured by a script, backtest (`mise run backtest`), or live run
- `[confirmed in source]` — backed by a primary source or link (dated)
- `[hypothesis]` — unverified assumption requiring a Go/No-Go falsification test

## Falsification standard (candidate card template)

Before promoting any candidate from `hypothesis` to `go`, fill every field below, following the stages and verdict rubric in [validation.md](validation.md):

```markdown
### <Idea name>

- **Track:** Software / Hardware / ...
- **Verdict:** `hypothesis` | `go` | `go with changes` | `no-go`
- **User / Payer & concrete decision:** who pays/uses it and what exact decision changes
- **Core tech / data:** key datasets, protocols, models, and offline/latency constraints
- **Empirical evidence / Backtest (hard numbers):** baseline vs candidate metrics, command, sample size `n` (`[verified in code/data]`)
- **Edge cases / Honest misses:** concrete cases where the method fails or loses to a simpler baseline
- **Prior art / substitutes:** existing open-source tools, commercial products, or manual workflows it must beat
- **1 fast falsification test (Go/No-Go):** single concrete check (< 60 min) with a numeric pass/fail threshold
```

## Scoring

| Idea | Track | Innovation (30%) | Resilience (20%) | Practicality (20%) | Design/UX (20%) | Completeness (10%) | Weighted (/5) | VC / Peacetime ROI | 22h Risk |
|---|---|---|---|---|---|---|---|---|---|
| 1. PulseGrid (Unified: Survival + Dispatch + A* + CRDT/QR) | Software | 5 | 5 | 5 | 4.5 | 4.5 | **4.85** | Very High (NIS2/CER + OLiOC) | Medium-High |
| 2. LifeClock Pro + Convoy Link (80% Survival / 20% Routing) | Software | 5 | 4.5 | 5 | 5 | 5 | **4.90** | **Highest** (Hospitals/DC + energy ROI) | **Low** |
| 3. LifeClock (Pure Facility Survival Twin) | Software | 4.5 | 4.5 | 5 | 5 | 5 | **4.75** | Highest (NIS2 drills + peak-shaving) | Low |
| 4. AegisDispatch (Pure Dispatch + Anti-Disinfo + A*) | Software | 5 | 5 | 4.5 | 4.5 | 4.5 | **4.75** | High (PCZK / utilities / OLiOC) | Medium-High |
| 5. TriageMesh (Dual-Use START Triage + Hospital Routing) | Software | 4.5 | 4.5 | 5 | 5 | 4.5 | **4.70** | High (DefenseTech / PRM) | Medium |
| 6. RelayShield (Offline Continuity SDK / Protocol Layer) | Software | 4.5 | 5 | 3.5 | 3.5 | 4.5 | **4.25** | Medium (harder 5-min visual pitch) | Medium |
| 7. TarczaPass (TarczaPay + SafeRoster — proponowany przez: Jakub Polak) | Software | 5 | 5 | 5 | 5 | 5 | **5.00** | Very High (Fintech/Retail + OLiOC) | **Low** |

## Candidate cards

Filled from the demos in `examples/demo-starter/` per [validation.md](validation.md). "Author" = the author's own backtest (`mise run backtest`); "Red-team" = the blind, pre-registered set from a different model, run with `uv run --locked python -m demo_api.analyses.<slug>.backtest --suite redteam`. All cases are synthetic and deterministic, not field data (`[verified in code/data]`, 2026-12-05). Verdicts are **proposed** by the red-team and await team sign-off.

### TarczaPass (#7)

- **Track:** Software
- **Verdict:** `go with changes` (proposed): TarczaPay passes; SafeRoster fails the safety gate.
- **User / Payer & concrete decision:** see [Backlog #7](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** RFC 8032 Ed25519 vouchers (86 B), CRDT stock and receipts, SHA-256 Bloom-filter roster; stdlib only.
- **Empirical evidence:** Red-team `n=13` (pre-reg `04037b8`, results `51524a5`): double spends caught 13/13 (baseline 13/13); merchants unpaid **0** vs 19; sync **1260 B** vs 9451 B. Author set `n=10`: merchants unpaid 0 vs 16.
- **Edge cases / Honest misses:** false "safe" roster answers **13845/104039 (13.3%)** vs 0 for an exact tag list, with 2 cases giving a definite wrong "safe" message; the bank absorbs 950 zł of double-spend exposure; 8 vs 2 legitimate sales refused by per-till floor limits.
- **Prior art / substitutes:** not yet checked (offline card fallback, cash, paper vouchers).
- **1 fast falsification test:** use the Bloom filter only as a prefilter and require an exact synced record before "safe"; pass = 0 false "safe" on the red-team set.

### LifeClock Pro + Convoy Link (#2)

- **Track:** Software
- **Verdict:** `go with changes` (proposed): all 3 headline gates pass; both safety gates fail.
- **User / Payer & concrete decision:** see [Backlog #2](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** non-linear datasheet fuel curve, exhaustive load-shedding solver (Group 2 locked), PN-Counter and priority fuel CRDT, 43 B packet.
- **Empirical evidence:** Red-team `n=16` (pre-reg `0822a45`, results `684221e`): TTZ MAE **18.4 vs 34.6 min**; non-critical utility kept **60.2% vs 20.0%**; Group 2 fuel served in full **10/11 vs 4/11**. Author set `n=12`: MAE 9.8 vs 14.9 min.
- **Edge cases / Honest misses:** plans reaching the convoy **12/15 vs 15/15** (shed-all baseline); unsafe TTZ over-forecasts 5/16 vs 4/16. Root cause: trusts the vendor datasheet with no wear derating (+8–30% burn on worn gensets).
- **Prior art / substitutes:** BMS/EMS vendor tools and manual shedding SOPs not yet checked. CER risk assessments are done in Excel by consultancies (RCB template), and CER fines are only 15–150k zł, so compliance is not a reason to buy; sell the shedding decision to the technical director ([07 §1](research/07-cer-prior-art-and-pitch-notes.md#1-cer-law-a-real-hook-but-not-a-reason-to-buy)).
- **1 fast falsification test:** add a default +15–20% burn derating and online burn calibration; pass = survivable plans ≥ 15/15 while keeping MAE ratio ≤ 0.65.

### PulseGrid (#1)

- **Track:** Software
- **Verdict:** `no-go` (proposed): fails the convoy safety gate and both of its own headline gates.
- **User / Payer & concrete decision:** see [Backlog #1](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** Willans fuel model, greedy shedding, the same trust-engine family as AegisDispatch, A\* on a hand-placed Powiśle graph (not an OSM extract), bit-packed CRDT ops.
- **Empirical evidence:** Red-team `n=14` (pre-reg `e69b28b`, results `1e965f7`): hospitals survive to the convoy **9/14 vs 5/14**; sync 64 B vs 1051 B; block precision 0.70 vs 0.70 (gate +0.10 failed); non-critical kW kept 64.6 vs 90.0.
- **Edge cases / Honest misses:** convoy into a blocked road **3/14 vs 2/14**, including a real closure reported by 3 independent witnesses that the baseline avoided. The survival gain comes from deeper shedding (20 kW kept), which is a real clinical cost.
- **Prior art / substitutes:** same routing rivals as AegisDispatch (BlackoutNav, ARIADNE, [07 §2](research/07-cer-prior-art-and-pitch-notes.md#2-rivals-and-prior-art)); facility side as LifeClock.
- **1 fast falsification test:** the same trust-engine fix as AegisDispatch, then rerun; pass = convoy-into-block ≤ baseline with survival ≥ 9/14.

### AegisDispatch (#4)

- **Track:** Software
- **Verdict:** `no-go` (proposed): the headline "filtering makes dispatch safer" fails.
- **User / Payer & concrete decision:** see [Backlog #4](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** spatio-temporal trust scoring, A\* on a bounded OSM-derived Powiśle graph, 7 B QR courier packet.
- **Empirical evidence:** Red-team `n=17` (pre-reg `41c12a7`, results `1e34b32`): false closures **2 vs 6** (pass); unnecessary no-route 0 vs 2. Author set `n=11`: false closures 2 vs 5.
- **Edge cases / Honest misses:** **unsafe routes 6 vs 0** (ambulance through a truly flooded road). Real witnesses are dropped when they arrive slowly, all at once, with clock skew, with GPS jitter, or out of order; the method still falls for slow sock-puppets and a spoofed field flag. Safe routes 10 vs 14; exact-match 9/17.
- **Prior art / substitutes:** 112/CPR dispatch practice and Waze-style crowd reports not yet checked. Existing crisis-routing tools such as BlackoutNav (offline flood routing, Kłodzko) and ARIADNE (rescue-request ranking with simulated residents) cover routing but not working report verification ([07 §2](research/07-cer-prior-art-and-pitch-notes.md#2-rivals-and-prior-art)).
- **1 fast falsification test:** add a routing state of "unverified, avoid if possible" instead of "open", plus a sliding window; pass = unsafe routes ≤ baseline (0) with false closures ≤ 3.

### Current status (2026-12-05 21:00)

**Superseded by the [locked decision](#current-status); kept as history.** Input: five kill-tests and an independent judge ([idea-tests/README.md](research/idea-tests/README.md), [00-judge.md](research/idea-tests/00-judge.md)), plus a newly scoped `solution/` implementation proposal: **[Offline Flood Prediction & CER Exposure](#offline-flood-prediction--cer-exposure-proposed-solution-idea)** ([full spec](archive/flood-prediction-proposal.md)). All backtest data is synthetic (`[verified in code/data]`, judge re-ran every backtest). Scores are the judge's, not approved claims.

| Rank | Idea | Judge verdict | Score |
|---|---|---|---|
| 1 | [Handoff / Pokwitowanie](#handoff-pokwitowanie-offline-signed-receipt-for-incident-reports) | go with changes | 59 |
| 2 | [Pieczęć](#pieczęć-offline-verifiable-official-bulletins-and-a-rumour-loop) | no-go as product; plan B / module | 64 |
| 3 | [LifeClock Drill](#lifeclock-drill-blackout-drill--fuel-request-handoff) | no-go standalone; scenario inside handoff | 56 |
| 4 | [Puk-Puk](#puk-puk-absence-alerts-for-people-living-alone-in-a-block) | no-go | 60 |
| 5 | [Reach-Check](#reach-check-who-never-received-the-warning) | no-go | 52 |
| – | [Flood evacuation MVP](archive/mvp-proposal.md) (team proposal) | not tested directly; related real-data tests [floodroute](research/idea-tests/floodroute.md) and [floodmap](research/idea-tests/floodmap.md) are no-go | – |

The judge ranks by value, so scores are not monotonic with rank.

### Offline Flood Prediction & CER Exposure (Proposed solution idea)

> Superseded: the CER exposure, field-data QR/Ed25519 and A4 report parts are dropped; the prediction core lives on in the locked SDK ([current status](#current-status)).

- **Track:** Software (Cyfrowa Tarcza — offline crisis prediction, data assimilation & critical-infrastructure continuity)
- **Verdict:** `hypothesis` (proposed `solution/` implementation spec from `/grill-me`, 2026-12-05; awaiting team sign-off and first real-data hindcast). **Full implementation spec for agents:** [flood-prediction-proposal.md](archive/flood-prediction-proposal.md).
- **User / Payer & concrete decision:**
  - **Users:** Municipal/county crisis HQ (`PCZK`/`gmina`), duty hydrologist, and critical-entity (`CER`) resilience officer (100% focused on offline prediction — explicitly no B2C citizen evacuation app in MVP).
  - **Decision:** Which areas and critical assets (`hospital`, `substation`, `waterworks`, `bridge`) face direct or cascading inundation at `T+6h / +12h / +24h` (with explicit `P10/P50/P90` uncertainty and `UNCERTAIN` abstain state) when GSM/telemetry fails, and how incoming field observations shift the flood line.
  - **Payer:** Gminas/powiats under `OLiOC` (`33.9 mld zł`, 2025–2026 `[confirmed in source]`) and critical entities under Polish `CER` Act (`Dz.U. 2026 poz. 815`, Art. 6zt / Art. 12(2) inter-sector dependency risk assessment `[confirmed in source]`, buyer willingness `[hypothesis]`).
- **Core tech / data:**
  - Universal geography-agnostic engine + pre-bundled **Offline Region Packs (`< 5 MB`)**: `nysa-2024` (scientific hindcast against real `Copernicus EMSR756`) + `warszawa-powisle` (portability proof without hardcoding).
  - 4-layer deterministic hybrid model (`< 20 ms` in browser): `HAND` terrain grid + `ISOK` zones + historical `EMSR756` calibration residual + damped wave propagation (`P10/P50/P90`) + offline `Ed25519`-signed field data assimilation (`<= 150 B` Base45 QR + `G-Set CRDT` + physical `Plausibility Gate` + Conflict Audit Diff) + `CER` dependency cascade & A4 `@media print` report.
  - No blockchain/consensus; minimal `Ed25519` signatures with bundled root public key + short `TTL`/`seq` (per [blockchain.md](research/idea-tests/blockchain.md)).
  - Stack: Python (`data_pipeline/`, reference `engine/`, `pytest` hindcast, lightweight FastAPI `relay/`) + React/Vite PWA (`web/` with 1:1 TS engine port verified by `golden_vectors.json`, tileless offline Leaflet + Canvas overlay, `IndexedDB`, `WebCrypto Ed25519`, `ZXing-WASM`/`jsQR`).
- **Empirical evidence / Backtest:** Not yet run (`[hypothesis]`). Pre-registered hindcast plan (`nysa-2024` against `Copernicus EMSR756`, baselines `B0` EMS 17–19h satellite lag, `B1` static `ISOK Q1%`, `B2` naive linear LWW without `HAND`/anomaly gate) documented in [flood-prediction-proposal.md#5-plan-falsyfikacji-i-backtest-hindcast-2024](archive/flood-prediction-proposal.md#5-plan-falsyfikacji-i-backtest-hindcast-2024).
- **Edge cases / Honest misses (expected):** `HAND` is quasi-static (not full 2D CFD for narrow culverts/sewer backflow); prolonged lack of fresh readings widens `P10–P90` into `UNCERTAIN`; compromised `Ed25519` key stays valid offline until `REVOKE` arrives; regions without historical `EMSR` lack satellite residual calibration (`has_satellite_calibration = false`).
- **Prior art / substitutes:** Cloud flood-forecasting startups (`FloodMapp`, `Previsico`, `ICEYE`/`SENSORBITE`) require internet/cloud; offline crisis maps (`BlackoutNav`, `GdzieSięUkryć.pl`) lack time-evolving `HAND+ISOK` uncertainty forecasting, signed offline field assimilation with conflict resolution, and `CER` dependency cascades ([07 §2](research/07-cer-prior-art-and-pitch-notes.md#2-rivals-and-prior-art)).
- **1 fast falsification test (Go/No-Go):** Build `nysa-2024` pack from real keyless `DEM` + `ISOK` + `EMSR756` + `IMGW` data and run `solution/engine/backtest.py`. **Pass:** higher `CSI/F1` than `B1`/`B2` across wave regimes, `Lead Time >= 12h` vs `B0`, `CER P90 Recall >= 0.90`, `0` forged `Ed25519` accepts, `0` corrupted forecasts on injected `+400 cm` sensor anomaly, `100/100` CRDT convergence, `QR <= 150 B`, browser compute `< 50 ms`.

**Recommendation (judge, pending team decision):** build Handoff as "Pokwitowanie": an offline signed receipt for incident reports in the gmina → powiat → voivodeship chain, with a pending/overdue status that survives reload, ack by QR or courier, and merge after reconnect. It needs a forward-to obligation ("received, not passed on", the NIK pattern); without it, it is a to-do list. Choose Pieczęć instead if any one holds: no "chain broken at link X" screen that differs from a spreadsheet by ~21:00; someone finds a sourced Polish forged official bulletin; mentors or jury explicitly reward disinformation resilience over continuity of command. Conditions before the Sunday freeze and the full list: [00-judge.md](research/idea-tests/00-judge.md#rekomendacja-budujemy-pokwitowanie-handoff).


### Divergent swarm top 3 (2026-12-05)

Three new ideas picked from the [divergent swarm](research/divergent/README.md). The swarm had 24 merged ideas plus 7 from g6, which were scored afterwards. The picks were judged on the judging weights, on whether they can be built in 24 h, and on how much they reuse our existing RFC 8032 Ed25519 code (`analyses/tarczapass/crypto.py`), CRDT and codec code (`analyses/lifeclock/crdt.py`, `codec.py`) and survival clock (`lifeclock/survival.py`). Rubric scores (06 §4, ×20, ±3 is noise) come from the synthesis. g6 and g4 were scored by this review. All three were revised after the red team (C 3 for any idea with no code, P lowered for any idea with no real user in the loop). **Update 2026-12-05:** all three were later kill-tested (see each card's Verdict and Backtest field); the claims in the other fields below remain `[hypothesis]` unless tagged. Prior-art checks used 1–4 web searches per idea (2026-12-05), so "nothing found" does not mean "does not exist".

**Red team reconciliation** ([98-divergent-redteam.md](research/divergent/98-divergent-redteam.md), final version of about 18:40 on 2026-12-05, run on a different model; it replaced a draft from 18:26 and reached the same conclusions). Applied:

- PowerCard is replaced by Puk-Puk (see that card).
- Glass Drop is treated as Pieczęć's transport layer, not a product of its own.
- The scores were lowered as listed above. That gives Hours of Safety 74 and Alert Lens 70.
- The red team's prior art is added to the cards.

Rebutted:

- **"The synthesis missed Pieczęć":** g4 and g6 were not inputs to the synthesis, so it could not have included them.
- **"Reach-Check targets a system about to be replaced":** Cell Broadcast is planned for H2 2027. That raises the value of measuring reach; it does not remove it.
- **g6/g4 self-scores of 5 (Pieczęć T 5, Puk-Puk P 5):** rejected, because there is no code.
- **NIK D/25/507 "supports two opposite products":** our URL check opened the PDF. The "up to 8 h" finding is about RCB learning when an alert was *sent*, for two campaigns. It is not evidence that residents were not reached, so Reach-Check cites it only for that narrow claim. The final red team agrees that neither reading concerns residents who did not hear the alert. It could not decode the PDF. The red team pointed out that an earlier `mvp-proposal.md` cited the same audit for a separate claim, that news of the Stronie Śląskie dam breach never reached RCB. **Resolved (2026-12-05):** the voivode statement (p. 3) confirms it, as quoted in [handoff.md](research/idea-tests/handoff.md#c-evidence-and-usefulness) and checked by the [judge](research/idea-tests/00-judge.md) (`[confirmed in source]`). The current `mvp-proposal.md` no longer makes this claim.

**Evidence URL check (2026-12-05).** All 8 URLs the cards rely on were reachable:

- **Supports:** NIK D/25/507, Ara/CIS, OEPB, SINTEF and RMF24.
- **Partly supports:** Interia, interpelacja 17319 and URCS. The wording below is narrowed to what those pages actually say.

### Pieczęć: offline-verifiable official bulletins and a rumour loop

- **Track:** Software (track 3: verifying threats)
- **Verdict:** `no-go` as a product, usable as a 4–6 h module and plan B (judge, 2026-12-05, score 64/100; [report](research/idea-tests/pieczec.md), [judge](research/idea-tests/00-judge.md)). Pre-test rubric score 77 (I 3.5 / T 4.5 / P 3.5 / D 4.5 / C 3). This is the strongest convergence signal across all generators: g6 #1 and g4 #3 proposed it independently. Glass Drop (synthesis P) is its transport layer, and the red team ranks this pair #1.
- **User / Payer & concrete decision:**
  - **Resident in a flooded or blacked-out gmina:** decides whether to act on a message ("flood banks will be blown at 22:00") or ignore it.
  - **Gmina crisis team:** decides which rumour to rebut first.
  - **Payer:** the gmina under the civil-protection law (OLiOC), which is the same buyer as [Backlog #4](#backlog). This is `[hypothesis]`.
  - **Problem evidence:** during the 2024 flood, a man in uniform told residents in several places that there was a plan to blow up a flood bank. ABW detained him ([Interia](https://wydarzenia.interia.pl/kraj/news-udawal-zolnierza-i-mowil-o-wysadzaniu-walow-zostal-zatrzyman,nId,7818927)). The article does not name the town, so do not say "Nysa" without another source. Separately, 59.6% of Spaniards said official information during the 2025 Iberian blackout was insufficient ([Ara/CIS](https://en.ara.cat/politics/cis-verdict-the-blackout-60-of-spaniards-believe-official-information-was-insufficient_1_5366777.html)). Both are `[confirmed in source]`, checked 2026-12-05.
- **Core tech / data:**
  - The issuer's Ed25519 public key is pinned while the phone is online.
  - Each bulletin is about 200 B: issuer id, sequence number, expiry, text and a 64 B signature. It is shown as a static QR and a printable A4 poster.
  - The phone verifies offline. Rumour reports go into a CRDT set and are clustered at HQ.
  - HQ answers with a signed `FALSE` verdict that relays phone to phone.
  - Reuse: Ed25519, QR codec and CRDT already exist. Phone-side Ed25519 verification in the browser is not built yet. This is `[hypothesis]`.
- **Empirical evidence / Backtest:** `[verified in code/data]`, synthetic cases, judge reproduced it. Command: `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.pieczec.backtest` (or `mise run backtest`).
  - False accepts of tampered, forged or replayed bulletins: B0 (trust the format) **24**; B1 (verify, abstain when unsure) 0 accepted and 17 unresolved; Pieczęć **6** accepted and 5 unresolved, in blackout 2 vs 10 for B0 (T1 fail: 2 vs B1 0; T1b phone-only 6 vs 0; T3 blackout unresolved 5/17 = 29% > 25%).
  - Pass: 0 false rejects of authentic bulletins (T2); 280 chars plus certificate fit QR v17 (T4); rumour pairwise F1 0.64 vs 0.04 for exact wording (T5); G-Set merge converged 200/200 (T6).
  - Why no-go: the gate against the abstaining baseline B1 is harsh (the judge notes people realistically fall back to B0), but there is no documented forged municipal bulletin, a stolen key verifies until a revoke arrives, and a superseded genuine bulletin passes replay checks. The real attack vectors are a fake soldier in person and SMS.
  - Evidence caveats (judge): the USENIX 2023 study is qualitative (n = 17) and its wording was overstated; arXiv 2607.08383 is confirmed with nuance.
  - **Originally planned design (kept for reference):**
  - **Where:** a sibling `analyses/pieczec/backtest.py` that reuses `tarczapass/crypto.py`, with author cases plus a blind `redteam_cases.py`.
  - **Dataset:** a synthetic bulletin corpus with `n ≥ 12` cases:
    - genuine bulletins;
    - one-character edits;
    - a forged issuer key;
    - a replayed old bulletin;
    - an expired bulletin;
    - a truncated or partially scanned QR;
    - a rotated key;
    - rumour reports with paraphrases, typos and mixed Polish and Ukrainian, with ground-truth cluster labels assigned by construction.
  - **Baseline:** today's practice. A resident trusts a message that names an official source in the expected format. HQ reads rumour reports in arrival order without clustering.
  - **Candidate:** signature, sequence and expiry checks, plus rumour clustering by normalised keywords and location.
  - **Metrics:**
    - false "verified" on tampered, forged or replayed input. This is the safety gate: 0, and no worse than the baseline;
    - false "tampered" on genuine input;
    - rumour clustering pairwise F1 against ground truth;
    - bytes per bulletin;
    - time to verdict.
  - **Known limit:** the crypto gate passes by construction, so the real test is the rumour loop and the scan UX.
- **Edge cases / Honest misses (expected):**
  - Key distribution and revocation. A phone with no pinned key can only say "unknown".
  - A genuine bulletin can still carry a wrong fact.
  - Clustering rumours across languages.
  - Poster QR readability in low light.
  - Red-team kill question: can we answer "how are keys distributed, rotated and revoked?" in 20 s? Pinned key + sequence + expiry are mandatory, otherwise a forged-poster demo becomes a stage failure.
- **Prior art / substitutes** (checked 2026-12-05):
  - [IETF draft-sharma-oepb-00](https://datatracker.ietf.org/doc/html/draft-sharma-oepb-00) and draft-koga-warn-00 are signed-alert drafts that nobody deploys.
  - [EchoSign](https://github.com/TruVortex/echosign) is a hackathon project that signs emergency codes with Ed25519 and sends them over audio, not QR.
  - [arXiv 2607.08383](https://arxiv.org/abs/2607.08383) is an offline Ed25519 QR proof of concept outside emergencies.
  - Animated-QR transport already exists, so it is not part of the novelty: [txqr](https://github.com/divan/txqr), Blockchain Commons animated QR (UR / Luby transform) and blastQR, plus meow-decoder (named by the red team, not opened).
  - The red team also names offline digital-signature verifiers (Scrutineer, IDeTRUST); they were not opened.
  - Rumour tracking is manual, using the [CDAC "Rumour has it" guide](https://library.alnap.org/system/files/content/resource/files/main/cdac-rumour-has-it-guide.pdf), Internews and FEMA Rumor Control, all of it online.
  - **Verdict:** partially covered. The offline rumour loop with signed rebuttals looks open.
- **1 fast falsification test:** run 10 genuine and 10 tampered bulletins as QR codes from a laptop screen and from a printout. Scan them with 2 phones (Android Chrome and iOS Safari) in airplane mode in a static PWA page using in-browser Ed25519. **Pass:** 20/20 classified correctly on both phones, median scan-to-verdict ≤ 3 s at 50 cm. **Fail:** drop the poster channel or the idea.

### Reach-Check: who never received the warning

- **Track:** Software (track 3, with track 1 offline coordination)
- **Verdict:** `no-go` (judge, 2026-12-05, score 52/100; [report](research/idea-tests/reachcheck.md), [judge](research/idea-tests/00-judge.md)). Pre-test rubric score 73 (I 3.5 / T 4 / P 3.5 / D 4 / C 3). g1 and g3 proposed it independently. Its main advantage is the highest reuse of the existing stack.
- **User / Payer & concrete decision:**
  - **Users:** the sołtys (village head) or a block volunteer, and the gmina crisis team.
  - **Decision:** which streets or addresses to visit door to door now, because the alert or siren never reached them.
  - **Payer:** the gmina or powiat crisis-management budget. This is `[hypothesis]`.
  - **Problem evidence:** NIK audit D/25/507 on the 2024 flood ([PDF](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf)), which says that for two alert campaigns the send time was known only from the end-of-campaign report, "nawet po 8 godzinach" (up to 8 hours later). Also [RMF24](https://www.rmf24.pl/polska/news-problem-z-alertami-rcb-osoby-z-niepelnosprawnoscia-wyliczaja-przeszkody-i-zawilosci,nIdn,1022758) on RCB alert barriers for people with disabilities. Both are `[confirmed in source]`, checked 2026-12-05.
- **Core tech / data:**
  - The alert campaign is cached on the device.
  - Residents tap "heard / not heard". The sołtys ticks off streets.
  - Every observation goes into a CRDT per address, with an explicit "not visited" state.
  - Sync is over QR or reconnect, and produces a gap map, a time-to-reach curve and a printable never-reached list.
  - Reuse: this is roughly the whole existing fallback layer (Ed25519, QR codec, CRDT, PWA). The never-reached list and the map are new. This is `[hypothesis]`.
- **Empirical evidence / Backtest:** `[verified in code/data]`, 40 synthetic villages, judge reproduced it. Command: `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.reachcheck.backtest` (or `mise run backtest`).
  - Households still unwarned at the deadline (1470 total): sołtys memory 1051, online form 1042, **Reach-Check 1046**, oracle 669. Gain over sołtys memory 0.5% (4.3% at a 30% tap rate); the card's own decision test (≥ 20% fewer) fails. Offline adds almost nothing over an online form.
  - The G-Set merge is correct: 0 lost acknowledgements of 16,220 over 200 random schedules, versus 4,979 lost with last-write-wins paper sheets. But the baseline problem is not the merge.
  - 28 false "reached" addresses in the candidate; in `partition_120` relayed taps leaning "heard" made it worse (16 vs 13).
  - Evidence caveats (judge): RAND RRA2451-1 claim about older and rural residents is unverified (PDF unreadable); the ~1% Warntag figure is a search snippet only.
  - **Originally planned design (kept for reference):**
  - **Where:** a sibling `analyses/reachcheck/backtest.py` that reuses `lifeclock/crdt.py` and `codec.py`.
  - **Dataset:** synthetic villages of S streets × H addresses with ground-truth reach. Cases (`n ≥ 12`):
    - typical;
    - partition: the sołtys is offline 10–120 min;
    - two volunteers with overlapping streets;
    - duplicate and contradictory check-ins;
    - clock skew;
    - late arrivals;
    - streets nobody visited.
  - **Baseline:** today's practice, either a paper tally per street merged by last write wins, or an online "did you hear it" form that only counts submitted responses.
  - **Candidate:** a per-address CRDT merge plus the never-reached rule.
  - **Metrics:**
    - lost acknowledgements after merge (0);
    - false "reached" addresses. This is the safety gate: no worse than the baseline;
    - never-reached recall and precision against ground truth;
    - sync bytes per street.
- **Edge cases / Honest misses (expected):**
  - With thin data from a handful of phones, the map can look empty.
  - "Did not hear" is self-reported, and a missing answer is not the same as not reached.
  - The candidate loses to the baseline when only one volunteer is online the whole time.
  - The demo is circular, as the red team says: "14 addresses never heard" comes from synthetic data we inject. The pitch must label it as synthetic.
  - MSWiA's SOiA app (due in December) and Cell Broadcast (H2 2027) will change the alert channel. Pitch this as measuring reach for any channel, not as a fix for SMS.
- **Prior art / substitutes** (checked 2026-12-05):
  - Siren-test surveys run online and on an opt-in basis: [Southern Marin "Did You Hear It"](https://smfd.org/our-district/preparedness/lrad-emergency-sirens), Maui and Kaua'i post-test forms, Berkeley, the RAND study of Wireless Emergency Alerts reach (named by the red team), and the BBK Warntag survey (about 833k responses, quoted in the synthesis).
  - NoiseCapture builds audibility maps.
  - None of them is offline, uses a proxy such as a sołtys, or keeps an explicit never-reached list.
  - **Verdict:** partially covered.
- **1 fast falsification test:** use the existing `lifeclock/crdt.py` in a < 60 min script. Generate 2–3 replicas with 50 check-ins each and 20 overlapping addresses. Merge them in 100 random orders and partitions. **Pass:** 0 lost acknowledgements, an identical never-reached list across all 100 orders, and 0 differences from ground truth. **Fail:** any divergence means the CRDT needs a redesign before scope lock.

### Puk-Puk: absence alerts for people living alone in a block

- **Track:** Software (track 1: offline coordination)
- **Verdict:** `no-go` as the main build (judge, 2026-12-05, score 60/100; [report](research/idea-tests/pukpuk.md), [judge](research/idea-tests/00-judge.md)); could return as a feature. Pre-test rubric score 75 (I 3.5 / T 4 / P 4 / D 4 / C 3), from g6 #5. It replaces PowerCard in the #3 slot. I agree with the red team ([98](research/divergent/98-divergent-redteam.md)) on two counts:
  - **Privacy:** PowerCard's door-readable QR says "this flat has a ventilator or oxygen". That is health data under GDPR Art. 9, readable by anyone on the stairs. It will be the first Q&A question, and encrypting it would break the offline "scan by any volunteer" flow. Puk-Puk's sticker holds only an opaque flat id, and the card a colour.
  - **Build time:** last-seen-wins on one timestamp per flat is a smaller 24 h build than a derated battery clock.
  - **Cost of the switch:** PowerCard's open niche and its reuse of the survival clock. It moves to the [backlog](#divergent-swarm-backlog-2026-12-05). I reject the red team's P 5 because there is no code.
- **User / Payer & concrete decision:**
  - **Users:** stairwell neighbours and a block volunteer or housing-cooperative caretaker during a multi-day blackout.
  - **Decision:** which flats to knock on first. Flats not seen for the longest time, or showing NEED or NO ANSWER, rise to the top.
  - **Payer:** housing cooperatives or the gmina social-help centre (OPS). This is `[hypothesis]`.
  - **Problem evidence:** Ukrainian Red Cross says older people who live alone face the greatest difficulties in blackouts, especially in high-rise blocks ([URCS, 2026-02-07](https://redcross.org.ua/en/news/2026/02/139427/), `[confirmed in source]`, checked 2026-12-05). It does **not** say that neighbours provide the help. Lift entrapment on 2025-04-28 is quoted in g6 but was not checked.
- **Core tech / data:**
  - Opt-in door sticker with a QR that holds an opaque flat id, plus a paper OK / NEED / NO ANSWER card.
  - A neighbour scans it in one tap, offline.
  - Per-flat last-seen and state go into a CRDT. The merge takes the maximum observed time with a hybrid logical clock, so a skewed phone cannot make a flat look recently seen.
  - The block view ranks flats by hours since last seen.
  - Sync is over QR or reconnect.
  - Reuse: `lifeclock/crdt.py`, `codec.py`, the QR courier and the PWA. This is `[hypothesis]`.
- **Empirical evidence / Backtest:** `[verified in code/data]`, synthetic blocks, judge reproduced it. Command: `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.pukpuk.backtest` (or `mise run backtest`).
  - Pre-registered gate against the real workaround (a plain knock round): **FAIL**. 12 h detection lift **+5.9 pp** (1660 vs 1381 flats, 35% vs 29%) where the gate needs +10 pp; overstated sightings 0 (pass); false escalations **+61%** (1450 vs 898). The weaker gate against "local" and "naive" baselines passes (35% vs 28%), but those are not what volunteers do.
  - Merge is correct, 42,502 vs 0 on the safety counter. The failure list has 32 items. One extra volunteer beats the software.
  - Prior-art caveat (judge): HowAreYou (Singapore) is a 2024 Build for Good submission, not a deployed programme; this weakens the "already exists" argument but not the verdict. Ed25519 in browsers is confirmed (Chrome 137, Firefox 129, Safari 17).
  - **Originally planned design (kept for reference):**
  - **Where:** a sibling `analyses/pukpuk/backtest.py`.
  - **Dataset:** synthetic blocks of 20–80 flats, each with a ground-truth time when it needs a visit. Neighbours make rounds, with partitions, phone clock skew of ±30 min, duplicate scans, a stale OK card, and flats nobody visited. `n ≥ 12`.
  - **Baselines:** each phone ranks only its own rounds (no merge), or merge by last write wins on device time.
  - **Candidate:** a CRDT max-merge with a hybrid logical clock, then rank by hours since last seen, with NEED and NO ANSWER first.
  - **Metrics:**
    - flats that needed a visit and were not visited within X h. This is the safety gate: no worse than the baseline;
    - flats shown as more recently seen than ground truth. This is a second safety gate: 0;
    - duplicate visits;
    - sync bytes per round.
- **Edge cases / Honest misses (expected):**
  - An absence of check-ins does not prove distress. A flat might be empty because the family evacuated.
  - Uptake depends on opt-in.
  - Even with no health data, a sticker still signals "someone vulnerable lives here", which is a burglary or targeting risk.
  - On a block with one active neighbour, the merge adds nothing over a paper list.
- **Prior art / substitutes** (checked 2026-12-05):
  - Physical OK/HELP door signs ([Clatsop County](https://dailyastorian.com/2016/09/14/ok-help-signs-offered-for-emergency-response)).
  - Self check-in apps: [I'm OK](https://apps.apple.com/app/id6757763851), and Still OK (online), which the red team named.
  - [Lantern: Power Outage Chat](https://apps.apple.com/app/id6821855530), the closest substitute. The final red team opened it: an offline Bluetooth neighbour app on iOS with check-ins, help requests, signed messages and a "Practice an outage" drill.
  - **Difference:** the absence signal ("no knock in X h → red"), ranked across one block from neighbours' rounds, works on paper with no app on the resident's phone. A self check-in or chat does not do this. If the pitch cannot state this in one sentence, Lantern covers the idea.
  - **Verdict:** partially covered.
- **1 fast falsification test:** a < 60 min script on `lifeclock/crdt.py` with 12 synthetic blocks and 3 neighbour phones each, random partitions and ±30 min clock skew, merged in 100 random orders. **Pass:**
  - 0 divergent merged states;
  - 0 flats shown as more recently seen than ground truth;
  - every flat unseen for more than 12 h ranks in the top 10 in 12/12 blocks.

  **Fail:** the absence ranking is not trustworthy, so no-go.

### Handoff (Pokwitowanie): offline signed receipt for incident reports

- **Track:** Software (track 1: offline coordination)
- **Verdict:** `go with changes` (judge, 2026-12-05, score 59/100, self-score 62; [report](research/idea-tests/handoff.md), [judge](research/idea-tests/00-judge.md)). Build as the headline only with a forward-to obligation; otherwise it is a to-do list. **Pending team decision.**
- **User / Payer & concrete decision:**
  - **Users:** crisis-staff duty officers in the gmina → powiat → voivodeship chain.
  - **Decision:** which sent report has no receipt yet and must be re-sent or phoned now ("overdue" status), and where the chain broke.
  - **Payer:** gmina or powiat crisis-management budget. This is `[hypothesis]`.
  - **Problem evidence:** NIK audit LOP.411.1.1.2025 to the Kłodzko starost: p. 16 "W PCZK nie otrzymano informacji zwrotnej z potwierdzeniem odbioru komunikatu od jakiegokolwiek odbiorcy", p. 24 recommends documenting the handover in an event log or in writing. NIK to the Voivode (LWR): the Lower Silesian Voivode did not tell the RCB director about the Stronie Śląskie dam failure. Also pp. 15–16: the starost told an employee to pass the information to PCZK; it never arrived. `[confirmed in source]`, PDFs opened by the judge 2026-12-05. The exact phrase "niezwłoczne potwierdzenie otrzymania" was not found in that form, so do not quote it.
- **Core tech / data:**
  - Binary handoff and ack records, Ed25519 (RFC 8032, reuses `tarczapass/crypto.py`), Base45 for QR alphanumeric mode. The ack is bound to a 16 B digest of the exact signed report.
  - A G-Set ledger; status (pending / acked / overdue / conflict) is computed from records plus a clock, so "overdue" survives reload.
  - QR size: 55 B text → v8, 175 B → v12, 254 B → v14; signed ack v6. Pure-Python Ed25519 2.5–7 ms per operation.
  - Judge-suggested addition: per-sender hash chain (`prev_hash`, `seq`) to detect hidden or deleted reports; about 1–2 h and 32 B per report, must be re-measured. No blockchain or consensus.
- **Empirical evidence / Backtest:** `[verified in code/data]`, synthetic channel simulator, n = 36 cases and 1,040 reports (3 channels × 12 variants), judge reproduced every table. Command: `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.handoff.backtest` (or `mise run backtest`).
  - Against the strongest baseline, a diligent paper log (B2-diligent): silent losses 0 vs 0, false "delivered" **13 → 0**, mean detection delay 7.2 → 2.5 min, reconcile operator-minutes **414 → 231 (−44%)**. Against send-and-forget (B1): silent losses 14 → 0, delay 93.7 → 2.5 min. 109 lost reports in all cases.
  - Merge convergence 40/40 random partition schedules including replays; the same sender and sequence with different content is flagged `conflict`.
- **Edge cases / Honest misses:**
  - In benign cases (n = 18) the safety advantage over a diligent paper log is **0**; all 13 false "delivered" the candidate avoids come from forgeries the author injected.
  - The op-minute saving comes mainly from merging receiver logs on reconnect, and the paper baseline phones about every item (3 min per call, a hypothesis). Any digital synchronised log would get the same effect; the "digital log without signatures, with sync" baseline is **missing**.
  - Detection delay was worse in 1/36 cases; loss rates and call time are hypotheses; a lost ack stays "overdue" (11 vs 12); acks die with a lost receiver device.
  - Forward obligations are not modelled yet, so the NIK "received but not passed on" pattern is detected by neither side (0 vs 0).
  - Shared risks: QR scanning on iOS (`BarcodeDetector` disabled) and Safari storage eviction; test on a real iPhone early.
- **Prior art / substitutes:** paper event logs and verbal or radio acknowledgement; shared spreadsheets after reconnect; the same signed-QR and G-Set core as the other four tested ideas. `[hypothesis]`, not separately searched in this pass.
- **1 fast falsification test (Go/No-Go):**
  - Add the missing baseline (digital log without signatures, with sync) and a receiver that does not forward. **Pass:** the candidate still shows ≥ 50% fewer reconcile minutes or a detected broken link that the unsigned log misses.
  - Demo check: two phones in airplane mode: send, reload (stays "pending"), ack by QR, unforwarded hop turns red at the source, reconnect and merge. **Fail:** fall back to the manually typed short code, or choose Pieczęć (conditions in [Current status](#current-status-2026-12-05-2100)).

### LifeClock Drill: blackout drill + fuel-request handoff

- **Track:** Software (track 1: offline coordination)
- **Verdict:** `no-go` standalone; only as a "fuel request" report type inside Handoff (judge, 2026-12-05, score 56/100, self-score 61; [report](research/idea-tests/lifeclock_drill.md), [judge](research/idea-tests/00-judge.md)).
- **User / Payer & concrete decision:**
  - **Users:** hospital facility staff and the crisis-centre fuel desk.
  - **Decision:** how long a generator has left at the real load (a conservative low bound), and which load to shed so the convoy still reaches the site.
  - **Payer:** hospitals under NIS2/CER obligations (see [LifeClock Pro](#lifeclock-pro--convoy-link-2)). `[hypothesis]`.
  - **Problem evidence:** NIK P/25/057 (15 hospitals, all had reserve power, two without auto-start) and the Río Hortega case (18,000 L stock, 31 h, 2,500 L burnt, 5,000 L delivered the same day). `[confirmed in source]`, checked by the judge 2026-12-05. They support "procedures are weak", not "hospitals run out of fuel", and 18,000 L is stock, not tank capacity.
- **Core tech / data:**
  - Runtime range from a 4-point manufacturer load chart with explicit uncertainty (`[low, point, high]`, decisions use `low`), load shedding via `lifeclock.survival.optimize`.
  - Single-issuer ledger: tablets create pending 16 B requests; only the issuer grants (78 B signed grant) while the pool lasts; sync is a set union. Ed25519 in stdlib Python matches RFC 8032 test vector 1.
- **Empirical evidence / Backtest:** `[verified in code/data]`, synthetic truth with a fixed seed, judge reproduced the tables (Ed25519 timing varies with machine load). Command: `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.lifeclock_drill.backtest` (or `mise run backtest`).
  - **G1 FAIL:** unsafe over-forecasts, range low 14/45 vs nameplate rule 10/45 (passes only in-band, 0/26 vs 4/26, or post hoc at wider bands, 4/45 vs 10/45).
  - **G2 FAIL:** the shedding plan reaches the convoy 29/45 vs 36/45 for "shed all".
  - **G3 PASS:** double-promised grants 0/42 and 0 forged grants accepted, vs 42/42 for a local-counter baseline; 115 promises withdrawn; 2/11 requests from a rogue tablet. This holds by construction (one issuer) and the baseline is a straw man, since real fuel is allocated by one person by phone.
- **Edge cases / Honest misses:**
  - Gates G1–G3 were defined after the first run; post-hoc bands cannot count in the candidate's favour.
  - The truth bands and the planner bands were written by the same author, so nominal and worn regimes sit inside them by construction.
  - No evidence that double-promising fuel happens in practice.
- **Prior art / substitutes:** a nameplate rule of thumb, which the range does not beat at default settings; phone allocation by a single fuel desk. `[hypothesis]`.
- **1 fast falsification test (Go/No-Go):** re-run G1 with the gate fixed in advance and a nameplate-plus-margin baseline. **Pass:** range low is no less safe than the nameplate rule at default settings (≤ 10/45). **Fail** (already observed at 14/45): keep only the signed fuel-request record as a report type in Handoff.
## Backlog

**1. PulseGrid — Unified Compromise A: Survival-Driven Crisis Dispatch** (Software: #2 + #3 + #4 combined)
- **Full spec:** [pulsegrid.md](archive/pulsegrid.md) (3 role PWA, Zero-Hardware Poziom 0/1/2, backtest `n=10` `[verified in code/data]`, podział na 3 osoby, test Go/No-Go)
- **User / Buyer:** Hospitals/critical facilities (`Szpital Solec`) + municipal/utility dispatchers (`PCZK`) under OLiOC / NIS2 / CER budgets (see [data-sources.md](data-sources.md#domain--regulatory-evidence)).
- **Problem:** In blackouts/floods like Nysa 2024 or Iberia 2025, isolated hospitals burn through `8–12h` fuel reserves blindly while blocked roads & false alarms delay fuel convoys.
- **Core tech / data:** Unified [shared resilience layer](methods.md) (60–90B CRDT packets + QR Courier + OLED Stress UI) powering two views: (a) Facility `Time-to-Zero` beacon & load-shedding solver, and (b) HQ Dispatcher receiving verified field alerts, running offline Powiśle A\* routing to prioritize dying hospitals first.
- **Demo story:** 90 s: (1) Hospital drops to `5h` fuel (red beacon); (2) Field spam burst filtered by Trust Engine while real bridge flood cuts road -> A\* reroutes fuel convoy around Powiśle; (3) Offline tablet syncs load-shedding + route via QR (<90B) and CRDT resolves fuel conflict in favor of OIOM.
- **Biggest risk:** Trying to build two full apps in 22h — must keep HQ + Facility as two clean views of one shared state model if chosen.

**2. LifeClock Pro + Convoy Link — Compromise B: 80% Facility Survival / 20% Outage-Aware ETA** (Software: #4 + light #2/#3)
- **Full spec:** [lifeclock-pro.md](archive/lifeclock-pro.md) (Zero-Hardware Poziom 0/1/2, Human-in-the-Loop runbook, backtest `n=12` `[verified in code/data]`, podział na 3 osoby, test Go/No-Go)
- **User / Buyer:** Hospital technical directors (`>= 50` staff facing **2027-04-03** NIS2/KSC BCP deadline with personal director liability), data centers, pharma cold-chain.
- **Peacetime ROI:** Mandatory NIS2/CER blackout drills without cutting live power + daily peak-shaving saving 5–10% on electricity bills.
- **Problem:** Facilities lack an offline, norm-aware (PN-HD 60364-7-710 Group 2) survival optimizer that adapts load-shedding dynamically when external road/convoy disruptions delay fuel resupply.
- **Core tech / data:** [Shared resilience architecture](methods.md) + [Facility Survival & Load-Shedding Solver](methods.md) + lightweight verified road-disruption feed shifting Convoy ETA (no heavy interactive map needed).
- **Demo story:** 90 s: (1) Hospital has `6h 40m` battery/fuel vs `8h` convoy ETA; (2) Verified flood alert pushes Convoy ETA to `11h` -> UI goes critical; (3) Click `[Optimize Survival Plan]` -> solver sheds elevators/HVAC, extends OIOM to `14h 15m`; (4) Two offline tablets (Maszynownia + OIOM) reserve fuel concurrently -> CRDT resolves conflict protecting OIOM.
- **Biggest risk:** Must clearly highlight multi-station offline sync & conflict resolution so it is never seen as a single-user calculator.

**3. LifeClock — Pure Cyfrowy Bliźniak Przetrwania Obiektu Autonomicznego** (Software: #4)
- **User / Buyer:** Same hospital / critical infrastructure B2B buyers as #2.
- **Problem:** Isolated facilities cannot accurately simulate non-linear fuel/battery depletion or coordinate multi-ward power rationing when cloud telemetry and GSM fail.
- **Core tech / data:** [Shared resilience architecture](methods.md) + deep PN-HD 60364-7-710 Group 2 solver + interactive What-If failure simulator + multi-ward CRDT sync.
- **Demo story:** 90 s: Toggle generator failure -> Time-to-Zero drops -> apply solver shedding plan -> merge conflicting offline ward updates via QR/reconnect.
- **Biggest risk:** Slightly narrower crisis-coordination narrative than #2 if Jury expects external field-to-HQ loop.

**4. AegisDispatch — Offline-First Dyspozytornia Kryzysowa i Weryfikacja Zagrożeń** (Software: #2 + #3)
- **User / Buyer:** Municipal crisis HQs (2,477 Polish gminas under `0.3% PKB` OLiOC law), water/power utilities, emergency fleets.
- **Problem:** During blackouts, unverified duplicate/spam citizen reports paralyze dispatchers while failing roads break cloud routing.
- **Core tech / data:** [Shared resilience architecture](methods.md) + [Anti-Disinfo Trust Engine & Offline A\* Router](methods.md) on bounded Warsaw Powiśle/The Tides OSM graph (`<200 KB`).
- **Demo story:** 90 s: Flood of duplicate/bot spam reports filtered by Trust Engine -> confirmed road outage cuts graph edge -> A\* reroutes ambulance to Szpital Solec in `<20 ms` offline -> 74B QR Courier sync.
- **Biggest risk:** Map/graph UI complexity in 22h; crowded category if other teams also build crisis maps.

**5. TriageMesh — Dual-Use Offline START Triage & Hospital Capacity Routing** (Software: Wildcard #2 + #4)
- **User / Buyer:** DefenseTech / NATO medical units, Państwowe Ratownictwo Medyczne (PRM), mass-casualty coordinators (OLiOC casualty-flow mandate).
- **Problem:** In mass blackouts/disasters, ambulances overwhelm the nearest hospital blindly without knowing which SOR still has power, CT, or OIOM capacity.
- **Core tech / data:** [Shared resilience architecture](methods.md) + 3-tap gloved START triage -> 80B QR patient tag + CRDT hospital bed/power ledger + offline routing.
- **Demo story:** 90 s: Paramedic tags Red patient in 3 taps offline -> generates 80B QR wristband -> ambulance routes to powered hospital with open OIOM instead of flooded/blackout SOR.
- **Biggest risk:** Domain-specific medical triage accuracy questions from Jury if not strictly scoped.

**6. RelayShield — Offline Continuity SDK / Protocol Layer** (Software: Wildcard horizontal infra)
- **User / Buyer:** B2B HIS/SCADA/112 software vendors needing quick NIS2 offline resilience compliance.
- **Problem:** Existing critical software stacks assume always-on cloud REST APIs and crash or lose writes during blackouts.
- **Core tech / data:** Drop-in CRDT + 60B delta serializer + QR fallback transport SDK + small reference demo app.
- **Demo story:** 90 s: Wrap a legacy REST workflow with RelayShield -> kill network -> continue operations -> reconnect/QR sync with zero data loss.
- **Biggest risk:** Too abstract for a 5-min hackathon visual pitch unless wrapped inside #1 or #2.

**7. TarczaPass — Offline'owy Paszport Kryzysowy: TarczaPay + SafeRoster** (Software: Fintech/Retail + Zero-PII Evacuation; **Proponowany przez: Jakub Polak**)
- **Full spec:** [tarczapass.md](archive/tarczapass.md) (pełny opis, backtest `n=10` `[verified in code/data]`, podział na 3 osoby, test Go/No-Go)
- **User / Buyer:** Citizens in blackout + retail/pharmacies/fuel stations & banks/BLIK (offline payment continuity) + municipal shelters & PCZK (`33.9 mld zł` OLiOC budget, see [data-sources.md](data-sources.md#domain--regulatory-evidence)).
- **Peacetime ROI:** Instant offline fallback during card-terminal/cloud outages for shops, pharmacies, and gas stations + RODO-safe check-in for shelters and mass events.
- **Empirical evidence / Backtest (`[verified in code/data]`):** `uv run --locked python -m demo_api.analyses.tarczapass.backtest` (`n=10`): `0` unpaid merchants (vs `16` baseline), `0` stock error (vs `11`), sync `984 B` vs `7,411 B` (`96 B` in `blackout_90s`), roster `20,084 B` vs `103,840 B`; honest misses: `0.14%` Bloom FP in `blackout_90s` (`25.15%` if `3000` evacuees crammed into `1 KB`, fixed to `0.27%` with `4 KB`), `50–200 zł` bank exposure on double-spend.
- **Problem:** When blackouts kill card terminals, BLIK, e-Recepta, and GSM, people without paper cash cannot buy water, fuel, or insulin, while panicked families jam 112 trying to locate evacuated relatives without leaking sensitive PII.
- **Core tech / data:** One unified offline-first PWA Citizen Pass ([shared resilience layer](methods.md)): (1) **TarczaPay** — `Web Crypto API` (ECDSA/Ed25519) pre-signed emergency spending/ration/Rx vouchers (~90B QR spend token) verified completely offline by a POS tablet with CRDT stock deduction and deterministic **double-spend conflict detection** on reconnect; (2) **SafeRoster** — the exact same QR pass checks the citizen into a shelter via `SHA-256` hash inserted into a fixed ~1 KB **Bloom Filter** (~1,000 evacuees, zero plaintext PII), where bitwise `OR` acts as a mathematically pure constant-size CRDT synced across shelters via QR/2G so families can verify safety offline.
- **Demo story:** 90 s (Airplane Mode): (1) Citizen buys insulin/fuel in 2 taps via signed QR -> offline POS verifies bank signature instantly and updates local stock; (2) Attacker spends the same offline voucher at Shop B -> reconnect clearing catches exact double-spend conflict and protects honest merchant; (3) Citizen checks into a shelter with the same QR -> 1 KB Bloom Filter syncs via QR -> family confirms offline *"Mama bezpieczna w Szkole nr 4"* with zero PII leak.
- **Biggest risk:** Must explain pre-crisis provisioning clearly in 1 sentence (bank app / mObywatel refreshes the signed emergency limit & public key once daily in the background while online).

*(Note: Pure B2C `MeshAid` neighborhood map was deprioritized as Red Ocean with weak peacetime monetization; its QR Courier mechanism is kept in [methods.md](methods.md).)*

### Divergent swarm backlog (2026-12-05)

These come from the [divergent swarm](research/divergent/README.md). Scores use the 06 §4 rubric ×20, where ±3 is noise. Every line is `[hypothesis]`. None has code yet.

- **Hours of Safety** (U, 78 → 74 after the red team (T 3, C 3), [g5](research/divergent/g5-data-first.md)): tells a household how many hours its home stays warm in a winter blackout, using a forecast and an RC model calibrated from 2 thermometer readings. [SINTEF](https://sintef.no/en/latest-news/2023/for-how-long-can-you-keep-warm-during-a-power-outage) supports the problem. *Why not now:* nothing syncs between devices, which is weak on Completeness and on the "operating during a crisis" framing. The TABULA building parameters are unverified. The concept already exists as research, from RMI and the passive-survivability literature. A single "safe until 03:40" number repeats the optimistic single-number trap that LifeClock fell into, so it would need a range. Build it later as a module on the `survival.py` clock.
- **PowerCard** (D, 74 after the red team; I 4 / T 3.5 / P 3.5 / D 4 / C 3, [g1](research/divergent/g1-problem-first.md)): a QR on the door of homes with oxygen or ventilators, so a volunteer's street list sorts by battery hours left, using the `survival.py` clock. A full card was drafted and then swapped for Puk-Puk. Prior art: the [HHS emPOWER](https://empowerprogram.hhs.gov/about.html) registry and map, and the Austin Energy, AARP and Larimer electricity-dependent registries. Sorting a street by remaining battery hours looks open. *Why not now:* the door-readable QR holds GDPR Art. 9 health data. Interpelacja 17319 only shows that the social-welfare system has no register. The red team at LifeClock showed that datasheet battery figures are unsafe without derating. If time allows after Puk-Puk works, revisit it as an opt-in, encrypted 'hours left' field on the Puk-Puk card.
- **Glass Drop / Fala / ETER** (P, 74; g6 #2, 72 (I 4 / T 4 / P 2.5 / D 4 / C 3); and g4 #2): carry a signed bulletin over an animated QR or audio chirps at about 8–16 B/s. *Why not now:* these are Pieczęć's transport layer, not a product. txqr, Blockchain Commons animated QR and [EchoSign](https://github.com/TruVortex/echosign) (Ed25519 over FSK audio) already exist, and camera and over-the-air audio reliability are unproven. Add one only if the two-device loop works by 23:00, and demo audio over a speaker only.
- **Alert Lens** (H, 72 → 70 after the red team (I 3, T 2.5), [g2](research/divergent/g2-unusual-users.md)): turns an RCB alert into a UA/EN/easy-read pictogram card offline. *Why not now:* nothing syncs, and Japan's Safety tips app is a strong precedent. Build it later as a module of Reach-Check.
- **Water-to-Door Clock** (B, 71, [g1](research/divergent/g1-problem-first.md) and [g5](research/divergent/g5-data-first.md)): estimates the hours until flood water reaches a street, as an offline replay of the 2024 flood. *Why not now:* it is a heuristic, not hydrology, so a per-address time is a safety claim we cannot back and IMGW would object. NWS and FloodMapp already do this in the US. The defensible cut is gauge-to-gauge lag from the 2024 data. The red team says to kill the full scope for the 22 h build, and I agree: only a gauge-lag replay could go in, as a module.
- **Mgła** (g4 #4; I 2.5 / T 3.5 / P 4 / D 4 / C 3 → 67, [g4](research/divergent/g4-analogies-inversion.md)): a situational map where reports fade by type-specific half-life and the sync budget goes to re-checking pins that may be stale. *Why not now:* low novelty, since TAK already has stale timeouts and Waze has "not there" votes. Build it later as a map module for Pieczęć or Puk-Puk.

## Tested and rejected

Log disproven or deprioritized concepts here so teammates and agents do not re-investigate dead ends.

| Idea | What was tested | Hard result | Reason for rejection |
|---|---|---|---|
| MeshAid (pure B2C neighborhood map) | Market/prior-art & peacetime monetization review (`[confirmed in source]`) | Crowded B2C crisis-map category with weak buyer/payer loop | Red Ocean with weak peacetime ROI; QR Courier transport retained in [methods.md](methods.md) |
| Standalone flood routing / shelter map | Online prior-art and state-tool desk review (`[confirmed in source]`) | BlackoutNav plus 40+ EU flood/shelter projects; state GdzieSięUkryć.pl has 88,218 shelter points (2.11.2026) | Crowded, state service exists, no distinct payer; routing only as a feature ([07 §3](research/07-cer-prior-art-and-pitch-notes.md#3-why-standalone-flood-routing-and-shelter-maps-are-weak)) |
| Pharmacy Passport (M) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 75 (I 3.5 / T 4.5 / P 3 / D 4 / C 4) | Signed Rx card plus a CRDT ledger to catch double dispensing. Already covered in-house by TarczaPass (#7) Rx vouchers with double-spend detection. The card is covered by SMART Health Cards and IPS. Pharmacy-law risk. The red team adds that its evidence is about ambulances, not pharmacies, and that the card is self-signed, so anyone can mint one. [g2](research/divergent/g2-unusual-users.md) |
| Assist-Drill (F) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 70 | Reads as an attendance list. Low innovation. [g1](research/divergent/g1-problem-first.md) |
| Tanker Passport (N) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 70 | No evidence that Poland labels the origin of tanker water. A narrow variant of signed QR. [g2](research/divergent/g2-unusual-users.md) |
| Mówię-Raport (R) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 70 (C 2) | On-device speech model size and phone WebGPU make it a 24 h build risk. Generic voice-to-form. [g3](research/divergent/g3-new-enablers.md) |
| Voice Codec (L) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 69 (wildcard) | Too abstract for the pitch. The technique already exists as the PGP word list and Bytewords with CRC. [g2](research/divergent/g2-unusual-users.md) |
| FloodRoute (flood-aware road passability) | Real-data backtest on EMSR756 AOI03 (Sep 2024), pre-registered gate, 2026-12-05 (`[verified in code/data]`), [idea test](research/idea-tests/floodroute.md) | 47 (self-score); gate G1/G3/G4 fail | Gauge-activated ISOK zones were blind at image time (43/43 flooded segments left passable, 15/80 routes through water); static zones cut off 45/80 responder pairs needlessly (precision 9%). Substitutes: FloodMapp, Esri, OsmAnd avoid lists. No 2024 evidence that route info was the failure. Keep only a human-reported closure as Handoff demo content |
| FloodMap (satellite flood-extent map) | Real-data backtest on EMSR756 AOI03 (Sep 2024), pre-registered gate, 2026-12-05 (`[verified in code/data]`), [idea test](research/idea-tests/floodmap.md) | 31 (self-score); gate G1/G4 fail | Sentinel-1 change detection: IoU 0.20, false-dry 78% vs EMS delineation (GFM 0.13); even post-hoc tuning leaves 50% false-dry. Free substitutes already deliver (GFM ~3 h, EMS, commercial SAR to IMGW in 2024). Needs network and credentials, so not offline. Keep only a human-observed flood report or a link to EMS/GFM as Handoff payload |
| Coverage (emergency comms coverage / relay planning) | DEM link model + greedy relay planner on 83 real OSM sites, pre-registered gate, 2026-12-05 (`[verified in code/data]`), [idea test](research/idea-tests/coverage.md) | 42 (self-score); gate G0 fail | No public measured-link ground truth, so all link verdicts are model-vs-model. NIK D/25/507: the powiat DMR network reached every gmina; 2024 failures were BTS power/backhaul and unacknowledged messages (which Handoff addresses), not terrain coverage. Viewshed core exists for free (SPLAT!/ITM, Meshtastic Site Planner, CloudRF) |
| GNSS Trust Meter / Proof Pocket (C) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 68 | Off the official tracks. A browser cannot read raw GNSS. [g1](research/divergent/g1-problem-first.md) and [g5](research/divergent/g5-data-first.md) |
| Analog Mode Kit (E) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 68 (wildcard) | Looks like a document generator, so weak on Design and Completeness, even though it is timely (ministry recommendation of 30.11.2026). [g1](research/divergent/g1-problem-first.md) |
| Barn Guardian (J) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 68 | Narrow user (livestock buildings). Weak on sync. [g2](research/divergent/g2-unusual-users.md) |
| Boil Notice Desk (K) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 68 | Mostly rule templates. Weak "wow". [g2](research/divergent/g2-unusual-users.md) |
| Time to Silence (V) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 68 (C 2) | BTS battery data is not public, so the model cannot be checked. Weak completeness. [g5](research/divergent/g5-data-first.md) |
| Door-Knock Priority Map (W) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 68 | Merged into PowerCard (now in the backlog) and Puk-Puk. A static census grid adds nothing live. [g5](research/divergent/g5-data-first.md) |
| Sky Ear (Q) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 67 | Military ambiguity (drone detection). Low practicality (P 2). [g3](research/divergent/g3-new-enablers.md) |
| Silent Siren (I) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 66 (wildcard) | auris (Devpost) already ships mic detection with a flash. Only recognising the Polish "alarm cancelled" signal is open. Mic and vibration on iOS are a demo risk. [g2](research/divergent/g2-unusual-users.md) |
| Pendrive Courier (S) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 66 (P 2) | A transport detail, not a product. QR courier and CRDT sync already exist. [g3](research/divergent/g3-new-enablers.md) |
| Water-Gap Map (Y) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 64 | A static GIS overlay with weak live use. [g5](research/divergent/g5-data-first.md) |
| Blackout Sentinel (O) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 63 | Covered: GridWatch/DumsorWatch use the same method, and it is patented (US10566835). [g3](research/divergent/g3-new-enablers.md) |
| Grid Stress Compass (X) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 60 | A repackaged PSE reserves feed (I 2). [g5](research/divergent/g5-data-first.md) |
| Corroboration Lens (Z) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 60 | Overlaps the AegisDispatch trust engine, which failed its red team. [g5](research/divergent/g5-data-first.md) |
| AlertGap (G) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 58 | Decision clock for sending an alert (I 2). Superseded by Reach-Check, which measures the outcome instead. [g1](research/divergent/g1-problem-first.md) |
| Battery-Budget Radio (T) | Rubric 06 §4 + shallow novelty check, 2026-12-05 (`[hypothesis]`), [synthesis §2](research/divergent/00-divergent-synthesis.md#2-oceny-rubryka-06-4-ściśle) | 58 | Needs Meshtastic hardware; a simulated version is a jury cliché. [g3](research/divergent/g3-new-enablers.md) |
| Ogon: pet evacuation passport (g6 #3) | Rubric 06 §4, scored by this review (g6 was not in the synthesis), 2026-12-05 (`[hypothesis]`) | 71 (I 3 / T 3.5 / P 4 / D 4 / C 3.5) | QR pet tags and matching already exist (PetHub, Petco Love Lost, DocuPet); only "offline" is new. The jury may see it as a side topic next to saving people. [g6](research/divergent/g6-contrarian-wildcards.md) |
| Alarm 19:00: household drill game (g6 #4) | Rubric 06 §4, scored by this review (g6 was not in the synthesis), 2026-12-05 (`[hypothesis]`) | 64 (I 3 / T 2.5 / P 3.5 / D 4 / C 3) | Preparation, not "operating during a crisis". Tokyo's preparedness app is a precedent, and the red team says Lantern has a practice mode. Weak resilience. [g6](research/divergent/g6-contrarian-wildcards.md) |
| Archiwum 48h: wet-heritage triage (g6 #6) | Rubric 06 §4, scored by this review (g6 was not in the synthesis), 2026-12-05 (`[hypothesis]`) | 63 (I 3.5 / T 3 / P 2.5 / D 3.5 / C 3) | Far from the crisis-response theme. Conservation rules cannot be validated in 24 h. ICCROM-FAR covers professionals. [g6](research/divergent/g6-contrarian-wildcards.md) |
| Bajka po Ciemku: child calm-down kit (g6 #7) | Rubric 06 §4, scored by this review (g6 was not in the synthesis), 2026-12-05 (`[hypothesis]`) | 59 (I 2.5 / T 3 / P 3 / D 4 / C 2) | Technically thin, and weak on sync and coordination. [g6](research/divergent/g6-contrarian-wildcards.md) |
| KARTKA: paper sheet as a CRDT delta (g4 #1) | Rubric 06 §4, scored by this review from the late g4 retry (not in the synthesis), 2026-12-05 (`[hypothesis]`) | 69 (I 3.5 / T 4.5 / P 3 / D 3 / C 3; g4 self-score 4/5/4/3/3) | The sync core is our existing QR courier plus CRDT. The QR transport already exists (txqr, Blockchain Commons). QR throughput on stage is a risk. Keep the "printed sheet is a replica" idea as a possible Pieczęć poster feature. [g4](research/divergent/g4-analogies-inversion.md) |
| ETER: signed one-way audio broadcast (g4 #2) | Rubric 06 §4, scored by this review from the late g4 retry (not in the synthesis), 2026-12-05 (`[hypothesis]`) | 65 (I 3.5 / T 4 / P 2.5 / D 3 / C 3) | EchoSign already does Ed25519 over FSK audio. Audio is unreliable indoors (arXiv 2602.02249). It is a transport option only; see the Glass Drop / Fala / ETER backlog line. [g4](research/divergent/g4-analogies-inversion.md) |
| Ile jeszcze nie wiemy: capture–recapture nowcast (g4 #5) | Rubric 06 §4, scored by this review from the late g4 retry (not in the synthesis), 2026-12-05 (`[hypothesis]`) | 62 (I 4 / T 2.5 / P 2.5 / D 3 / C 3) | Its independence assumptions cannot be tested. The "we estimate 60–75" figure cannot be defended in Q&A without field data. Weak resilience story. [g4](research/divergent/g4-analogies-inversion.md) |
| HaltBoard: circuit breaker for report spikes (g4 #6) | Rubric 06 §4, scored by this review from the late g4 retry (not in the synthesis), 2026-12-05 (`[hypothesis]`) | 64 (I 3 / T 3 / P 3.5 / D 3.5 / C 3) | A wrong halt delays a genuine alarm, which is a safety risk. Facebook's virality breaker is a precedent. Too close to the AegisDispatch trust engine, which failed its red team. [g4](research/divergent/g4-analogies-inversion.md) |
| Fault Bisect: query-minimising fault localisation (g4 #7) | Rubric 06 §4, scored by this review from the late g4 retry (not in the synthesis), 2026-12-05 (`[hypothesis]`) | 61 (I 3.5 / T 3 / P 2.5 / D 3 / C 3) | Needs a believable feeder or pipe topology, which we would have to invent. Synthetic only. [g4](research/divergent/g4-analogies-inversion.md) |
| NIE-DWA-RAZY: conflict advisories and bounded counters (g4 #8) | Rubric 06 §4, scored by this review from the late g4 retry (not in the synthesis), 2026-12-05 (`[hypothesis]`) | 63 (I 2.5 / T 4.5 / P 3.5 / D 2.5 / C 3) | This is the existing direction's fuel double-claim block (see [mvp-proposal.md](archive/mvp-proposal.md)) and TarczaPass. Not a new idea. Visually dry. [g4](research/divergent/g4-analogies-inversion.md) |
| Pieczęć (offline signed bulletins) | Kill-test 2026-12-05 (`[verified in code/data]`): `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.pieczec.backtest`; judge re-ran it, [report](research/idea-tests/pieczec.md) | 64/100 (judge); false accepts B0 24 / Pieczęć 6 / B1 0 (blackout 2 vs 10 for B0; T1 2 vs 0, T3 5/17 unresolved) | No-go as a product: the safety gate fails against the abstaining baseline, no documented forged municipal bulletin, a stolen key verifies until revoked. Keep as a 4–6 h module and plan B. The [card](#pieczęć-offline-verifiable-official-bulletins-and-a-rumour-loop) stays |
| Reach-Check | Kill-test 2026-12-05 (`[verified in code/data]`): `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.reachcheck.backtest`; [report](research/idea-tests/reachcheck.md) | 52/100; unwarned households 1046 vs 1051 (sołtys memory), 1042 (online form), 40 villages; 28 false "reached" | No-go: 0.5% gain (needs ≥ 20%); offline adds nothing over an online form. The merge itself is correct (0 of 16,220 lost). [Card](#reach-check-who-never-received-the-warning) |
| Puk-Puk | Kill-test 2026-12-05 (`[verified in code/data]`): `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.pukpuk.backtest`; [report](research/idea-tests/pukpuk.md) | 60/100; pre-registered gate FAIL: +5.9 pp vs +10 pp needed, false escalations +61% (1450 vs 898) | No-go as the main build: one more volunteer beats the software; the door-QR concept has prior art (HowAreYou, a 2024 submission). May return as a ranked knock-list feature. [Card](#puk-puk-absence-alerts-for-people-living-alone-in-a-block) |
| LifeClock Drill (standalone) | Kill-test 2026-12-05 (`[verified in code/data]`): `cd examples/demo-starter && uv run --locked python -m demo_api.analyses.lifeclock_drill.backtest`; [report](research/idea-tests/lifeclock_drill.md) | 56/100; G1 FAIL 14/45 vs 10/45 unsafe forecasts, G2 FAIL 29/45 vs 36/45 convoy reached, G3 PASS 0/42 (by construction) | No-go standalone: the range does not beat a nameplate rule; the single-issuer ledger is trivially correct and the baseline a straw man. Only as a fuel-request scenario in Handoff. [Card](#lifeclock-drill-blackout-drill--fuel-request-handoff) |
