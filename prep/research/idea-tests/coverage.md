# Idea test: coverage (terrain-aware emergency radio coverage and relay planning)

**Verdict: no-go, both on its own and as a Handoff add-on. Weighted score 42/100.** The mechanism works and is cheap: a pure-Python DEM link check plus a greedy relay planner over 83 real sites runs in about 6 s. But the 2024 failure it targets was not a coverage failure. Powiat kłodzki already ran a DMR network whose repeaters reached every gmina office. What failed was power and backhaul for the cellular network, plus radio broadcasts that nobody confirmed receiving. That second failure is the problem Handoff already addresses. No public ground truth exists for link success, so no accuracy claim is possible.

Code: `examples/demo-starter/src/demo_api/analyses/coverage/` (`terrain.py`, `fetch.py`, `backtest/`); tests in `examples/demo-starter/tests/test_coverage.py`.
Run from `examples/demo-starter`:

- `uv run --locked python -m demo_api.analyses.coverage.fetch`
- `uv run --locked python -m demo_api.analyses.coverage.backtest`

## Pre-registered gate

This gate was written into the backtest docstring before the first run and was not changed afterwards.

- **G0 ground truth:** at least 30 measured links with coordinates and an open licence, in hilly terrain, and the terrain model beats B1 on them. If this is not met, accuracy is not evaluated and the idea cannot be "go" on its own.
- **G1 decision value:** for LoRa, the terrain model and B1 (rated-range radius) disagree on at least 20% of site pairs within 2R.
- **G2 robustness:** the link verdict agrees on at least 85% of pairs when the DEM is made 2× coarser, and when each site position is moved by one cell.
- **G3 planner:** greedy placement connects all gmina town halls with at least 25% fewer relays than B2 (highest hills first).

## A. Can it work?

Yes, mechanically. It is pure Python with no new dependencies.

- **Link check (`terrain.link`):**
  - the DEM is sampled bilinearly along the path every 30 m;
  - the ray runs over a curved earth (k = 4/3);
  - it also checks 60% clearance of the first Fresnel zone;
  - loss = free-space loss + single knife-edge diffraction (ITU-R P.526 J(v)) at the worst point;
  - a link is "up" when the loss is within the radio's budget.

  This is not ITM/Longley-Rice. Pure-Python ITM exists (`itmlogic`, `pyitm`, both MIT) but was not added, to avoid new dependencies.
- **Relay planner (`terrain.greedy_relays`):** repeatedly adds the candidate hilltop, or linked pair of hilltops, that merges the most groups of sites per relay. Ties are broken deterministically.
- **DEM:** AWS Terrain Tiles (Terrarium PNG, z12, about 25 m), decoded by a 60-line PNG reader and resampled to a 2001 × 3001 lat/lon grid covering powiat kłodzki. Copernicus GLO-30 is the same resolution class, but its COG/DEFLATE-predictor TIFFs would need a decoder or GDAL.

**Honest limits** [verified in code/data]:

- The DEM is bare earth. It has no forest, buildings or masts.
- A single knife-edge underestimates loss over multiple ridges. On PMR, 71% of pairs are modelled "up" even though only 12% have clear line of sight, which is optimistic.
- Radio budgets are datasheet assumptions [hypothesis].

## B. Backtest

**Data provenance and licences:**

| Input | Source | Licence | Committed? |
|---|---|---|---|
| DEM | AWS Open Data Terrain Tiles (Mapzen Terrarium; SRTM/EU-DEM/GMTED mix) | public domain / source attribution (tilezen joerd docs) | no, `data/coverage/` gitignored |
| 83 sites in bbox (13 town halls, 61 fire stations, 9 hospitals) | OpenStreetMap via Overpass, powiat kłodzki | ODbL 1.0 | no |
| Ground truth | **none available** | – | – |

**Baselines:**

- **B1:** rated-range radius ("LoRa does 10 km", "PMR does 3 km"). This is what people plan with today.
- **B2:** relays on the highest hills first.

There is also a B1-style planner: greedy placement on distance-only edges, with its hops then checked against the terrain model.

**Output** (`backtest`, deterministic, about 6 s):

| Radio | pairs ≤2R | terrain up | LOS clear | B1 vs terrain disagree | B1 up / terrain down | B1 down / terrain up | 2× coarse agree | 1-cell jitter agree |
|---|---|---|---|---|---|---|---|---|
| LoRa 869 MHz, 10 m masts, 130 dB, R=10 km | 1500 | 19% | 5% | **26%** | 314 | 77 | 100% | 99% |
| PMR446 handheld 1.5 m, 125 dB, R=3 km | 248 | 71% | 12% | 51% | 4 | 122 | 100% | 98% |

**Relay planning** (connect all 13 gmina town halls; 425 hilltop candidates with 15 m masts):

| Radio | direct hall links | greedy | B2 highest-first | B1 distance plan | B1 hops that fail under terrain |
|---|---|---|---|---|---|
| LoRa | 3 | **4 relays, connected** | 25 (cap), not connected | 4, connected on paper | **12/22** |
| PMR | 4 | 4, connected | 25 (cap), not connected | 4, not connected | 0/9 |

**Synthetic honest miss:** a 20 m forest belt that the DEM does not contain, on a 2.1 km PMR link.

- Model: line of sight clear, 97.2 dB.
- With the belt: line of sight blocked, 108.2 dB, and still "up".

The knife-edge model treats the canopy as a thin edge. Real foliage attenuation (ITU-R P.833) would add tens of dB, so the real-world verdict is unknown.

**Gate result:**

| Gate | Result |
|---|---|
| G0 ground truth | **FAIL** |
| G1 | PASS (26%) |
| G2 | PASS, but see below |
| G3 | PASS |

Why the passes are weaker than they look:

- **G2 is partly circular.** The "fine" grid is itself resampled from about 25 m Mercator tiles. The 2× coarse grid is a subsample of that same data, not an independent DEM such as GUGiK 1 m LiDAR, so the 100% agreement does not bound the DEM error.
- **G1 measures disagreement with the model, not an error of B1.** Without ground truth, the 26% could be the model's own mistakes.
- **G3 beats a weak baseline.** B2 piles relays onto the Śnieżnik and Góry Stołowe ridges.

Independent sanity check: the real powiat DMR network uses 3 repeater sites (Góry Stołowe, Czarna Góra, Zieleniec) to reach every gmina. The planner's 4 masts is the same order of magnitude [confirmed in source: NIK D/25/507, Starostwo Kłodzko]. That also shows the planning problem was already solved by hand. Tests (`tests/test_coverage.py`): determinism plus ridge blocking on a tiny fixture, greedy vs the order baseline, and the honest miss.

## C. Evidence and usefulness (sources verified 2026-12-05)

- **The cellular failure was power and backhaul, not terrain.** Operators told NIK that base stations shut down from the morning of 15.09 as their batteries ran out, and about half the base stations in Kotlina Kłodzka were flooded or without power. Fibre was cut [confirmed in source: NIK D/25/507 Starostwo Kłodzko fn. 37; PAP; chip.pl].
- **Radio coverage already existed.** Powiat kłodzki runs a DMR network (Zarządzenie 77/2023) linking all gmina offices through repeaters, tested every working day at 08:00, with a working UPS and generator. On 15.09 the PCZK broadcast the dam-collapse warning twice and nobody confirmed receipt. NIK ruled the broadcast was not effective delivery, and a retrofit adding message logging and automatic acknowledgement is under way [confirmed in source: NIK D/25/507].
- **Gmina-level failures were procedural.** Miasto Kłodzko had a Hytera DMR radio but did not receive the warning through any channel. Stronie Śląskie lost radio contact because its crisis team moved to a building without the radio [confirmed in source: NIK D/25/507 id1, id3].
- **No source blames valleys blocking radio.** The only terrain point found is that in valleys one lost base station blacks out a wide area (oko.press). That argues for power at base stations, not relay planning [confirmed in source].
- **Who would use it, and when:** a powiat radio officer or the OSP/PSP communications staff, planning in peacetime. They would only use it if they lacked SPLAT!/Radio Mobile skills, and powiat kłodzki evidently did not lack them. It does not serve the crisis-HQ "report → response" loop that the judges score [hypothesis].
- **Ground truth search:** TTN Mapper dumps (PDDL) returned 404. meshmap.net `nodes.json` has no neighbour or SNR data and only 1 node near Kłodzko/Nysa, with no data licence stated. The Zenodo LoRa mountain dataset 17339095 is a short-range drone avalanche-search geometry and was not used. Result: **no usable measured-link set for Polish hilly terrain.**

## D. Novelty against real products

| Product | What it already does | Relay placement for N fixed sites? |
|---|---|---|
| Meshtastic Site Planner (GPL-3.0) | SPLAT! ITM in WebAssembly, per-site coverage | no |
| SPLAT! / Signal-Server (free) | LOS, ITM, multi-site | no |
| CloudRF (paid) | ITM and others, "Best Site Analysis" Monte-Carlo search | for area coverage, not for connecting N sites |
| Radio Mobile, HeyWhatsThat, ATAK viewshed | point-to-point links and viewsheds | not checked in detail |
| Academic (BGU heuristics, arXiv 2504.03747) | relay placement algorithms | yes, but research only |

Automatic "connect these N offices with the fewest masts" is the only open niche. It is a planning feature with a better physics engine already available for free. A juror can name a substitute for the core, the viewshed, at once.

## E. Fit with Handoff and the pre-existing-work rule

- **It dilutes Handoff rather than strengthening it.** Handoff's evidence is that a message was sent over an existing radio and nobody confirmed it. Coverage argues that a radio did not reach, which the same NIK report contradicts. In a 5-minute pitch it splits the story and adds a map that is not part of the report → acknowledgement loop.
- **At most, a single slide sentence:** "Handoff runs over whatever link exists (QR, courier, DMR via existing repeaters)". No code.
- **Pre-existing work (Regulamin §3 ust. 2–4):** everything must be built during the 24 h event, and private pre-built solutions lead to disqualification. Terrain viewshed and relay analysis is a common technique that any team member may have explored before. Any such earlier private code, data products or results cannot be reused or ported. Only public open-source libraries are allowed, and public own code requires prior disclosure. This spike was written from scratch in this repo with no prior-run results. Building coverage at the event would invite exactly the "already built elsewhere" question, which is another reason not to pick it.

## F. Score (06-judging-fit §4 anchors)

| Criterion (weight) | Score | Why |
|---|---|---|
| Innovation (.30) | 2.0 | Known viewshed tools; greedy N-site relay placement is a small new piece, measured only against weak baselines |
| Theme / resilience (.20) | 2.5 | Planning runs offline from a cached DEM, but it does not move or sync a single crisis message |
| Practical (.20) | 1.5 | The named user already has a working repeater network; the documented 2024 failures were power and acknowledgement, not coverage |
| Design (.20) | 2.5 | A map with relay pins is readable, but nothing is operable under stress |
| Completeness (.10) | 2.0 | Spike plus backtest run; no ground truth, no UI |
| **Weighted ×20** | **42** | |

- **Gate result:** G0 fails, so no accuracy claim is possible. G1–G3 pass, with the caveats above.
- **Verdict, standalone:** **no-go.**
- **Verdict as an add-on to Handoff:** **no-go.** Mention existing repeaters as one of Handoff's transports; build nothing.
