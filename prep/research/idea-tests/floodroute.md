# Idea test: FloodRoute (flood-aware road passability / navigation)

Status: 2026-12-05, research input only, **not a team decision and not an approved claim**. Every number below comes from `uv run --locked python -m demo_api.analyses.floodroute.backtest` on real public data (one flood snapshot). Before any number goes in a pitch it must be copied into `solution/docs/data.md`.

**Question:** does labelling road segments passable / risky / flooded, and routing around them, add value beyond a flood-extent map?

**Verdict: no-go.** It fails both as a standalone idea and as an add-on to Handoff. The gauge-driven candidate failed the pre-registered gate (G1, G3 and G4 failed; G2 passed). Weighted score: **47/100**.

## Pre-registered Go/No-Go (written before the first run, in the backtest docstring)

The gate applies to the **gauge as-of-T** method, pooled over both AOIs:

- **G1 safety:** false-passable segments ≤ static ISOK, and ≤ 50 % of naive.
- **G2 over-closure:** length of road closed although it was dry ≤ 10 % of the network.
- **G3 routing:** OD routes that cross flooded segments ≤ 50 % of naive, and needless cut-offs ≤ 10 % of pairs. A needless cut-off is a pair the method makes unreachable although the observed-extent graph still connects it.
- **G4 value beyond a static map:** dry length closed ≤ 75 % of static ISOK, at G1-level safety.

Go needs all four. If only the leaky "same-day" variant passes, that is reported but does not count as a go.

Changes after the first run (the gate itself was not changed):

1. ISOK zone classes now come from the scenario text. The WFS reports the 0.2 % scenario as `probabilityOfOccurrence = 0.02`, and the embankment-failure scenario as `0.01`. The first run had therefore mislabelled zones. The fix made the baselines tighter, not looser.
2. I added the info-only rows "bridges open" and "ISOK+breach".

## A. Can it work? (mechanism, `examples/demo-starter/src/demo_api/analyses/floodroute/`)

The code uses only the Python standard library, so it adds no dependencies [verified in code/data]:

- `geo.py` burns the EMS and ISOK polygons into a 10 m raster using even-odd filling, so holes are kept. It then splits OSM ways into segments between junctions.
- `model.py` holds the closure rules, a Dijkstra router and the metrics.
- `fetch.py` downloads all inputs and prepares them in about 4 s.
- The backtest runs in about 2 s.

The five methods:

| Method | Rule |
|---|---|
| naive | everything open |
| static ISOK | segment in the Q1 % or Q0.2 % hazard zone → closed |
| gauge as-of-T (candidate) | IMGW gauge level activates zones: below warning → none; warning..alarm → Q10 %; alarm..alarm+100 cm → +Q1 %; above that → +Q0.2 %; no reading → all zones |
| gauge same-day | same rule fed the 15 Sep daily mean. This is **leaky**: the value includes hours after the image, and stands in for a live 10-minute reading |
| observed extent | close exactly what the satellite saw. This is the "flood-extent map" upper bound |

"Risky" and "flooded" both close a segment, because a needless detour costs less than a missed flooded road. No segment is ever labelled "safe"; an open segment means "no signal in our data".

I skipped the HAND/DEM rule. No DEM was cheap to get without new dependencies, and earlier research (floods-navigation.md §2) found HAND under-predicts extent. Building the mechanism is cheap: one person could do it in about 6 h. That is not the problem.

## B. Backtest: September 2024 flood, EMSR756 AOI03

**Data provenance and licences (all fetched and verified 2026-12-05):**

- **Truth:** Copernicus EMS EMSR756 AOI03 `observedEventA`, a Sentinel-1 image from **2024-09-15 05:01 UTC** with 655 polygons. Attribution: © European Union, Copernicus EMS. I did not find an explicit licence page.
- **Hazard zones:** ISOK MZP via the INSPIRE WFS (Wody Polskie, CC BY 4.0). Only version 1.1.0 works; 2.0.0 returns a server error.
- **Gauges:** IMGW daily archive `codz_2024.zip`, used with attribution. Warning and alarm thresholds come from the live IMGW API as of 2026-12-05 and may differ from 2024.
- **Roads and POIs:** OSM via Overpass, ODbL. This is **today's** network, not the 2024 one.

Raw data (~80 MB) stays in the ignored `data/floodroute/`. The backtest prints "SKIPPED" plus the fetch command when that folder is absent.

**AOIs.** Both lie inside AOI03, which is the only AOI with a delineation near the peak. The Kłodzko, Lewin Brzeski and Głuchołazy areas only have grading products from 23–25 Sep.

- **Nysa** (17.25–17.55 E, 50.42–50.58 N): 3,659 segments, **17 flooded at image time**.
- **Krapkowice / Odra** (17.80–17.99 E, 50.33–50.50 N): 1,951 segments, **26 flooded**.

Gauge daily means (cm) [verified in code/data]:

| Gauge (warning/alarm) | 13 Sep | 14 Sep | 15 Sep | 16 Sep |
|---|---|---|---|---|
| Nysa (380/450) | 186 | **316** | 595 | 616 |
| Krapkowice (340/450) | 218 | **278** | 520 | 643 |

**Time mismatch.** The image was taken at 05:01 on 15 Sep, and only daily means exist for 2024 (there is no hourly archive). The last reading known at image time is therefore the 14 Sep mean, and it was **below warning on both rivers**. The 15 Sep mean includes the rest of that day, when the water rose.

**Lead time cannot be validated.** "Hours until a segment floods" cannot be tested with one satellite snapshot and daily gauges, so I did not test it.

**Segments (pooled, n = 5,610 segments, 43 flooded):**

| Method | flooded | closed | FALSE-PASSABLE | recall | precision | over-closure (km, % network) |
|---|---|---|---|---|---|---|
| naive | 43 | 0 | 43 (100%) | 0% | 0.0% | 0.0 km (0.0%) |
| static ISOK | 43 | 383 | 8 (19%) | 81% | 9.1% | 55.7 km (5.8%) |
| static ISOK+breach | 43 | 422 | 8 (19%) | 81% | 8.3% | 68.8 km (7.2%) |
| **gauge as-of-T** | 43 | 0 | **43 (100%)** | 0% | 0.0% | 0.0 km (0.0%) |
| gauge same-day (leaky) | 43 | 335 | 11 (26%) | 74% | 9.6% | 50.5 km (5.3%) |
| observed extent | 43 | 43 | 0 (0%) | 100% | 100.0% | 0.0 km (0.0%) |
| static ISOK, bridges open | 43 | 335 | 12 (28%) | 72% | 9.3% | 54.1 km (5.7%) |
| gauge same-day, bridges open | 43 | 289 | 15 (35%) | 65% | 9.7% | 48.9 km (5.1%) |

**Routes (80 responder → school pairs, 40 per AOI, seeded sample):**

Responders are hospitals, clinics, fire stations, police and town halls from OSM. Schools stand in for shelters.

| Method | pairs | through flooded | unreachable | needless cut-off | mean detour (reached) |
|---|---|---|---|---|---|
| naive | 80 | 15 | 0 | 0 | +0.0% |
| static ISOK | 80 | 0 | 48 | 45 | +10.4% |
| static ISOK+breach | 80 | 0 | 54 | 51 | +2.1% |
| **gauge as-of-T** | 80 | **15** | 0 | 0 | +0.0% |
| gauge same-day (leaky) | 80 | 0 | 48 | 45 | +10.4% |
| observed extent | 80 | 0 | 3 | 0 | +2.5% |
| static ISOK, bridges open | 80 | 0 | 43 | 40 | +3.7% |
| gauge same-day, bridges open | 80 | 0 | 43 | 40 | +3.7% |

**Gate result:**

- **Gauge as-of-T:** G1 **FAIL**, G2 PASS, G3 **FAIL**, G4 **FAIL**.
- **Same-day (leaky, info only):** G1 FAIL (11 vs 8 false-passable for static ISOK), G2 PASS, G3 FAIL, G4 FAIL.

**Reading the results [verified in code/data]:**

1. **At the only moment we can test, the gauge layer is blind.** Both gauges were below warning when the image was taken, while 43 segments were already under water. That puts 15 of 80 responder routes through water, exactly as naive routing does.
2. Even the leaky same-day reading only reproduces the static zone map: Nysa ≥ alarm + 100 cm activates every zone. It is slightly *less* safe than the static map (11 vs 8 false-passable), because at Krapkowice the reading stays below the Q0.2 % activation level.
3. **Zone maps over-close badly where it matters.**
   - Static ISOK cuts off **45 of 80** responder→school pairs that were still connected at image time.
   - The cause is that fire stations and schools sit inside the Nysa town zones, not only bridges: leaving bridges open still leaves 40 of 80 cut off.
   - Precision is about 9 %: 9 of 10 closed segments were dry.
4. The observed extent is the only method that is both safe and useful (0 false-passable, 3 truly cut-off pairs, +2.5 % detour). Two caveats: in 2024 it arrived about **19 h after the image** (EMS delivered it 15 Sep 23:58), and a separate flood-extent mapper already exists. Routing on it is a thin step over the map.
5. **Caveats.**
   - 43 flooded segments is a small number. The image shows the early rising limb: much of Nysa flooded later on 15–16 Sep, so some "needless" closures would have become needed within hours. This works *for* the zone maps, but no test can turn that into a measurable lead-time gain.
   - The OSM network is from 2026.
   - I did not run the optional second truth (Sentinel-1 before/after change detection, independent run): it needs an asynchronous job plus polling, which would exceed the 3-call budget.

## C. Evidence and usefulness

Research by a sub-agent; sources are linked.

- **Who routes in practice:**
  - The ambulance dispatch system (SWD PRM) and the fire-service system (SWD PSP) handle dispatch and incident registration. I found no public documentation of a flood-closure layer in either [confirmed in source: [Dz.U. 2021/829](https://eli.gov.pl/eli/DU/2021/829/ogl/pol/pdf); [kcmrm.pl](https://kcmrm.pl/en)].
  - Drivers were pointed to GDDKiA's 19 111 line and closure lists on Facebook, and to gmina and police pages. Local information "nie zawsze aktualna" ("not always up to date"), because rescue came first [confirmed in source: [otomoto](https://www.otomoto.pl/news/zalane-drogi-gdzie-szukac-aktualnych-informacji)].
- **Scale of road failures:** 74 disruptions on 40 national-road sections. Collapsed or undermined bridges: DK40 Głuchołazy and DK94 Skorogoszcz [confirmed in source: [Sejm committee transcript](https://api.sejm.gov.pl/sejm/term10/committees/NSP/sittings/7/html)]. Daily closures were small: 7 sections and 3 bridges on 17 Sep [confirmed in source: [conadrogach](https://conadrogach.pl/informacje/powodz-aktualna-sytuacja-na-drogach-krajowych-czwartek-19-wrzesnia.html)].
- **Deaths in cars:** one documented death in Nysa. A doctor got out of his car on a flooded street and was swept away [confirmed in source: [se.pl](https://www.se.pl/opole/powodz-w-polsce-zbiera-smiertelne-zniwo-nie-zyje-doktor-krzysztof-kaminski-z-nysy-wracal-z-dyzuru-aa-KFvB-am7D-aw5f.html)].
- **No responder vehicle failed for lack of route information.** I found no documented case. Stronie Śląskie and Lądek-Zdrój were cut off and reached by helicopter or amphibious vehicles. Responders were hampered by the **communications outage**, not by unknown routes [confirmed in source: [forsal](https://forsal.pl/kraj/bezpieczenstwo/artykuly/9605808,kataklizm-w-kotlinie-klodzkiej-stronie-slaskie-i-ladekzdroj-odciete.html)].
- **NIK audit D/25/507** names Wody Polskie documentation, reservoir control, the government crisis centre's (RCB) information picture and the telecom outage. It says **nothing about road-passability information** [confirmed in source: [NIK](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id1~01,typ,kj.pdf)].
- **Gauges fail at the peak:** the Kłodzko gauge was destroyed at about 798 cm [confirmed in source: [rp.pl](https://www.rp.pl/kleski-zywiolowe/art41133291-powodz-w-polsce-nysa-w-klodzku-miala-prawie-8-metrow-czujnik-sie-zepsul)]. A gauge-driven layer goes blind exactly when it is needed. The rule then falls back to "all zones closed", which is the 50 %-cut-off static map.

## D. Novelty vs real products

- **FloodMapp:** forecast depth per road segment, with closures pushed to Waze and Google Maps (Norfolk VA, Australia). It is the closest precedent, but online and commercial [confirmed in source: [Esri](https://esri.com/about/newsroom/?p=567732), [Waze forum](https://www.waze.com/discuss/t/realtime-flood-data-integrated-with-waze-now-live-in-norfolk/264925)].
- **Esri ArcGIS** routes around flooded areas for responders. **HERE** offers a closure feed and emergency-vehicle routing. **TomTom** builds passable-route maps from vehicle probe data, as after Noto 2024 [confirmed in source, vendor material].
- **Google:** Flood Hub covered Poland in September 2024, with no routing. Google Maps added flood alerts and a "report closed road" shortcut in Poland in September 2024 [confirmed in source: [spidersweb](https://spidersweb.pl/2024/09/google-flood-hub-powodz-polska.html), [chip.pl](https://www.chip.pl/2024/09/mapy-google-informacje-o-powodziach)].
- **mObywatel "Alert powodziowy"** shows IMGW warnings with no roads. **ISOK** publishes the hazard maps themselves [confirmed in source].
- **OsmAnd** routes offline and can avoid individual roads, with avoid lists in `.osf` files [confirmed in source: [docs](https://docs.osmand.net/docs/user/navigation/routing/osmand-routing)]. Exporting "roads in zone X" as an avoid list is a few hours of work, and a responder could do it by hand.
- **What is left [hypothesis]:** an offline, precomputed table per gmina: "at level X on gauge Y, these local roads are in the hazard zone". Our backtest shows that this table over-closes about 9:1 and is blind before the gauge crosses warning, so what is left is not worth a pitch.

## E. Fit with Handoff and the pre-existing-work rule

- **Adding a passability layer dilutes Handoff.**
  - It brings a second safety-negative surface: false "passable" here, and AegisDispatch already lost on this kind of error once.
  - It needs a map stack and roughly 80 MB of prefetched data.
  - It moves the pitch away from "the report arrived and was acknowledged".
- **The useful part is already inside Handoff.** A **human-observed** report such as "road X / bridge Y impassable, seen 14:20" is just a handoff payload with a receipt and an overdue ack. That carries the information that worked in 2024 (GDDKiA and gmina closure lists) offline, with accountability, and needs no model. Use a road-closure report as one demo scenario, with no passability prediction.
- **Rules (`prep/event.md` §3 ust. 2–4):** the solution must be built during the 24 h. Private pre-built code is prohibited, and pre-existing *public* own code must be disclosed. Legitimate during the event: a fresh implementation, public datasets (ISOK, IMGW, EMS, OSM) and open libraries. Anything any team member built earlier privately must not be reused.

## F. Score (rubric 06 §4) and verdict

| Criterion (weight) | Score | Why |
|---|---|---|
| Innovation (.30) | 1.5 | Substitutes exist (FloodMapp, Esri, HERE, OsmAnd avoid lists). The gauge layer adds nothing measurable over the static map |
| Theme fit (.20) | 3 | Precomputed offline read layer. No offline write or sync of its own |
| Practical (.20) | 2 | No documented route-information failure in 2024. Cuts off 45 of 80 responder pairs needlessly, or misses 43 of 43 flooded segments |
| Design (.20) | 3 | A map with closures is readable, but "no signal ≠ safe" is hard to show under stress |
| Completeness (.10) | 3 | Spike and backtest run end-to-end on real data; no UI |
| **Weighted ×20** | **47** | 0.45 + 0.6 + 0.4 + 0.6 + 0.3 = 2.35 |

**Verdict: no-go** as a standalone idea, and **no-go** as a passability or routing add-on to Handoff. Keep only the human-reported closure as Handoff demo content.

**Kill reasons:**

1. The gauge candidate was blind at image time: 43 of 43 flooded segments were left passable, and 15 of 80 routes went through water.
2. Static zones over-close: 45 of 80 pairs were cut off needlessly, and only 9 % of closures were correct.
3. The safe method is the observed-extent map, which already exists and arrived about 19 h late.
4. I found no evidence that missing route information harmed responders in 2024. NIK blames communications.
