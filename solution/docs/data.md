# Solution Data & Evaluation

How external inputs enter the B2B2B Offline Flood Engine SDK, how it is evaluated, and where it fails. Source specs: [data sources](../../prep/data-sources.md); licences: [data ledger](../../submission/data-ledger.md); method: [architecture](../../prep/methods.md#locked-architecture).

## Data pipeline

`mise run build-packs` (network, about 2 min) → `data_pipeline.fetch` → `data_pipeline.build` → `engine.finalize` → `engine.golden`. Raw files stay in the ignored `solution/data/`; the shipped packs are in `solution/demo-data/packs/` (Git LFS) and are served by the PWA as `/packs/<id>.json`.

| Pack | Grid (30 m) | Roads (junctions / edges / bridges) | Size | Truth | Model shipped |
|---|---|---|---|---|---|
| `nysa-2024` | 709 × 590 | 2,939 / 3,577 / 93 | 2.27 MB | EMSR756 AOI03 (655 flood polygons in the AOI) | fitted on Krapkowice (out-of-fold), k = 1.40 |
| `krapkowice-2024` | 450 × 627 | 1,588 / 1,934 / 38 | 1.44 MB | EMSR756 AOI03 | fitted on Nysa (out-of-fold), k = 1.55 |
| `warszawa-powisle` | 228 × 295 | 5,895 / 7,306 / 149 | 0.81 MB | none (`has_historical_ems: false`) | mean of both folds (zero-shot) |

- **Terrain:** Copernicus DEM GLO-30 windows read over HTTP → REM against an OSM river/canal surface (20th percentile within 300 m) → 4-connected priority-flood spill level. Stored as `u16` cm + 2000 offset.
- **Priors:** ISOK WFS 1.1.0 zones classified by scenario text (Q10 ⊂ Q1 ⊂ Q0.2 cumulative, breach, dam).
- **Satellite:** GFM scenes 2024-09-15 05:00–05:02 UTC (flood, exclusion, reference water). EMSR756 AOI03 `observedEventA` + `areaOfInterestA` are burned to the grid only in the historical packs (array `ems`, never read by the predictor; `test_predictor_never_reads_truth`).
- **Gauges:** IMGW daily archive 2024: Nysa 13/14/15.09 = 186/316/595 cm, Krapkowice 218/278/520 cm; thresholds from the live API (2026-12-05): Nysa 380/450, Krapkowice 340/450, Warszawa-Bulwary 700/750. `ref_cm` is the pre-event median (Nov 2023–Aug 2024: Nysa 164, Krapkowice 222). For Warsaw the 2024 archive uses a different gauge datum (20–33 cm on 10–16 Sep 2024 vs 112 cm today), so `ref_cm` is today's low-flow reading.
- **EGMS probe (2026-12-05):** the open mirror `data.source.coop/youssef-harby/egms-copernicus` lists only Cyprus (L2a 2019–2023), so there is no Polish data. The schema keeps `egms` optional; no ablation was possible. The official CLMS download needs `CLMS_EGMS_TOKEN` (not used).
- **OSM:** today's network (2026), not the 2024 one.

## Evaluation & backtest

Command: `cd solution && mise run backtest` (offline, deterministic, ~40 s; re-running reproduces the table byte for byte apart from latency). The protocol and gates are in the docstring of `engine/backtest.py`, committed in `535dfff` before the first run. Raw counts, out-of-sample, pooled over both folds (fit Krapkowice → score Nysa, fit Nysa → score Krapkowice). All data are real (2024 field data), with no synthetic rows.

### Run 1 — method v1 (pre-registered; this is the shipped method and the official verdict)

<!-- backtest:begin -->
Method v1 (pre-registered; shipped). Pooled out-of-sample over both folds. n: edges 5511 (44 flooded), scored cells 472783 (17510 flooded), route pairs 120. Primary regime **asof_trend** in bold.

| Method | cell CSI | cell F1 | false-dry (cells) | edges blocked / caution | false-clear edges | edge recall | blocked precision | over-closure | routes through water | unreachable | needless cut-off | mean detour |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 naive A* | 0.000 | 0.000 | 100% (17510/17510) | 0 / 0 | 44/44 | 0% | — | 0.0 km (0.0%) | 28/120 | 0 | 0 | +0.0% |
| B1 static ISOK (Q1 %+Q0.2 %) | 0.241 | 0.389 | 24% (4210/17510) | 420 / 0 | 9/44 | 80% | 8.3% (35/420) | 64.5 km (6.9%) | 1/120 | 99 | 98 | +5.0% |
| B2 gauge-only [asof_strict] | 0.000 | 0.000 | 100% (17510/17510) | 0 / 0 | 44/44 | 0% | — | 0.0 km (0.0%) | 28/120 | 0 | 0 | +0.0% |
| **B2 gauge-only [asof_trend]** | 0.000 | 0.000 | 100% (17510/17510) | 0 / 0 | 44/44 | 0% | — | 0.0 km (0.0%) | 28/120 | 0 | 0 | +0.0% |
| B2 gauge-only [proxy_live] | 0.294 | 0.454 | 35% (6053/17510) | 236 / 0 | 12/44 | 73% | 13.6% (32/236) | 37.2 km (4.0%) | 1/120 | 86 | 85 | +5.1% |
| B2 gauge-only [sameday] | 0.232 | 0.377 | 29% (5040/17510) | 391 / 0 | 10/44 | 77% | 8.7% (34/391) | 61.3 km (6.6%) | 1/120 | 99 | 98 | +5.0% |
| CANDIDATE [asof_strict] | 0.004 | 0.007 | 100% (17444/17510) | 567 / 175 | 8/44 | 82% | 5.3% (30/567) | 146.8 km (15.8%) | 31/120 | 40 | 39 | +91.7% |
| **CANDIDATE [asof_trend]** | 0.025 | 0.048 | 97% (16901/17510) | 683 / 661 | 8/44 | 82% | 5.1% (35/683) | 176.6 km (19.0%) | 0/120 | 73 | 72 | +16.2% |
| CANDIDATE [proxy_live] | 0.140 | 0.245 | 35% (6137/17510) | 1627 / 141 | 4/44 | 91% | 2.5% (40/1627) | 292.5 km (31.5%) | 0/120 | 107 | 106 | +2.1% |
| CANDIDATE [sameday] | 0.130 | 0.230 | 29% (4994/17510) | 1907 / 82 | 4/44 | 91% | 2.1% (40/1907) | 353.4 km (38.1%) | 0/120 | 109 | 108 | +1.9% |
| ablation: no terrain (ISOK priors as penalty) | 0.253 | 0.404 | 37% (6515/17510) | 0 / 341 | 17/44 | 61% | — | 0.0 km (0.0%) | 26/120 | 0 | 0 | +2.9% |
| ablation: no connectivity (spill = REM) | 0.039 | 0.075 | 95% (16658/17510) | 1048 / 521 | 8/44 | 82% | 3.4% (36/1048) | 223.7 km (24.1%) | 0/120 | 78 | 77 | +37.5% |
| ablation: + GFM (same scene, T+3.1 h, not independent) | 0.038 | 0.073 | 95% (16611/17510) | 683 / 661 | 8/44 | 82% | 5.1% (35/683) | 176.6 km (19.0%) | 0/120 | 73 | 72 | +16.2% |
| Oracle: observed EMSR756 | 1.000 | 1.000 | 0% (0/17510) | 44 / 0 | 0/44 | 100% | 100.0% (44/44) | 0.0 km (0.0%) | 0/120 | 1 | 0 | +15.7% |
| ablation: + EGMS | n/a: the open EGMS mirror covers only Cyprus (probe 2026-12-05); no Polish data | | | | | | | | | | | |

- Fold → `nysa-2024` (fit on `krapkowice-2024`): k = 1.40, p_block = 0.325, p_warn = 0.163, weights = bias -3.62, dh +1.05, q10 +0.18, q1 +0.20, q02 +0.54, breach +1.00, slope +0.34, gfm +0.00; test stages (cm) asof_strict 316, asof_trend 316, proxy_live 537, sameday 595 (ref 164, warning 380, alarm 450).
- Fold → `krapkowice-2024` (fit on `nysa-2024`): k = 1.55, p_block = 0.300, p_warn = 0.150, weights = bias -6.37, dh +0.87, q10 -0.08, q1 +1.62, q02 +1.53, breach +1.00, slope -0.80, gfm +0.00; test stages (cm) asof_strict 278, asof_trend 278, proxy_live 470, sameday 520 (ref 222, warning 340, alarm 450).
- Python reference latency (this machine): field median 6 ms (numpy, full grid), route median 4.1 ms, p95 13.6 ms. Browser SDK latency is measured separately (see SDK telemetry).

Gates (primary regime, pooled):

- PASS — G1 safety: routes through water ≤ B1
- FAIL — G2 value: needless cut-offs ≤ 50 % of B1
- FAIL — G3 precision: blocked precision ≥ 2 × B1
- PASS — G4 beats gauge-only: edge recall ≥ B2 + 0.50
- FAIL — G5 map: cell CSI ≥ B1
<!-- backtest:end -->

### Run 2 — method v2 (post-hoc, rejected; not evidence)

After seeing run 1, I tried one revision: `k` calibrated on the training-fold extent, and BLOCKED requiring depth ≥ d_crit **and** p ≥ p_block per cell. It was scored on the same folds, so it is **not independent evidence**; validating any such change needs a fresh blind AOI. It cut needless cut-offs from 72 to 10, but it sent **45/120 routes through observed water** (naive A\*: 28), because CAUTION penalties pushed long detours (+83 %) into flooded edges the model left CLEAR. It fails the safety gate, so it was reverted and the shipped engine stays v1.

| Method | cell CSI | cell F1 | false-dry (cells) | edges blocked / caution | false-clear edges | edge recall | blocked precision | over-closure | routes through water | unreachable | needless cut-off | mean detour |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 naive A* | 0.000 | 0.000 | 100% (17510/17510) | 0 / 0 | 44/44 | 0% | — | 0.0 km (0.0%) | 28/120 | 0 | 0 | +0.0% |
| B1 static ISOK (Q1 %+Q0.2 %) | 0.241 | 0.389 | 24% (4210/17510) | 420 / 0 | 9/44 | 80% | 8.3% (35/420) | 64.5 km (6.9%) | 1/120 | 99 | 98 | +5.0% |
| B2 gauge-only [asof_strict] | 0.000 | 0.000 | 100% (17510/17510) | 0 / 0 | 44/44 | 0% | — | 0.0 km (0.0%) | 28/120 | 0 | 0 | +0.0% |
| **B2 gauge-only [asof_trend]** | 0.000 | 0.000 | 100% (17510/17510) | 0 / 0 | 44/44 | 0% | — | 0.0 km (0.0%) | 28/120 | 0 | 0 | +0.0% |
| B2 gauge-only [proxy_live] | 0.294 | 0.454 | 35% (6053/17510) | 236 / 0 | 12/44 | 73% | 13.6% (32/236) | 37.2 km (4.0%) | 1/120 | 86 | 85 | +5.1% |
| B2 gauge-only [sameday] | 0.232 | 0.377 | 29% (5040/17510) | 391 / 0 | 10/44 | 77% | 8.7% (34/391) | 61.3 km (6.6%) | 1/120 | 99 | 98 | +5.0% |
| CANDIDATE [asof_strict] | 0.126 | 0.224 | 80% (13982/17510) | 190 / 221 | 13/44 | 70% | 7.9% (15/190) | 45.4 km (4.9%) | 45/120 | 11 | 10 | +72.9% |
| **CANDIDATE [asof_trend]** | 0.150 | 0.260 | 74% (12902/17510) | 234 / 290 | 13/44 | 70% | 9.0% (21/234) | 56.1 km (6.0%) | 45/120 | 11 | 10 | +83.5% |
| CANDIDATE [proxy_live] | 0.144 | 0.252 | 59% (10397/17510) | 446 / 224 | 11/44 | 75% | 6.5% (29/446) | 104.4 km (11.2%) | 4/120 | 77 | 76 | +4.6% |
| CANDIDATE [sameday] | 0.137 | 0.241 | 54% (9399/17510) | 527 / 188 | 8/44 | 82% | 5.7% (30/527) | 121.3 km (13.1%) | 4/120 | 77 | 76 | +4.6% |
| ablation: no terrain (ISOK priors as penalty) | 0.253 | 0.404 | 37% (6515/17510) | 0 / 341 | 17/44 | 61% | — | 0.0 km (0.0%) | 26/120 | 0 | 0 | +2.9% |
| ablation: no connectivity (spill = REM) | 0.112 | 0.202 | 66% (11554/17510) | 426 / 393 | 8/44 | 82% | 4.9% (21/426) | 102.2 km (11.0%) | 35/120 | 32 | 31 | +124.1% |
| ablation: + GFM (same scene, T+3.1 h, not independent) | 0.197 | 0.329 | 64% (11252/17510) | 224 / 314 | 13/44 | 70% | 9.8% (22/224) | 54.4 km (5.9%) | 45/120 | 11 | 10 | +83.5% |
| Oracle: observed EMSR756 | 1.000 | 1.000 | 0% (0/17510) | 44 / 0 | 0/44 | 100% | 100.0% (44/44) | 0.0 km (0.0%) | 0/120 | 1 | 0 | +15.7% |
| ablation: + EGMS | n/a: the open EGMS mirror covers only Cyprus (probe 2026-12-05); no Polish data | | | | | | | | | | | |

- Fold → `nysa-2024` (fit on `krapkowice-2024`): k = 0.45, p_block = 0.300, p_warn = 0.150, weights = bias -1.38, dh +1.37, q10 +0.18, q1 +0.15, q02 +0.59, breach +1.00, slope +0.37, gfm +0.00; test stages (cm) asof_strict 316, asof_trend 316, proxy_live 537, sameday 595 (ref 164, warning 380, alarm 450).
- Fold → `krapkowice-2024` (fit on `nysa-2024`): k = 0.85, p_block = 0.225, p_warn = 0.113, weights = bias -4.75, dh +0.49, q10 -0.15, q1 +1.83, q02 +1.81, breach +1.00, slope -1.05, gfm +0.00; test stages (cm) asof_strict 278, asof_trend 278, proxy_live 470, sameday 520 (ref 222, warning 340, alarm 450).
v2 gates (primary regime, pooled):

- FAIL — G1 safety: routes through water ≤ B1
- PASS — G2 value: needless cut-offs ≤ 50 % of B1
- FAIL — G3 precision: blocked precision ≥ 2 × B1
- PASS — G4 beats gauge-only: edge recall ≥ B2 + 0.50
- FAIL — G5 map: cell CSI ≥ B1

### Sentinel-1 (GFM) and EGMS ablations

- **+GFM (Sentinel-1, same scene as the truth):** the one-sided fit gives GFM a positive weight in both folds (+1.71 when fitted on Krapkowice, +1.19 on Nysa). Cell CSI rises from 0.025 to 0.038, but **no edge changes zone** (683 / 661 in both rows) and every route metric is identical. Closures are driven by depth, while GFM only moves `p`. Because the GFM scene and the EMS truth come from the same acquisition, even this small gain is an upper bound, not independent evidence. GFM stays an optional input.
- **+EGMS:** not run. The open mirror has no Polish data (see the probe above), and the row is reported as `n/a` rather than dropped.

### Verdict (proposed; the team signs off per prep/validation.md)

- **v1: `go with changes`** on the narrow claim and **`no-go` on "better than the ISOK map"**:
  - Passes the safety gate G1: **0/120 routes through observed water** vs 1/120 for static ISOK and 28/120 for naive A\*.
  - Passes G4: edge recall 82 % vs 0 % for the gauge-only rule, using only data known at 05:01 UTC.
  - Fails G2: 72 needless cut-offs vs 98 for ISOK (−27 %, short of the −50 % target).
  - Fails G3: blocked precision 5.1 % vs 8.3 %.
  - Fails G5: cell CSI 0.025 vs 0.241.
  - It over-closes (19 % of the network vs 6.9 %).
- **Pitch-safe claims** (with n): "out of sample, flood-aware routing never sent a test trip into observed water (0/120; naive A\* 28/120), and cut off 27 % fewer trips needlessly than the static ISOK map (72 vs 98 of 120)", "with only the data available at 05:01, the gauge-only rule saw 0 % of the flooded roads; our engine flagged 82 % (36/44)". Not pitch-safe: any map-accuracy claim (CSI is far below ISOK) or lead-time claim.
- **Stage 3 (blind red-team set) has not run.** The verdict stays proposed until the team signs it off.

### IMGW daily-archive sensitivity (14.09 vs 15.09)

Rows `[asof_strict]`, `[asof_trend]`, `[proxy_live]` and `[sameday]` above feed the same engine with different stage inputs for 05:01 UTC. Only the two `asof` rows are leak-free. The gauge-only rule (B2) is blind on 14.09 data (316 / 278 cm, both below warning) and only "sees" the flood with 15.09 data, which contains the hours after the image. That confirms the pre-build audit of the earlier `floodroute` result: the blindness is a data-resolution artifact. The engine turns the same stale reading into a wider uncertainty band (data age 19 h → σ grows), which produces the CAUTION/BLOCKED zones and also the over-closure.

### Limits / honest misses

- **Bridges (7 of the 8 false-clear edges in the primary run):** the router keeps bridge decks open until the water is 5 m above the river. EMS marks those bridges as inside the flood polygons (Nysa edges 2267, 2272, 2499 around 17.39 E 50.48 N; Krapkowice 876, 1094, 1118, 1463). Whether a deck was passable is unknown, but a fleet product must not assume it. The fix is a bridge-approach rule plus per-bridge deck elevations.
- **Krapkowice edge 423 (midpoint 17.933 E 50.444 N, 665 m):** flooded per EMS but outside every ISOK zone, with a spill level of 3.04 m. Terrain says dry. The likely cause is local drainage or rain flooding, which a river-stage model cannot see.
- **Over-closure in v1 (19 % of the network):** the calibrated stage scale k = 1.40–1.55 means "the floodplain rises 1.5× the gauge rise", which is physically implausible. k is only identified through the logistic likelihood. Blocking on uncalibrated depth is what drives the low precision; v2 shows that the obvious fix breaks safety.
- **The cell map is not the product:** in the primary regime the Krapkowice fold predicts no cell above `p_block` (CSI 0.000, 10,532 flooded cells missed). Nysa scores 0.043 (609 hits vs 7,140 false wet; reservoir shores of Jezioro Nyskie and town blocks get misleading REM from a surface model). The routing result comes from the depth quantiles on edges, not from this probability map.
- **Truth is a lower bound:** EMS is SAR-derived and under-maps towns. Many "false wet" cells may be real water, and some "needless" cut-offs would have become needed hours later (the image is on the rising limb).
- **Two folds, one event, one image.** Any scalar fitted here (k, 6 weights, p_block) has a large unknown variance. The breach weight (+1.0) and the upstream-wave gain are uncalibrated priors.
- **Lead time is not validated:** a single snapshot plus daily means cannot test "how many hours ahead".
- **Zero-shot Warsaw** has no truth, so it is a portability demo only, and its sandbox scenario is hypothetical.

## Latency and size

- Python reference (Apple Silicon laptop, numbers vary run to run; see the note under the run 1 table): full-grid field 6–8 ms (numpy), A\* median 4.1–4.5 ms, p95 13–15 ms per route. The browser SDK measures its own numbers in the telemetry card (invariant: field + A\* < 20 ms).
- Browser TS SDK (2026-12-06, production `vp preview` served offline by the Service Worker, headless Chrome 1440×900 on the same laptop):
  - `predictFloodField`: Nysa 3.1–9.0 ms, Krapkowice 2.4–6.2 ms, Warszawa 0.5–1.7 ms.
  - `compareWithNaiveAStar` (naive + aware): 0.3–2.4 ms.
  - Worst total about 9.6 ms (budget 20 ms).
  - Pack load + inflate + warm-up: 26–79 ms (telemetry card, same session).
  - Python ↔ TS parity: `vp test` replays all golden vectors (6 synthetic cases + 11 real-pack cases); depths and probabilities are within tolerance, and route nodes, edges, zones and statuses are identical.
- Pack sizes 0.81–2.27 MB (budget 5 MB, enforced in `engine.finalize` and `tests/test_engine.py`).
