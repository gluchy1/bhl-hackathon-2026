# Idea test: floodmap (near-real-time Sentinel-1 flood-extent map)

Status: 2026-12-05, research input only, **not a team decision and not an approved claim**. Every number below comes from `uv run --locked python -m demo_api.analyses.floodmap.backtest` (run from `examples/demo-starter`) on real public data, one flood scene. Before any number goes into a pitch it must be copied into `solution/docs/data.md`.

**Question:** should we build our own Sentinel-1 before/after change-detection flood map (optionally packaged for offline use) when Copernicus EMS and GFM already publish flood maps for free?

**Verdict: no-go**, both standalone and as an add-on to Handoff. The candidate failed the pre-registered accuracy gate G1 by a wide margin (IoU 0.20, false-dry 78 %). It passed G2 (it is not worse than GFM) and G3 (latency). Weighted score: **31/100**.

## Pre-registered Go/No-Go (written in the backtest docstring before the first run)

Go needs G1, G2 and G3:

- **G1 accuracy:** candidate IoU vs the EMS delineation ≥ 0.50 **and** false-dry rate ≤ 30 %. False-dry = share of EMS-flooded pixels that the map shows as dry, which is the dangerous error.
- **G2 vs the free product:** IoU ≥ GFM IoU − 0.05 **and** false-dry ≤ GFM false-dry + 5 pp.
- **G3 latency:** the earliest possible own product (CDSE GRD publication + 15 min processing, an assumption) is ≥ 60 min earlier than GFM's `processing:datetime` for the same scene.
- **G4 (add-on fit, info only):** the packed AOI mask is ≤ 2,953 B, which is one binary QR v40.

Changes after the first run: I added one info-only row, "post-hoc: water < −18 → −15 dB", to see whether the threshold explains the misses. It never counts for the gate. The gate itself was not changed.

## A. Can it work? (mechanism, `examples/demo-starter/src/demo_api/analyses/floodmap/`)

Yes, mechanically. The code is **stdlib only** and adds no dependencies [verified in code/data]:

- **`mechanism.py`** holds the textbook rule: a pixel is new water when VV after < −18 dB, VV before ≥ −18 dB and the drop is > 3 dB. 4-connected patches under 3 px are removed as speckle.
  - It also computes IoU, false-dry and false-wet.
  - `pack()` produces an offline product: run-length encoding, varints and zlib. The 20 × 18 km Nysa mask packs to **3,216 B**.
- **`fetch.py`** downloads EMS, GFM (via STAC), the EMS activation record and the CDSE catalogue times.
  - It converts the Sentinel-1 VV dB GeoTIFFs with **rasterio, run in a throw-away `uv run --with rasterio` overlay**, so `uv.lock` is untouched.
  - The Sentinel-1 rasters themselves need a CDSE account (Sentinel Hub Process API).
  - In this run, the before (2024-09-03 05:01 UTC) and after (2024-09-15 05:01 UTC) VV rasters came from an **independent prior run (same method)**.
- **Integration note:** `mise run check` passes except `tests/test_backtest_all.py`, which requires every `*/backtest/__main__.py` to be registered in `backtest_all.SUITES`. That one-line registration is a shared file and is left for integration.
- The backtest runs in **< 1 s**. Without data it prints `SKIPPED` and the fetch command.
- **Tests** (`tests/test_floodmap.py`, 5 green): determinism on an 8 × 6 synthetic scene, a permanent lake that is not flood, speckle removal, an honest miss (a flooded street that stays bright through double bounce counts as false-dry), the pack round-trip, and the skip path.

The whole spike took about 1 h. Building the mechanism is not the problem.

## B. Backtest: September 2024 flood, EMSR756 AOI03 (Nysa)

**Data provenance and licences** (all fetched 2026-12-05):

| Input | Source | Licence / attribution |
|---|---|---|
| Truth: EMS EMSR756 AOI03 `observedEventA` (655 polygons) and `areaOfInterestA` | `rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/…_v1.zip` | © European Union, Copernicus EMS; free use with attribution |
| EMS release times | EMS dashboard API, `public-activations/?code=EMSR756` | same |
| GFM ensemble flood extent, exclusion mask, reference water (3 scenes 2024-09-15 05:00:59–05:01:49) | EODC STAC `stac.eodc.eu/api/v1/collections/GFM` | Copernicus GFM, free and open (Copernicus data policy) |
| Sentinel-1 GRD publication times | CDSE OData catalogue | Copernicus data policy |
| Sentinel-1 VV σ⁰ (dB), 20 m, UTM 33N | CDSE Sentinel Hub Process API, via an independent prior run (same method) | "Contains modified Copernicus Sentinel data 2024" |

Raw downloads (~60 MB) stay in the ignored `data/floodmap/`.

**Area.** Bbox 17.25–17.55 E, 50.42–50.58 N (Nysa town and the Nysa Kłodzka valley), clipped to the EMS AOI. Permanent water (GFM reference mask) and pixels without data on both dates are excluded. That leaves **271 km² valid, of which 6.36 km² are EMS-flooded**.

**Important caveat:** EMS drew its delineation **from the same Sentinel-1 image**, semi-automatically. It is an expert reference, not independent ground truth, and it shares SAR's blind spots. True false-dry rates against water on the ground are therefore *at least* those shown here.

**Accuracy vs EMS (pixels, 20 m)** [verified in code/data]:

| Method | IoU vs EMS | false-dry | false-wet | mapped km² | EMS km² |
|---|---|---|---|---|---|
| **change (candidate)** | **0.20** | **78%** | 28% | 1.91 | 6.36 |
| GFM ensemble (free) | 0.13 | 86% | 8% | 0.93 | 6.36 |
| after-only threshold (simplest alternative) | 0.20 | 77% | 37% | 2.36 | 6.36 |
| post-hoc: water < −15 dB (info, not gated) | 0.39 | 50% | 37% | 5.11 | 6.36 |
| prior run, same method (info) | 0.21 | 78% | 27% | 1.96 | 6.36 |

**Latency for the same scene** [verified in code/data]:

| Product | ready (UTC) | hours after image |
|---|---|---|
| GRD on CDSE (input) | 2024-09-15 05:46:50 | 0.8 |
| own change map (est. +15 min) | — | 1.0 |
| GFM processed | 2024-09-15 08:05:49 | 3.1 |
| EMS expected | 2024-09-15 14:23:00 | 9.4 |
| EMS delivered | 2024-09-15 23:58:16 | 19.0 |

EMS was activated on 13 Sep at 12:50 UTC.

**Gate: G1 FAIL, G2 PASS, G3 PASS, G4 FAIL (3,216 B > 2,953 B). Verdict from the gate: NO-GO.**

**Reading the results:**

1. **SAR thresholding misses most of the flooded area that EMS analysts mapped.** Of 12,458 missed pixels, 11,378 (91 %) stayed above −18 dB after the flood. The median VV inside EMS flood is −16.3 dB. These are shallow, vegetated or urban water, or areas where EMS generalised its polygons. Only 386 missed pixels fall in GFM's exclusion mask, so GFM does not even flag them as "cannot see" [verified in code/data].
2. **Even tuning the threshold after the fact fails G1** (0.39 IoU, 50 % false-dry), at the price of 37 % false-wet. A map that shows half the flood as dry is unsafe for any "is it wet here?" decision.
3. **Beating GFM here is not an achievement.** GFM is also poor on this scene (86 % false-dry), but it is *more conservative* (8 % false-wet). Neither automated product reproduces the expert map. The value EMS adds is analyst work, not the algorithm.
4. **The latency edge is real but small in practice.** About 1 h vs GFM's 3.1 h and EMS's 19 h. But the edge exists only because GRDs land on CDSE ~47 min after acquisition, and our 15 min processing time is an assumption. In 2024 only Sentinel-1A was flying (S1C launched Dec 2024), so the next pass over Nysa came about 1.5 days later (16 Sep 16:52). A 2 h head start once every 1–2 days does not change a decision cycle.
5. **Honest limits:** one scene, one AOI, a reference that is not independent, 20 m pixels, and a single fixed threshold. The independent prior run reproduces the candidate within 0.01 IoU, so the result is not an implementation bug.

## C. Evidence and usefulness

Research by a sub-agent, sources linked; I re-checked the STAC and EMS times in code.

- **Who used satellite flood maps in 2024 and how fast:**
  - CBK PAN sent ICEYE (commercial SAR) data "every few hours" from 13 Sep to the State Fire Service, crisis centres, IMGW and water authorities [confirmed in source: [Interreg](https://www.interreg-central.eu/news/cbk-pan-localiences-project-partner-supports-emergency-services-in-the-fight-against-the-flood-in-poland)].
  - IMGW received ICEYE flood extents from the evening of 14 Sep, about 2–3 h after each pass [confirmed in source: [TVN24](https://tvn24.pl/opole/powodz-2024-mapa-pochodza-z-satelitow-radarowych-obserwujacych-ziemie-st8090644)].
  - The GUGiK geoportal crisis module showed ICEYE from 16 Sep and EMSR756 from 20 Sep [confirmed in source: [geoportal](https://www.geoportal.gov.pl/aktualnosci/biezace-dane-powodziowe-z-programu-copernicus-dostepne-w-module-zarzadzanie-kryzysowe-w-serwisie-www-geoportal-gov-pl/)].
  - So near-real-time SAR extents **already reached** Polish crisis staff in 2024, faster and at a higher revisit than one Sentinel-1.
- **The documented gap is access, not the algorithm.**
  - NIK D/25/507 (RCB findings): RCB's flood-area maps were made once a day from administrative reports, not satellites. RCB had **no Copernicus account**, and its deputy director said one would have helped [confirmed in source: [NIK PDF id0, p. 11, 21](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf)].
  - Fixing that is an onboarding and dissemination task. Our own mapper does not solve it.
  - I found **no documented case where a satellite flood map changed, or would have changed, a specific decision** [unverified: main NIK summary not read].
- **EMS coverage of the named towns** [confirmed in source: [EMS API](https://mapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=EMSR756), verified in code/data for AOI03]:
  - AOI03 Nysa: image 15 Sep 05:01, product 23:58.
  - Lewin Brzeski: no AOI of its own. It falls inside AOI06, first product 19 Sep 03:53, from a Sentinel-2 image of 18 Sep.
  - Kłodzko: a grading map only, 24 Sep.
- **Revisit gaps:** Sentinel-1 passes over Nysa were 13 Sep 05:17, 15 Sep 05:01, 16 Sep 16:52, then 18 Sep [confirmed in STAC metadata]. There was no pass on 14 Sep, the day the Nysa Kłodzka valley rose, and none on 17 Sep. Only S1A was flying in 2024 [hypothesis, not re-checked]. That gap, not processing time, limits any Sentinel-1 product.
- **GFM in practice:**
  - The target is ≤ 8 h, for scenes that reach the hubs within 5 h [confirmed in source: [GFM manual](https://elib.dlr.de/196316/1/gfm_pum_v20231005_compressed.pdf)].
  - The `processing:datetime` stamps are 2.3–4 h after acquisition. The STAC records were re-created in Oct–Nov 2024, so whether users could get the maps that fast in real time is a [hypothesis].
  - A German Federal Institute of Hydrology (BfG) talk on the 2024 Odra flood: GFM was "partly better than Rapid Mapping" but missed flooding, and "no marked flood doesn't mean no flood" [confirmed in source: [talk](https://global-flood.emergency.copernicus.eu/media/events/8/mechernich_silke_herrmann_ulrich_globalflood25_gfm-performance-of-gfm-odra-flood.pdf)]. That matches our 86 % false-dry.
- **Known failure modes:** our misses are 91 % "not dark after" pixels [verified in code/data]. The causes (urban double bounce, flooded vegetation, wet soil) are the standard explanation [hypothesis for this scene].

## D. Novelty vs real products

- **Copernicus EMS rapid mapping:** expert delineation, free, 3–19 h from image to release in EMSR756. It is requested by the State Fire Service (via its national rescue coordination centre, KCKRiOL) [confirmed in source].
- **Copernicus GFM:** automatic, global, every Sentinel-1 scene, ensemble of three algorithms, exclusion and likelihood layers, STAC/WMS, free. Same input as ours and the same latency class [confirmed in source + verified in code/data].
- **ICEYE** (commercial SAR constellation): flood extent and depth, buildings affected, multiple passes per day. Delivered to Polish agencies in 2024 [confirmed in source: [ICEYE](https://www.iceye.com/solutions/storm-boris-september-2024)].
- **ASF HyP3 / HydroSAR:** open-source, per-scene 30 m water extent (HYDRO30) [confirmed in source: [GitHub](https://github.com/HydroSAR/HydroSAR)].
- **Google Flood Hub:** covers Poland with forecasts; inundation maps exist only for some gauges [confirmed in source; Polish inundation coverage unverified].
- **Offline/packaged:** EMS publishes a full product ZIP per activation ([EMSR756_products.zip](https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/EMSR756_products.zip)) that can be pre-downloaded. Whether it has print-ready PDFs for offline field use is a [hypothesis]. A cached raster or PDF on a tablet already gives "offline flood map" with no new code.
- **What is left [hypothesis]:** a 2 h head start over GFM once per 1–2 days, with worse safety than EMS. A juror can name a free substitute (GFM) instantly. This is the "known tool re-skinned" anchor.

## E. Fit with Handoff and the pre-existing-work rule

- **It dilutes Handoff.**
  - It adds a second, safety-negative surface: a map that is 78 % false-dry says "dry" where people stand in water.
  - It needs CDSE credentials, a raster stack and online access at the moment the image arrives. That is the opposite of the offline story.
  - It moves the pitch from "the report arrived and was acknowledged" to remote sensing, where GFM, EMS and commercial SAR already own the field.
- **The packaging part does not fit Handoff's QR path either:** 3.2 kB per 20 × 18 km area is more than one QR v40. It would need a file or Bluetooth transfer.
- **The only sliver that fits:** Handoff can carry a *reference* to an already-published map ("EMS EMSR756 AOI03 v1, 15 Sep 05:01, observed flood near X") or a human-observed "street flooded, seen 14:20" report. Both are just handoff payloads; neither needs our own mapper.
- **Pre-existing-work rule** (`prep/event.md`, §3 ust. 2–4):
  - The solution must be built during the 24 h event, and private pre-built solutions are prohibited.
  - The thresholding rule is a public textbook method, so re-implementing it at the event is legitimate. Our spike is 150 lines of stdlib.
  - Code any team member wrote before the event may not be reused unless it is public and disclosed to the organizers and mentors in advance.
  - Using a pre-existing tool only to produce a *comparison number* in research (as here, "independent prior run") is not part of the solution. If we ever showed such a number publicly, the source would need disclosure.
  - Net: building our own mapper during the event is allowed, but it is exactly the kind of feature where a judge may ask "did you bring this with you?". That is one more reason not to headline it.

## F. Score (rubric: `prep/research/06-judging-fit.md` §4)

| Criterion (weight) | Score 0–5 | Why |
|---|---|---|
| Innovation (.30) | 1 | Known tool re-skinned. GFM and EMS publish the same product for free; our map is not more accurate than EMS and is only 2 h faster than GFM |
| Resilience / theme (.20) | 1.5 | Needs network and a CDSE account when the image arrives. Only the *display* of a pre-packed 3 kB mask works offline |
| Practicality (.20) | 1.5 | The user (crisis staff, PSP) gets EMS/GFM already; a 78 % false-dry map is unsafe for the "is it wet?" decision |
| Design (.20) | 2 | A map overlay is easy to show, but it needs explanation (SAR, false-dry), and the dangerous error is invisible |
| Completeness (.10) | 2.5 | Real backtest, tests green, skip path; no UI, and the S1 fetch needs credentials |
| **Weighted ×20** | **31/100** | (0.30·1 + 0.20·1.5 + 0.20·1.5 + 0.20·2 + 0.10·2.5) × 20 |

Gate result: G1 FAIL, G2 PASS, G3 PASS → **NO-GO**. As an add-on to Handoff: **no-go**. Use a human-observed flood report, or a link to the EMS/GFM map, as a Handoff payload instead.
