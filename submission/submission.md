# Hackathon Submission

Confirm submission rules in [event.md](../prep/event.md#logistics) before submitting.

## Submission checklist

- [x] GitHub repo link emailed to `katarzyna.kowalska@best.pw.edu.pl` with subject `[BHL][SW][Startup Tesla]` before **Sat 14:00** (sent 2026-12-05)
- [ ] Project documentation describing used solutions & technologies complete in repo
- [ ] All claims verified against [brief.md](../prep/brief.md#approved-claims) and external sources listed in [data-ledger.md](data-ledger.md)
- [ ] Multimedia presentation emailed to `katarzyna.kowalska@best.pw.edu.pl` before **Sun 12:00** (our target 11:45): subject `[BHL][SW][Startup Tesla]`, deck as PDF or .pptx (no HTML), demo video attached or linked separately in the same email
- [ ] Final code & docs pushed to `main` before **Sun 12:00**

## Project name / one-liner

- **Name:** Offline Flood Engine SDK
- **One-liner:** An embeddable on-device flood forecast plus a flood-aware 3-zone A\* router for navigation, TMS and fleet platforms, running 100% offline from a `< 5 MB` region pack.

## Summary

- **Problem:** in the September 2024 flood the observed flood map (Copernicus EMS) arrived about 19 h after the satellite image, static hazard maps (ISOK) over-close roads, and the network fails exactly when fleets need to re-route.
- **Solution:** a B2B2B SDK. Platforms (B2) embed it for logistics, courier and field-service fleets (B3). From a region pack (Copernicus DEM terrain → relative elevation + spill level, ISOK zones, OSM roads) and a gauge reading, it forecasts the flood field `P10/P50/P90` for `T+0…24 h` and routes each vehicle profile around water at its arrival time, with explicit `UNCERTAIN` and `NO_SAFE_ROUTE` states.
- **Built during the hackathon:** data pipeline for 3 real regions, a Python reference engine, a pre-registered cross-validated backtest on EMSR756 (results: `solution/docs/data.md`), a TypeScript SDK checked against golden vectors, and an offline PWA map sandbox.
- **Results** (pre-registered backtest, AOI-masked Run 1b, out-of-sample Nysa ↔ Krapkowice, EMSR756 2024 field data; [data.md](../solution/docs/data.md)):
  - 0/120 test trips routed through observed water (naive A\* 39/120, static ISOK 1/120).
  - 62/120 needless cut-offs vs 75/120 for static ISOK.
  - With only 05:01 data, flags 39/40 (98 %) flooded road edges inside `EMS_AOI` (gauge-only rule 0/40).
  - Fails the map-accuracy and precision gates (cell CSI 0.021 vs 0.241 for ISOK) and over-closes 14.6 % of the scored network.
  - RegionPacks are 0.81–2.32 MB. In the browser, offline, the flood field plus both A\* runs take at most about 10 ms (budget 20 ms). The TS SDK matches the Python reference on all golden vectors.
- **Next steps:** hourly gauge feeds, more calibration events, a lidar DTM in towns, a native mobile SDK.

## Challenge fit

Software, Cyfrowa Tarcza: offline operation without cloud dependency (P0 invariant), minimal transfer (one pack, zero runtime requests), dynamic routing during outages, and explicit uncertainty instead of false certainty ([event.md](../prep/event.md#judging)).

## Tech stack & external data

Python 3.14 (numpy; rasterio/scipy at build time only), React 19 + TypeScript + Vite+ PWA (Service Worker + IndexedDB), canvas vector map with no tile server. External data: [data-ledger.md](data-ledger.md).

## Demo video / screenshots

- **Video link:** TBD (host externally; never commit raw large videos to Git)

## Team

Copy resolved roles and bios from [team.md](team.md).

## Repository link

- **GitHub:** https://github.com/gluchy1/bhl-hackathon-2026
- Confirm repository visibility and licence before sharing.
