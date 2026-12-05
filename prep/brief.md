# Product Brief

## Goals

- **Product:** B2B2B Offline Flood Engine SDK. An embeddable, on-device flood-field forecast (`P10/P50/P90` depth, `p_flood`, `UNCERTAIN`) and a flood-aware, time-aware 3-zone A\* router. It runs 100% offline from a `< 5 MB` `RegionPack`.
- **Buyer (B2):** navigation, TMS and fleet-telematics platforms that embed the SDK. **End users (B3):** logistics, courier and field-service fleets (dispatchers and drivers), who decide "which route do we send this vehicle on in the next 0–24 h, given this vehicle's wading depth?" when the network may be down.
- **Demo:** a 100% offline map sandbox (developer/operations look, no alarm banners) with 3 real packs: `nysa-2024`, `krapkowice-2024` (EMSR756 hindcast, cross-validated) and `warszawa-powisle` (zero-shot). It shows baseline shortest A\* vs flood-aware A\* in one click per preset corridor.
- **Evidence:** a pre-registered, leak-free backtest on real 2024 data (`mise run backtest`, results in `solution/docs/data.md`). Only numbers from there go into the pitch.

## Invariants

| Priority | Invariant | Verification |
|---|---|---|
| P0 | 100% offline: after one online visit the app works in airplane mode, including after a hard reload; zero runtime requests to tile servers or APIs | `mise run preview` + DevTools offline + reload; no external URL in `solution/web/src` |
| P0 | On-device inference: flood field + A\* `< 20 ms` per update on a laptop browser | SDK telemetry card (`computeMs`, `routeMs`); vitest timing smoke |
| P0 | Deterministic Python ↔ TypeScript parity: depths within `< 1e-4 m`, identical A\* paths and statuses | `solution/tests/fixtures/golden_vectors.json` in pytest and vitest |
| P0 | Explicit refusal states: `NO_SAFE_ROUTE` when start/goal are cut off; `UNCERTAIN` on stale, missing or out-of-range gauge data; never the word "safe" | Unit tests + UI states |
| P0 | Safety: flood-aware A\* sends no more trips through observed water than the static-ISOK baseline (pre-registered gate G1) | `mise run backtest` |
| P1 | No truth leakage: calibration is fit on one AOI and scored on the other; the engine API cannot read EMS layers | Backtest folds + `test_no_truth_access` |
| P1 | End-to-end demo path works on local laptops without manual patching | `mise run check` + smoke run |

## Approved claims

| Claim | Source / Command | Verified date |
|---|---|---|
| Out-of-sample (Nysa ↔ Krapkowice, EMSR756 2024): flood-aware A\* routed `0/120` test trips through observed water (naive A\* `28/120`, static ISOK `1/120`); needless cut-offs `72/120` vs `98/120` for static ISOK | `cd solution && mise run backtest` → [data.md](../solution/docs/data.md) | 2026-12-05 |
| With only data available at 05:01 UTC, the gauge-only threshold rule flagged `0/44` flooded road edges; the engine flagged `36/44` (CAUTION or BLOCKED) | same | 2026-12-05 |
| Known misses: cell CSI `0.025` vs `0.241` (ISOK), blocked precision `5.1%` vs `8.3%`, `19%` of network length over-closed, `7` of `8` missed flooded edges are bridges | same | 2026-12-05 |
| RegionPacks `0.81–2.27 MB` (budget 5 MB) | `solution/demo-data/packs/*.json` | 2026-12-05 |
| Browser TS SDK offline (Service Worker, production build): flood field + naive and flood-aware A\* at most about `10 ms` per update on a laptop (budget 20 ms); TS output matches the Python golden vectors | SDK telemetry card; `cd solution && mise run test` → [data.md](../solution/docs/data.md#latency-and-size) | 2026-12-06 |
| Poland has `888` general hospitals (`159,900` beds) + `231` day hospitals (as of 31.12.2024) | GUS via [BazyB2B](https://www.bazyb2b.pl/baza-szpitali) | 2026-12-05 |
| Avg Polish hospital uses `500–1,000 MWh/yr` (large up to `3,000 MWh/yr`); electricity reaches ~`7%` of hospital budget | [RodoDlaPacjenta](https://rododlapacjenta.pl/odnawialne-zrodla-energii-w-sluzbie-zdrowia-jak-szpitale-moga-zredukowac-koszty-energii), [UN GCNP](https://ungc.org.pl/wp-content/uploads/2023/05/Raport_UN_GCNP_Zielone_szpitale.pdf), [Money.pl](https://www.money.pl/gospodarka/maksymalna-cena-pradu-nie-uratuje-czesci-szpitali-sa-skazane-na-gest-sprzedawcow-energii-6822199579495232a.html) | 2026-12-05 |
| Poland KSC/NIS2 amendment sets `2027-04-03` implementation deadline for key/important entities (incl. healthcare) on cybersecurity obligations (SZBI, incident reporting); manager fines (capped at `100%–300%` pay) apply from ~`2028-04` | [gov.pl Cyfryzacja](https://www.gov.pl/web/cyfryzacja/nowelizacja-ustawy-o-krajowym-systemie-cyberbezpieczenstwa-ksc---obowiazki-podmiotow-kluczowych-i-waznych), [Lege Artis](https://czasopismo.legeartis.org/2026/04/odpowiedzialnosc-kierownika-podmiotu-kluczowego-waznego-nis2-ustawa-krajowym-systemie-cyberbezpieczenstwa/) | 2026-12-05 |
| Program OLiOC allocates `16.7 mld zł` (2025) + `17.2 mld zł` (2026) = `33.9 mld zł` (`>= 0.3%` PKB/yr) | [Gov.pl KGPSP](https://www.gov.pl/web/kgpsp/rzad-przyjal-program-ochrony-ludnosci-i-obrony-cywilnej-na-lata-2025-2026) | 2026-12-05 |
| Iberian Blackout (2025-04-28): peer-reviewed finding of no large-scale hospital contingency plan (excess-death figure removed: 95% CI includes 0) | [Medica Tradefair](https://www.medica-tradefair.com/en/media-news/spheres-of-medica-magazine/medtech-devices/power-security-hospitals), [Eurosurveillance](https://www.eurosurveillance.org/content/10.2807/1560-7917.ES.2025.30.26.2500405) | 2026-12-05 |
| NIK 2024 flood audit (`D/25/507`): identical RCB alerts across `11` voivodeships (11–15.09.2024), premature LSOP shutdowns, Stronie Śląskie breach not forwarded to RCB | [NIK](https://www.nik.gov.pl/aktualnosci/zarzadzanie-kryzysowe-w-czasie-powodzi-do-poprawy.html) | 2026-12-05 |
| MSWiA / CBZC 2024 flood fraud & disinfo: `117` fake fundraisers + `34` disinformation accounts | [TVN24](https://tvn24.pl/polska/nie-dajmy-sie-oszukac-apel-sluzb-st8102309) | 2026-12-05 |
| NIK hospital power audit (`P/25/057`): `15` hospitals all had generators (`13` with UPS), `8` lacked written equipment operating instructions, `7` had generator capacity above total demand | [NIK](https://www.nik.gov.pl/plik/id,31798,vp,35005.pdf), [Bankier](https://www.bankier.pl/wiadomosc/Szpitale-maja-agregaty-ale-czy-maja-procedury-NIK-wytyka-bledy-9104642.html) | 2026-12-05 |
| USK Wrocław (2026-03): flooded transformer kept hospital on emergency power + `3` RARS reserve generators for ~`2` weeks | [RMF24](https://www.rmf24.pl/regiony/wroclaw/news-wroclawski-szpital-dwa-tygodnie-po-awarii-wraca-normalne-zas,nId,8072545) | 2026-12-05 |
| Mastercard Europe offline card rollout: bank-set caps up to `€200`/tx (new cards from Feb 2027, terminals from May 2027) | [The Paypers](https://thepaypers.com/payments/news/mastercard-expands-offline-payments-across-europe) | 2026-12-05 |
| Offline-first frameworks lack semantic/context-aware conflict reconciliation; emergency P2P broadcasts require extreme payload compactness | [MDPI 2026](https://www.mdpi.com/1999-5903/18/4/180), [IETF OEPB 2026](https://datatracker.ietf.org/doc/draft-sharma-oepb/00) | 2026-12-05 |
| Polish CER act (Dz.U. 2026 poz. 815) transposes Directive 2022/2557: critical entities incl. healthcare do a risk assessment within `9` months of listing, measures within `3` months, audit every `3` years; fines `15,000–150,000 zł` | [Dziennik Ustaw PDF](https://dziennikustaw.gov.pl/D2026000081501.pdf) (art. 6zt, 6zz, 6zzr) | 2026-12-05 |
| Kogito Ventures invests `0.5–2M PLN` (up to `4M PLN` follow-on) in early-stage B2B SaaS / Enterprise / Industry 4.0 | [Startup Poland](https://startuppoland.org/fundusz/kogito-ventures) | 2026-12-05 |

## Decisions

| Date | Decision | Rationale / Dropped alternative |
|---|---|---|
| 2026-12-05 | **Direction locked: B2B2B Offline Flood Engine SDK + 3-zone time-aware A\*** (`solution/` is the only build target; branch `feat/offline-flood-engine-sdk`). The team overrides the judge's Handoff recommendation. | Pre-build audit: (1) D8 HAND on a 30 m DSM breaks on buildings and bridges, so we use REM + priority-flood spill level (hydraulic connectivity); (2) the floodroute "gauge blind" result is partly a daily-mean artifact, so stage, trend and data age are inputs and the IMGW timing regimes are reported separately; (3) ISOK becomes a soft CAUTION penalty that can never cut a route off (it caused 45/80 needless cut-offs as a hard rule); (4) GFM at 05:01 is the same SAR scene as the EMS truth, so it is only a flagged, one-sided ablation; (5) the open EGMS mirror has no Polish data, so the field stays optional. Dropped for good: Handoff/Pokwitowanie, Pieczęć, LifeClock (all), TarczaPass, PulseGrid, AegisDispatch, B2C alert apps, crisis-HQ panels, CER/hospital/A4 reports, shelter maps, citizen reports, anti-disinformation, QR/CRDT/Ed25519, blockchain ([archive](archive/README.md)). |
