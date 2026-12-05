# Idea test: lifeclock_drill (blackout drill + fuel-request handoff)

Tested 2026-12-05 by trying to kill it. **Verdict: go with changes (weak).** The fuel handoff survives. The runtime range does **not** beat a simple nameplate rule of thumb at its default settings, so it must not be the headline.

Code: `examples/demo-starter/src/demo_api/analyses/lifeclock_drill/` (`fuel_range.py`, `ledger.py`, `ed25519.py`, `backtest/`). It imports `lifeclock.survival` and does not modify it. Tests: `examples/demo-starter/tests/test_lifeclock_drill.py` (9 tests, green).

## A. Can it work (technical spike)

- **Range model** [verified in code]: The model reads a published 4-point chart (L/h at 25/50/75/100 % load) and lists its own uncertainty: wear ≤ +25 %, load ±10 %, gauge ±5 %, and 5 % of the tank in the sump. It returns `[low, point, high]`, and every decision uses `low`. Load shedding reuses `lifeclock.survival.optimize` on a derated genset and the usable-fuel floor.
- **Single-issuer ledger** [verified in code]: Tablets only create *pending* 16 B requests. Only the issuer (crisis-centre fuel desk) turns a request into a grant, and only while the litres granted fit its pool. A grant is 78 B and carries an Ed25519 signature over (request id, litres, sequence). Tablets show "confirmed" only for grants that verify against the issuer's pinned key. Sync is a set union, so any order converges.
- **Ed25519** [verified in code]: implemented in pure stdlib Python (RFC 8032 algorithm) and matches RFC 8032 test vector 1 exactly. There is no new dependency. The Python version is slow (~3–6 ms per operation) and not constant-time; the browser would use native Web Crypto.
- **QR capacity** [verified in code; table transcribed from ISO/IEC 18004 and cross-checked by the research agent against thonky.com at v40 M = 2331 B]:
  - one grant fits a v6 code;
  - four grants need v16;
  - 10 requests + 10 grants need v29, which is too dense for reliable phone scanning [hypothesis];
  - 25 + 25 does not fit even v40.
  - **Design rule: one QR per request or grant, or multi-frame delta.**
- **Browser, late 2026** [confirmed in source unless marked]:
  - Web Crypto Ed25519: Chrome/Edge 137+, Safari and iOS Safari 17+, Firefox 129+ ([caniuse](https://caniuse.com/mdn-api_subtlecrypto_sign_ed25519)).
  - `BarcodeDetector` works in Chrome Android but is **disabled by default on iOS Safari** and absent in Firefox ([caniuse](https://caniuse.com/mdn-api_barcodedetector)). iOS therefore needs a JS decoder (jsQR / zxing-js), which is a **new web dependency and an open item**. html5-qrcode is in maintenance mode.
  - iOS storage is best-effort and can be evicted, so call `navigator.storage.persist()`, install to the Home Screen, and keep a QR/JSON export ([WebKit](https://webkit.org/blog/14403/updates-to-storage-policy/)).
- **Verdict on A:** feasible. Nothing here is physically or technically blocked. The real risk is iOS QR scanning, not crypto or payload size.

## B. Backtest

`uv run --locked python -m demo_api.analyses.lifeclock_drill.backtest` (run from `examples/demo-starter`; `backtest` is a package with `__main__.py`, so the shared `*/backtest.py` registry test stays untouched until integration).

**SYNTHETIC.** No public data compares field burn rates with datasheets. Steps taken so the generator does not favour the range model:

1. The planner sees the chart linearly interpolated. The truth is a least-squares quadratic through the same points (a different curve) times a hidden wear factor.
2. Truth noise is drawn wider than the planner's bands: wear up to 1.45, load up to +30 %, gauge −12 %, sump up to 10 %. The `adversarial` regime lies mostly outside the bands.
3. There is one fixed seed (2026), not tuned.
4. The strongest simple baselines are included: nameplate full-load burn, and the red team's own "÷ 1.2 derating" fix.
5. "Unsafe" means an overshoot of more than max(15 min, 5 % of the true runtime). A flat 15 min would unfairly punish the point model on 20 h runtimes.

Known bias **against** the point model: sump fuel is always unusable in the truth. Known bias **for** the range model: I wrote both the truth bands and the planner bands, so the nominal and worn regimes sit inside them by construction.

Sync runs: 42 runs (40 random plus 2 edge cases: issuer destroyed, tablets almost never meet). Each run has 2–6 tablets, 12 requests and 30 rounds, with random pairwise partitions (p_link 0.05–0.6), an issuer reachable 10–80 % of rounds, and a pool at 30–80 % of demand. In 11 runs a rogue tablet injects a forged grant and a replayed signature.

### LifeClock drill backtest (SYNTHETIC truth, fixed seed)

| Metric | n | Point (ASPR-style / LifeClock) | Nameplate 100 % | Point ÷ 1.2 | **Range (low)** |
|---|---|---|---|---|---|
| Unsafe over-forecast (> max(15 min, 5 %)) | 45 | 41/45 | 10/45 | 29/45 | **14/45** |
| Median true runtime left unused | 45 | 0% | 22% | 0% | **11%** |
| Truth inside [low, high] | 45 | – | – | – | **29/45** (median high/low 1.77×) |
| Shedding plan reaches convoy (truth) | 45 | 8/45 | shed-all 36/45 | – | **29/45** |
| Mean non-critical utility kept | 45 | 74% | 0% | – | **26%** |
| Plan fails without warning | 45 | 37 | – | – | **9** |

| Regime | n | unsafe: point | nameplate | point ÷ 1.2 | **range low** | **range plan reaches convoy** |
|---|---|---|---|---|---|---|
| nominal | 13 | 10 | 1 | 1 | **0** | **12/13** |
| worn | 13 | 13 | 3 | 11 | **0** | **10/13** |
| adversarial | 13 | 13 | 4 | 13 | **12** | **3/13** |
| edge | 6 | 5 | 2 | 4 | **2** | **4/6** |

| Sync metric | runs | Local counter | Merged allocate (LifeClock) | **Single issuer** |
|---|---|---|---|---|
| Runs with litres promised > pool | 42 | 42/42 (+84304 L) | n/a | **0/42** |
| Promises shown then revoked | 42 | – | 115 in 39/42 runs | **0 (by design)** |
| Forged / replayed grants accepted | 42 | – | – | **0** (19 rejected) |
| Rogue-tablet request granted by issuer (honest miss) | 11 | – | – | **2/11** |
| Requests still pending at end (cost) | 504 | 0 | 0 | **245** (21 never reached issuer) |
| Median rounds request→confirmed | – | 0 | 0 | **3** |
| Runs not converged after 30 rounds | 42 | – | – | **2** |

| Payload | bytes | base64url chars | QR version (ECC M, byte mode) |
|---|---|---|---|
| 1 request | 16 | 24 | v2 |
| 1 signed grant | 78 | 104 | v6 |
| 4 grants (one QR delta) | 312 | 416 | v16 |
| 10 requests + 10 grants | 940 | 1256 | v29 |
| 25 requests + 25 grants | 2350 | 3136 | > v40 (split into frames) |

Pure-Python Ed25519 (not the browser path): sign 4.0 ms, verify 6.5 ms.

**Misses (range low over-forecast):** adversarial-20kW (+117 min), adversarial-30kW (+207 min), adversarial-40kW (+283 min), adversarial-60kW (+99 min), adversarial-75kW (+112 min), adversarial-100kW (+158 min), adversarial-125kW (+114 min), adversarial-150kW (+338 min), adversarial-250kW (+780 min), adversarial-300kW (+130 min), adversarial-400kW (+278 min), adversarial-500kW (+64 min), edge-almost-empty (+41 min), edge-gauge-stuck-high (+170 min)

**Range plans that fail in truth:** nominal-75kW (flagged), worn-75kW (flagged), worn-400kW (flagged), worn-500kW (silent), adversarial-20kW (silent), adversarial-30kW (silent), adversarial-75kW (flagged), adversarial-100kW (flagged), adversarial-125kW (silent), adversarial-150kW (silent), adversarial-250kW (silent), adversarial-300kW (silent), adversarial-400kW (silent), adversarial-500kW (flagged), edge-almost-empty (flagged), edge-gauge-stuck-high (silent)

**Limits / Honest misses**
- **The range is less safe than the nameplate rule of thumb overall (14/45 vs 10/45 unsafe).** It is safer only inside its bands: 0/26 vs 4/26 on nominal and worn cases. Beyond them (adversarial, or a gauge stuck 30 % high) it fails 12/13. The low bound is only as good as the bands a human types in.
- **Post-hoc sensitivity (not pre-registered):** with bands wear 1.35 and load ±15 %, the range is unsafe on 4/45 and leaves 21 % of runtime unused. Nameplate is unsafe on 10/45 and leaves 22 % unused. At equal cost the range is about 2.5× safer, but this band was chosen after seeing the truth.
- **Shedding plans reach the convoy 29/45, against 36/45 for shed-all.** This repeats the red-team concern: optimising for utility kept (26 % vs 0 %) still trades away survival. 9 plans fail silently, all outside the bands.
- **0/42 double-promises is true by construction** (one writer). The real finding is that the baselines fail: a local counter over-promises in 42/42 runs (+84 kL in total), and LifeClock's merged `allocate` shows and then revokes 115 promises across 39/42 runs.
- **Liveness cost:**
  - 245 of 504 requests are still pending at the end. Most are correctly unfundable because the pool was set at 30–80 % of demand.
  - 21 requests never reached the issuer.
  - 2 runs did not converge.
  - If the issuer is destroyed, everything stays pending. That is the intended safe failure, but there is no signed issuer hand-over.
- **Rogue requests:** a rogue tablet's *unsigned request* was granted by the issuer in 2/11 runs. Forged and replayed *grants* were rejected (0 accepted, 19 rejected). The fix is to enrol tablet keys at drill time and require human approval on the issuer screen.

## C. Evidence & usefulness

- **NIK P/25/057** ([PDF](https://www.nik.gov.pl/plik/id,31798,vp,35005.pdf); 15 hospitals, 2023–24) [confirmed in source, via the research agent]:
  - all 15 have generators, but 2 lack autostart;
  - 7 had overdue inspections and 7 poor documentation;
  - power-loss procedures were incomplete at 3, outdated at 3 and missing at 1;
  - 8 directors had not prepared operating instructions.
  - **NIK sets no fuel-reserve or runtime-hours requirement.** The evidence supports "procedures and drills are weak", not "hospitals run dry".
- **Interpelacja 17242** (26 May 2026, hospital power-outage readiness): an answer exists, but its text was not read [confirmed: metadata only].
- **Spain, 28 April 2025:** Río Hortega hospital had 31 h of autonomy (18,000 L), burned 2,500 L and was resupplied with 5,000 L the same day ([source](https://www.saludcastillayleon.es/HRHortega/en/noticias-medios-comunicacion/14-05-2025-rio-hortega-cuenta-dos-generadores-capacidad-lle)) [confirmed in source]. There is **no confirmed case of a hospital generator running dry**. The real pattern is resupply under uncertainty.
- **ASPR TRACIE fuel tip sheet** already recommends reorder thresholds, a list of services to reduce, and confirmed priority delivery from emergency management [confirmed in source]. The workflow is endorsed; it just lives on paper.
- **Real user** [hypothesis]: the hospital technical director or shift engineer (runtime, shedding), plus the gmina/powiat crisis-centre fuel desk (issuer). **Decision changed:** when to call for fuel and what to shed, and for the issuer, which requests to confirm from a finite pool. **Frequency:** in real blackouts it is rare; in drills, a few times a year. Today they use a gauge, a phone call and an Excel or the ASPR calculator [hypothesis]. We have no evidence that double-promising fuel happens in practice [hypothesis]; that is the biggest usefulness gap.

## D. Novelty / prior art

The three closest:

1. **ASPR TRACIE / Preferred Utilities Fuel Load Calculator.** It sizes fuel for planning ahead: kW and required hours in, gallons out. It has no live range, no shedding and no handoff.
2. **PNNL Generator Runtime Calculator.** It gives a single online days-of-runtime estimate. It has no uncertainty band, no offline mode and no coordination.
3. **ASPR utility-failure fuel tip sheet / PA healthcare fuel-shortage guidebook.** This is the same workflow (thresholds, load reduction, priority delivery) on paper. The difference is that offline tablets carry signed, verifiable fuel commitments.

Also checked: FEMA/USACE EPFAT (temporary-generator sizing database), vendor calculators (Atlas Copco, Generac), an offline "Generator Tracker" logbook, and RCB/gov.pl, which only has household guidance. No tool combines runtime, a request handoff and offline signed confirmation [confirmed in source for the tools listed; absence is a hypothesis].

**Honest view:** a signed voucher from one authority is a well-known pattern. It is new to this domain, not new as a mechanism.

## E. Scores (rubric §4, assuming the 24 h plan is built)

| Criterion (w) | Score | Evidence |
|---|---|---|
| Innovation (.30) | 2.5 | The calculator is prior art (ASPR/PNNL). The new part is a signed single-issuer handoff, which is a known pattern in a new domain. Measured: 0/42 vs 42/42 over-promise. |
| Resilience (.20) | 4 | Offline write (pending), QR sync with byte proof (v2/v6), convergence, and forgery rejected in code; not yet built on two phones. |
| Practicality (.20) | 3 | User named, and the NIK procedure gaps are real. There is no evidence of double-promising and no fuel-hours rule, and the data is synthetic. |
| Design (.20) | 3 | Pending/confirmed plus a range bar is simple, but untested with a novice. A range is harder to read than one number. |
| Completeness (.10) | 3 | Spike plus 9 tests are green on the existing scaffold; nothing deployed. |

**Weighted: (0.75 + 0.8 + 0.6 + 0.6 + 0.3) × 20 = 61 / 100.**

**Falsification (defined here after the run, so treat it as weak):**
- **G1 — FAIL.** The range low must be no less safe than the best simple baseline: 14/45 vs nameplate 10/45. It passes only in-band (0/26 vs 4/26), or post-hoc at wider bands (4/45 vs 10/45).
- **G2 — FAIL.** The card's own gate: shedding plans must reach the convoy at least as often as shed-all: 29/45 vs 36/45.
- **G3 — PASS.** Zero double-promises and zero forged grants accepted under random partitions: 0/42 and 0, against a local-counter baseline at 42/42.

## F. Verdict: go with changes (weak)

Required changes:

1. **Make the headline the fuel handoff**, not the forecast: "no litre promised twice, no fake confirmation", shown on two phones in airplane mode with QR.
2. **Show the runtime only as a range** and set its default bands no softer than nameplate. Present the low bound as "plan with this" and the nameplate value next to it. Drop the utility-optimal shedding; offer a staff-ticked shed checklist, with shed-all as the default suggestion.
3. **Sign requests with enrolled tablet keys** (+64 B, still v6), and make the issuer approve each request by hand.
4. **Add a jsQR/zxing fallback for iOS** (open dependency item) and call `storage.persist()` plus export.
5. **Publish no accuracy number.** Synthetic results stay out of public copy unless they are added to approved claims.

24 h plan:

| When | Work |
|---|---|
| Sat 21–01 | Port the ledger to TS: Web Crypto Ed25519, IndexedDB, request/grant QR. |
| 01–05 | Issuer screen: queue, approve, pool bar. Tablet screens: pending/confirmed, range bar. |
| 05–08 | Two-phone airplane-mode drill script, reconnect, and an export test. |
| 08–09:30 | Novice UI test in Polish, then polish and freeze. |

**Kill switch:** if two phones cannot complete request → issuer → grant over QR by Sun 05:00, switch ideas.
