# Methods & Architecture

Locked 2026-12-05 for the B2B2B Offline Flood Engine SDK ([decision](brief.md#decisions)). Earlier multi-idea options (CRDT sync, QR courier, load-shedding solver, Ed25519 vouchers) are retired; see [archive](archive/README.md).

## Locked architecture

Four layers, implemented once as a Python reference (`solution/engine/`) and ported 1:1 to TypeScript (`solution/web/src/sdk/`). Parity is a test, not a promise: `solution/tests/fixtures/golden_vectors.json` must pass in both languages (`< 1e-4 m`, identical A\* paths and statuses).

1. **Static terrain + priors (in the `RegionPack`, built offline).**
   - **REM instead of D8 HAND.** Copernicus DEM GLO-30 is a *surface* model: buildings, trees and bridge decks create fake dams that break D8 flow routing at 30 m. We compute a relative elevation model: `REM = DEM − river surface`, where the river surface comes from OSM river/canal centrelines plus GFM permanent water, smoothed with a low percentile of nearby channel cells (removes bridges and overhanging trees).
   - **Spill level (hydraulic connectivity).** A priority-flood from the channel stores, per cell, the lowest water height at which the cell first connects to the river (`spill ≥ REM`). At runtime a cell floods only if `h ≥ spill`, with depth `h − REM`. This removes "bathtub" false alarms in isolated hollows and lets levee crests visible in the DSM act as barriers, at `O(1)` per cell on the device.
   - ISOK MZP zones as bits (`Q10 / Q1 / Q0.2 / BREACH / DAM`), slope, GFM permanent water and SAR-exclusion masks, OSM roads (bridge flag, class speed), rivers and dykes for offline vector rendering. Optional EGMS vertical velocity (`Int16`, 0.1 mm/yr), absent when no open data covers the region.
2. **Stage forecast + uncertainty (`T+0 … T+24 h`).** `H50(t) = H + rate · τ · (1 − e^{−(age+t)/τ})` (damped trend, so +24 h cannot run away), plus an optional upstream wave `ΔH_up` arriving after `lag_h`. Spread `σ` grows with `age + t` and `|rate|`. Water height above the river is `h_q = k · (H_q − H_ref) / 100`, where `H_ref` is the gauge's pre-event median (Nov 2023–Aug 2024) and `k` is calibrated. Quantiles `P10 / P50 / P90`. The output is `UNCERTAIN` when the reading is stale, missing, or outside the calibrated range.
3. **Light spatial calibration.** A logistic `p_flood` on `clip(h50 − spill)`, ISOK tier bits, the breach scenario and slope, with optional, **one-sided** GFM (SAR may raise risk, never lower it, because SAR misses most urban water). The weights are a small JSON. **Anti-leakage:** fit on one EMSR756 AOI and test blind on the other (Nysa ↔ Krapkowice); zero-shot regions use the mean of the fold weights. The engine API cannot read truth layers (enforced by a test).
4. **3-zone, time-aware A\*.** Vehicle profiles `car 15 cm / van 30 cm / truck 45 cm` (or custom). Each edge is judged at the arrival time `t_arrival(u)`:
   - **BLOCKED** if `depth_p50 ≥ d_crit` or `p ≥ p_block`;
   - **CAUTION** if `depth_p90 ≥ d_crit` or `p ≥ p_warn`, with a ×`penalty` cost;
   - **CLEAR** otherwise ("no signal in our data", never "safe").

   Bridges ignore the cells under the deck until the water exceeds the bridge reserve. The heuristic is `haversine / v_max`, which stays admissible. Explicit `NO_SAFE_ROUTE`. Ties are broken by node index, so Python and TS return identical paths. A naive shortest A\* runs alongside for comparison.

## Stack

- **Data pipeline:** Python 3.14 + `uv`; `numpy` (core); `rasterio` + `scipy` only in the `pipeline` dependency group (windowed COG reads over HTTP, no full-tile downloads). Raw data in ignored `solution/data/`; packs in `solution/demo-data/packs/` (Git LFS), served by the PWA as its public dir.
- **RegionPack format:** JSON with zlib-deflated, base64 typed arrays (`Uint16` REM/spill cm, `Uint8` masks/slope, `Int16` EGMS), a contracted road graph with per-edge cell samples, and vector layers. Budget `< 5 MB` per pack; the browser inflates with the native `DecompressionStream`.
- **Web:** React 19 + TypeScript + Vite+ (`vp`) + Tailwind, 100% static PWA (`vite-plugin-pwa` precache of the bundle and packs, IndexedDB pack cache). No tile server: a canvas map renders the pack's vectors plus the forecast overlay.
- **Tasks:** `mise run dev`, `preview` (production build + Service Worker, for the airplane-mode test), `build-packs`, `backtest`, `fmt`, `test`. Releases: `.github/workflows/release.yml` on `v*` tags attaches packs, the PWA bundle, the backtest report and `SHA256SUMS.txt`.

## Baselines & evaluation

Owned by the pre-registered docstring in `solution/engine/backtest.py`; results in `solution/docs/data.md`. Baselines: B0 naive A\*, B1 static ISOK (Q1 % + Q0.2 % closed), B2 floodroute gauge-only rule, oracle = observed EMSR756. Ablations: no terrain, no connectivity (plain REM threshold), + GFM (same-scene, flagged), + EGMS (if data exists). Inputs are reported under several IMGW timing regimes (strict as-of 14.09 mean, + damped trend, interpolated proxy-live, same-day mean).

## Trade-offs

- **REM + spill vs a hydraulic model (HEC-RAS/LISFLOOD):** minutes to build, runs in milliseconds on a phone, explainable; no momentum, culverts, sewer backflow or dam breaks.
- **30 m DSM vs lidar DTM:** keyless, EU-wide, small; it inflates towns (buildings), so towns under-predict. ISOK priors and the CAUTION zone partly compensate.
- **Soft ISOK penalty vs hard closure:** never cuts a fleet off on a static map alone; the safety gate checks that it does not route more trips through water.
- **Canvas vector map vs map tiles:** zero network at runtime and tiny packs, at the cost of no basemap imagery.
