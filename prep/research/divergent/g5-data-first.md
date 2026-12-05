# G5 — Data/API-first ideas (research 2026-12-05)

Method: 5 parallel research agents (hydro/EO, grid, sensors/telecom, registries/geo, cross-cutting). Facts below were read from live pages/endpoints on 2026-12-05 unless marked *unverified*. Licences/sizes not confirmed are called out; no numbers invented. Each idea ships a **pre-downloaded offline slice** so the demo survives no network.

### 1. Water-to-Door Clock — per-building "hours until the river reaches me", running offline
- Track: sub-challenge 1 (local coordination) / own resilience problem
- User & pain: municipal crisis staff, OSP and residents in river valleys, hours before a flood crest (Sept 2024 Nysa-type event); who to warn first.
- Evidence: IMGW keyless hydro API with `stan_ostrzegawczy`/`stan_alarmowy` thresholds (https://danepubliczne.imgw.pl/apiinfo, checked 2026-12-05); Q10%/Q1% flood-hazard WFS "no conditions of access" (https://wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WFS, maps last updated 2022-09-07).
- Build in 24h: (1) ship IMGW 2024 daily archive + one county's MZP polygons + OSM buildings as PMTiles/JSON; (2) airplane-mode time slider replays 14 Sep 2024 – gauge trend extrapolated to threshold crossing; (3) buildings turn amber/red with "est. hours to alarm level" and print-ready warning list.
- Novelty: closest = mObywatel flood alert (gov.pl, IMGW warnings on a map) and FloodWatch (EU hackathon, retrospective Sentinel-1). Difference: building-level lead time from local gauge trend + official hazard zones, usable offline.
- Resilience: all data is a static slice; trend model is a few lines in the browser; live IMGW poll is optional refresh.
- Wow: a replay of a real Polish flood where houses light up hours before the real crest. · Risk: gauge→building mapping is a heuristic; show as estimate with a range.
- Score: Innovation 4 / Resilience 5 / Practicality 4 / Design 4 / Completeness 4

### 2. Hours of Safety — how long my flat stays livable in a winter blackout
- Track: sub-challenge 4 (survival-time sim) applied to households/care homes
- User & pain: resident or carer at hour 3 of a cold-snap blackout: stay or go to a warming centre?
- Evidence: RMI "Hours of Safety" (https://rmi.org/resources/hours-of-safety-in-cold-weather/) and SINTEF Oslo study (https://sintef.no/en/latest-news/2023/for-how-long-can-you-keep-warm-during-a-power-outage, 2023) are research only; Open-Meteo forecast CC BY 4.0 (https://open-meteo.com/en/terms); PSE already warned of cold-driven grid stress 2026-12-03 (https://xyz.pl/?p=283840).
- Build: (1) pick building era/type preset + 7-day hourly forecast cached per gmina; (2) first-order RC cooling model → time-left bar and "leave by HH:MM" for a warming point; (3) enter two real thermometer readings and the model re-fits. Bonus mode: medicine-fridge clock (vaccine 8 °C guidance, user-set insulin limits).
- Novelty: closest = those research briefs/rule-of-thumb pages ("8–12 h"); no live-forecast, calibratable tool found. Difference: forecast-driven, self-calibrating, offline.
- Resilience: model + forecast cache are local; zero server.
- Wow: a bar that shortens when the forecast drops 5 °C, and re-fits on stage from one thermometer reading. · Risk: TABULA Polish building parameters *unverified* – present ranges, not safety guarantees.
- Score: 4 / 5 / 4 / 5 / 5

### 3. Time to Silence — which areas lose mobile coverage when and where to put a relay
- Track: own problem (comms continuity) feeding sub-challenge 1
- User & pain: neighbourhood coordinators / OSP: base-station batteries last hours, then phones die as a comms tool.
- Evidence: Orange: BTS battery "several to a dozen+ hours" (Telepolis, 2022-10-04); Spain 2025 blackout coverage loss (GSMA/Ookla); UKE publishes one-record-per-BTS permit lists (bip.uke.gov.pl, current file URL *unverified*).
- Build: (1) UKE BTS slice + terrain tiles for one county; (2) hours-since-blackout slider darkens sites by an *assumed, labelled* battery class; (3) tap dead zone → viewshed suggests LoRa/ham relay hilltop + nearest przemienniki, exports offline rally-point sheet.
- Novelty: closest = Meshtastic Site Planner (GPL; no cell data, online) and ITU Disaster Connectivity Map (monitors, doesn't predict). Difference: predicts the loss timeline, then places the fallback relay.
- Resilience: whole app is the fallback-planning tool, fully local.
- Wow: coverage melting away hour by hour, then a relay pin that "heals" the map. · Risk: battery runtimes are assumptions; BTS file access unconfirmed (OpenCelliD CC BY-SA as fallback).
- Score: 5 / 5 / 3 / 4 / 3

### 4. Door-Knock Priority Map — who is probably most exposed to a blackout, per 1 km cell
- Track: sub-challenge 1
- User & pain: OSP/volunteer coordinators in a multi-day outage have no list of where elderly in lift-dependent blocks live.
- Evidence: Eurostat census grid 2021 with 65+ band, V3 dated 2026-05-30 (https://ec.europa.eu/eurostat/web/gisco/geodata/population-distribution/population-grids); GUS 1 km grid (https://geo.stat.gov.pl/atom-web/atom/PD); BDOT10k free for any purpose (https://www.geoportal.gov.pl/pl/dane/baza-danych-obiektow-topograficznych-bdot10/); OSP-in-KSRG list (gov.pl/web/kgpsp/osp-w-ksrg, no coordinates).
- Build: (1) clip 65+ grid + BDOT10k building classes + OSP points to one city; (2) score = 65+ × multi-storey share, nearest OSP by walking distance; (3) "cut power in district" → top-20 red cells, tap Assign → printable street list per team.
- Novelty: closest = HHS emPOWER (US, Medicare claims, ZIP level, online) and UK Priority Services Register (sign-up list). Difference: no register needed – open-data proxy for Poland, offline, ends in team assignment.
- Resilience: static slice; assignments as local state.
- Wow: first open-data vulnerability heatmap for Polish cities, label "proxy, not patient counts". · Risk: proxy may be dismissed as crude; be honest about it.
- Score: 4 / 4 / 4 / 4 / 4

### 5. Grid Stress Compass — 5-day reserve outlook that tells a neighbourhood when to pre-position
- Track: sub-challenge 4 / own problem
- User & pain: building managers, care homes, OSP: no one translates PSE's reserve data into "prepare by Thursday".
- Evidence: PSE open API, keyless, called live 2026-12-05 (`https://api.raporty.pse.pl/api/pk5l-wp`, `kse-load`, `gen-jw`); capacity-market call 2026-12-03 08:00–21:00, longest ever (https://xyz.pl/?p=283840); CERT Polska energy incident report 2025-12-29 (https://cert.pl/en/posts/2026/01/incident-report-energy-sector-2025/).
- Build: (1) cache 2026-11-01→now PSE margin/load/unit data as JSON; (2) airplane-mode replay 1–3 Dec 2026: card amber→red with margin trend; (3) action checklist per role (care home / household) + OSM substation tap showing inferred downstream hospitals/pharmacies.
- Novelty: closest = PSE Energetyczny Kompas (load-shifting nudges, app-only). Difference: crisis-action outlook, role checklists, downstream facility view, offline. Overlap risk: DNHACKS 2026 CONTINUITY (hosted, other regions).
- Resilience: static JSON; PSE says calls don't reach households – framed as stress indicator.
- Wow: real PSE data from three days ago replayed as a live early warning. · Risk: no stage-20 feed exists; don't claim blackout prediction.
- Score: 3 / 4 / 4 / 4 / 5

### 6. GNSS Trust Meter — "can I trust my phone's position right now?"
- Track: sub-challenge 2 (fleet) / 3, as navigation fallback
- User & pain: volunteer drivers/medics in Poland where GNSS jamming is routine (Euronews 2026-08-25: phones, drones, ships "running blind", https://www.euronews.com/2026/08/25/phones-drones-and-ships-running-blind-as-gps-malfunctions-across-poland).
- Evidence: Stanford RFI jamming data CC BY-NC 4.0 (https://rfi.stanford.edu/resources); gpsjam.org (FAQ, no stated download).
- Build: (1) 30-day jamming hexes as GeoJSON on offline tiles; (2) simulated GPS teleport trips an "untrusted" flag (impossible speed/jump); (3) switches to landmark/grid-reference guidance.
- Novelty: closest = GPSJam/Flightradar maps (aviation view, no ground fallback). Difference: ground-level trust state + fallback guidance.
- Resilience: sanity check is local; no network needed.
- Wow: timely, hits the news the jury lives with. · Risk: ADS-B-derived jamming at altitude may not transfer to the ground; say "likely".
- Score: 4 / 4 / 3 / 4 / 3

### 7. Water-Gap Map — who has no water source within carrying distance when pumps stop
- Track: sub-challenge 1
- User & pain: OSP tanker dispatch / gmina HQ when pressure drops in a power cut.
- Evidence: OSM `emergency=fire_hydrant/water_tank/suction_point` (https://wiki.openstreetmap.org/wiki/Poland/Ratownictwo/Po%C5%BCarnictwo); GUS/Eurostat grid as above; BDOT10k water layers.
- Build: (1) osmium-filtered sources + grid cells; (2) walking-distance gap per cell weighted by 65+; (3) drag two tanker points, gap count drops live.
- Novelty: closest = OpenFireMap (hydrants for firefighters, not resident gaps). Difference: demand-weighted gap and placement optimiser.
- Resilience: static slice, local compute.
- Wow: drag-a-tanker interaction with instant coverage change. · Risk: OSM water-source coverage is uneven; no open data on pump electricity dependence.
- Score: 3 / 4 / 4 / 4 / 4

### 8. Corroboration Lens — report cards checked against physical sensors
- Track: sub-challenge 3 (verification)
- User & pain: county HQ dispatcher gets dozens of "river overtopping"/"fire" reports in minutes.
- Evidence: Harris County 311 reports vs gauges, academic only (https://link.springer.com/article/10.1007/s44212-024-00055-7, 2024); IMGW hydro API; FIRMS hotspots need a free MAP_KEY (https://firms.modaps.eosdis.nasa.gov/api/area/).
- Build: (1) 3 offline sample reports; (2) each tagged corroborated / contradicted / no-sensor with sensor age; (3) reconnect → snapshot refresh, tags update. Never auto-suppresses.
- Novelty: closest = research only; no open tool found. Caution: edges toward trust-filtered dispatch – only keep if framed as sensor evidence, not user trust scoring.
- Resilience: station metadata + thresholds shipped locally.
- Wow: "no sensor nearby" shown honestly instead of fake confidence. · Risk: sparse gauges; and overlap with existing team direction.
- Score: 3 / 4 / 4 / 3 / 4

## Discarded ideas and why
- Blitzortung lightning layer: no official API, conflicting licence terms.
- DSO planned-outage radar (Tauron/PGE/Energa/Stoen/Enea): undocumented endpoints, scraping terms unchecked; fixtures-only, weak.
- RCB alerts feed, "Gdzie się ukryć" shelter data (70,000+ sites, no open download), PAA gamma/EURDEP (re-use restricted): no usable open data.
- Shelter-in-place card (smoke+radiation+fire): data/licence patchwork, low wow.
- Sensor-silence outage radar (Sensor.Community): power vs Wi-Fi loss indistinguishable, density unchecked.
- Blind-spot audit (EMSR756/GFM vs hazard maps): retrospective, licence/format unverified; fold in as toggle of #1.
- Headwater rain clock (ECMWF+GloFAS): 5 km cells too coarse for small rivers.
- Flood cut-off list: drifts to routing and flood-layer bulk access unconfirmed.
- Water-supply pump electricity dependence: no open data found.
- Black Marble nightlights: cloud/snow, login unverified.
