# Offline Flood Engine SDK

An on-device flood prediction engine with a 3-zone, time-aware A\* router, for navigation, TMS and fleet platforms (B2B2B). After the first load it runs with no network connection. A `RegionPack` (< 5 MB) holds everything the engine needs for one area. The demo is an offline map sandbox (PWA) that uses no tile servers.

- Method: [locked architecture](../prep/methods.md#locked-architecture). Data, backtest and limits: [docs/data.md](docs/data.md). Sources and licences: [data ledger](../submission/data-ledger.md).

## Quick start

```bash
cd solution
mise run dev        # offline map sandbox on http://localhost:5173
mise run preview    # production PWA + Service Worker (reload with the network off)
mise run backtest      # offline, deterministic pre-registered backtest (read-only)
mise run backtest:docs # run backtest and update the AOI-masked block in docs/data.md
mise run test       # pytest + ty + web check/test/build (golden parity)
mise run build-packs  # network: rebuild the 3 RegionPacks and golden vectors
```

The packs in `demo-data/packs/` are stored in Git LFS (`git lfs pull --include "solution/**"`).

## Layout

| Path | What |
|---|---|
| `data_pipeline/` | Keyless fetch (Copernicus DEM, ISOK WFS, EMSR756, GFM STAC, IMGW, OSM Overpass, EGMS probe) and the RegionPack build |
| `engine/` | Python reference engine (`flood`, `router`), cross-fold calibration, the pre-registered `backtest`, `finalize` (packs + presets), `golden` (parity vectors) |
| `web/` | TypeScript SDK (`src/sdk/`) and the offline PWA map sandbox |
| `demo-data/packs/` | `nysa-2024`, `krapkowice-2024` (historical folds with EMSR756 truth), `warszawa-powisle` (zero-shot) |
| `tests/` | Offline pytest suite and `fixtures/golden_vectors.json` (the Python ↔ TS contract) |

## Engine in one paragraph

Gauge stage, trend and data age become a damped stage forecast with P10/P50/P90 quantiles. The forecast is mapped onto a relative elevation model and a priority-flood **spill level**: a cell floods only if water can reach it from the river. That gives a depth field and a logistic `p_flood` using ISOK priors, slope, the levee-breach scenario and optional one-sided Sentinel-1 GFM. The router then classifies each road edge at the time the vehicle would reach it, per vehicle profile (car 0.15 m, van 0.30 m, truck 0.45 m):

- **BLOCKED:** the edge is excluded.
- **CAUTION:** the edge costs ×4.
- **CLEAR:** the edge has no signal.

The router returns `NO_SAFE_ROUTE` instead of a wet route, and `UNCERTAIN` when the input is missing, stale or out of range.
