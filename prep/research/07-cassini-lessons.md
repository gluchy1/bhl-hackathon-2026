# 07: Lessons from our CASSINI 2026 repo (GroundShift)

Mined 2026-12-05 from the Markdown notes of our CASSINI Hackathon 2026 repo (GroundShift, 1st place Warsaw stage, 27–29 Nov 2026): `prep/`, `prep/archive/`, `submission/`, `.local-analysis/*.md`. **Research input only: no code is reused or copied.** `C/` below means that repo. Tags follow [ideas.md#claim-tagging](../ideas.md#claim-tagging); `[confirmed in source]` means the CASSINI note cites a source, not that we re-checked it, unless marked `re-verified 2026-12-05`.

## 1. CER law: a real hook, but not a reason to buy

- **Polish CER act** Dz.U. 2026 poz. 815 (act of 29.05.2026, published 19.06.2026, in force 14 days later) transposes Directive (EU) 2022/2557. A critical entity does its risk assessment within **9 months** of being listed, implements measures within **3 months** after it, and audits itself at least every **3 years** at its own cost. "Ochrona zdrowia" is a listed sector, and the measures must cover continuity management of the essential service. Fines are **15,000–150,000 zł** ([Dziennik Ustaw PDF](https://dziennikustaw.gov.pl/D2026000081501.pdf), art. 6zt ust. 3–4, art. 6zz, art. 6zzr; `re-verified 2026-12-05`).
- **CER Art. 12(2):** the risk assessment must cover dependence on other sectors (a hospital on power and water), which is exactly a survival simulator's cascade (C/.local-analysis/cer_audit/01_legal_primary_texts.md, [EUR-Lex](https://eur-lex.europa.eu/eli/dir/2022/2557/oj)) `[confirmed in source]`.
- **"The law makes them buy" was falsified at CASSINI** (C/.local-analysis/cer_audit/02_commercial_falsification.md) `[confirmed in source]`:
  - fines are low (above);
  - art. 6zt ust. 11 lets an entity reuse existing assessments, so Excel stays enough;
  - RCB itself runs risk assessments in Excel templates ([RCB](https://archiwum.rcb.gov.pl/wp-content/uploads/ocenaryzyka.pdf));
  - the CER compliance market belongs to law and GRC consultancies, with no software tenders found.
- **Use instead:** lead with operating value and the decision (the load-shedding plan, not the fuel arithmetic). Name the hospital technical/maintenance director as payer `[hypothesis]`. Present CER only as "our drill report slots into your art. 6zt assessment". Critical-infrastructure lists are classified, so buyers want on-prem tools, which supports offline-first `[hypothesis]`.
- Mentors at CASSINI told us to drop CER as the main hook (C/prep/mentor-feedback.md).

## 2. Rivals and prior art (CASSINI 2026 finalists)

| Project | What it did | Gap left |
|---|---|---|
| BlackoutNav (PL, 7 people) | Offline crisis navigation around flood-blocked roads, Kłodzko→Stronie demo | No report verification, no hospital priority |
| ARIADNE (IT) | AI checks rescue requests against Sentinel-1, ranks who to save, routes teams | Residents simulated, no price |
| SAOL (IE, 1st) | Evacuation routes via SMS with offline fallback | Waits days for satellite flood maps |
| BlackoutTAK (LT) | EMS flood map compressed to 1.1 KB for LoRa/ATAK | Still waits for the EMS map |
| Project Echo (LT) | SOS posts calling 112 over LoRa mesh | Hardware |
| GdzieSięUkryć.pl (MSWiA/PSP, 2.11.2026) | 88,218 shelter points | A shelter map is already a state service |

Sources: C/prep/finalists.md, C/.local-analysis/rivals-refresh.md, C/prep/groundshift-insar-ideas.md `[confirmed in source]`. Nobody shipped working verification of citizen reports or a named buyer and price `[hypothesis]`.

## 3. Why flood routing and shelter maps were killed there

Crowded (BlackoutNav plus 41 EU flood/shelter projects), the state app exists, no distinct decision or payer (C/.local-analysis/context_pack/00_WORKSPACE_AND_DO_NOT_REINVENT.md, C/.local-analysis/DECISION.md). At BHL the satellite-latency argument does not apply (citizen reports are faster), but the crowding and state-app arguments still hit a plain resource or shelter map.

## 4. Evidence usable in the pitch

- **Official maps lag the field:** in the 2024 flood (Copernicus EMS EMSR756), PKP PLK reopened rail lines 8 h 49 min before the EMS maps arrived, and an EMS test hit 0 of 11 flooded schools in Nysa (C/prep/archive/ideas.md) `[verified in code/data]` at CASSINI.
- **Public map servers fail under load:** on 23.11.2026 overpass-api.de returned instant 502s, one mirror no longer resolved, two did not answer in 400 s, and one tile took 40–150 s (C/examples/flood-route/README.md) `[verified in code/data]` at CASSINI. Supports bundling data offline.
- **EMSR756** also puts 79 Polish substations within 50 m of flood water (C/prep/groundshift.md) `[verified in code/data]` at CASSINI.
- **Recent incidents** `[confirmed in source]`, not re-verified (fetch blocked): Berlin, Jan 2026 cable-bridge arson, 40–50k households without power for 4 days ([Politico](https://www.politico.eu/article/blackout-inside-germany-far-left-war-on-infrastructure)); Nov 2025 C4 sabotage on rail line 7 ([gov.pl](https://www.gov.pl/web/prokuratura-krajowa/akty-sabotazu-kolej)). A Berlin-length outage against an 8–12 h fuel reserve is a ready backtest scenario.
- **OLiOC money is there but unspent:** gminas had about 5 bn zł for 2025–26 and much was unspent ([DGP](https://edgp.gazetaprawna.pl/samorzad/samorzad-terytorialny-i-finanse/artykuly/11329834,trzeba-ratowac-setki-milionow-zlotych-niewydanych-na-schrony-program.html), not re-verified: 403). Cassini notes also cite 102.4 bn zł for 2027–31 with no URL `[hypothesis]`. When quoting 33.9 bn zł, always say "2025–26".
- **Not found in CASSINI notes** (need our own source): Nysa hospital fuel story, Iberia excess deaths, NIS2 "personal director liability" (already flagged in [00-synthesis.md](00-synthesis.md)).

## 5. Offline data documented there

Geofabrik OSM extracts (ODbL), GUGiK BDOT10k, dane.gov.pl shelter points (dataset 28058), Copernicus EMS EMSR756 vectors (attribution "© European Union, Copernicus EMS"). All keyless. Add any we use to [data-sources.md](../data-sources.md) and the data ledger.

## 6. Pitch and Q&A lessons

- **Warsaw-winning structure** (C/submission/pitch.md, 5 P's from C/prep/jury.md): hook with one real incident and a hard number → who loses what → one-sentence promise → live demo (airplane mode) → measured numbers incl. an honest "no data" state → payer + pilot price → team → close with QR left up for Q&A.
- **The Warsaw jury's only question was about the team, which the deck had left out.** Add a team slide.
- **Recurring jury questions** (C/.local-analysis/audit_25/reports/a20-pitch-qa-redteam.md, C/prep/archive/jury-warsaw.md):
  - Who pays, and who signs?
  - Why now?
  - How was it tested, against which baseline?
  - What runs live vs precomputed?
  - What happens when data is missing or stale? Show an explicit abstain state.
  - How is it better than the free or state tool?
  - Who owns what on the team?
  - On-prem?
  - Next 6 months?
- **Rule:** claim only what the demo shows.

## 7. Process lessons

- **Idea churn:** CASSINI changed its lead idea until Sat 20:30 and falsified its buyer thesis after the project card was written. Falsify the buyer before idea lock, not only the tech.
- **Claim drift:** the same figure differed across pitch files (e.g. €22–27M vs €32M). Every deck number comes from [brief.md#approved-claims](../brief.md#approved-claims); grep the deck for stale numbers before sending.
- **Freeze:** the home page was still a placeholder 7 h before the freeze. Record a backup demo video before the feature freeze.
