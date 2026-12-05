# 07: CER law, prior art, offline data, and pitch notes

Desk research compiled 2026-12-05 from public legal texts, online prior-art scans, open geospatial datasets, and pitch/Q&A checklists. **Research input only, not approved claims.** Tags follow [ideas.md#claim-tagging](../ideas.md#claim-tagging); items marked `verified 2026-12-05` were checked directly against primary URLs.

## 1. CER law: a real hook, but not a reason to buy

- **Polish CER act** Dz.U. 2026 poz. 815 (act of 29.05.2026, published 19.06.2026, in force 14 days later) transposes Directive (EU) 2022/2557. A critical entity does its risk assessment within **9 months** of being listed, implements measures within **3 months** after it, and audits itself at least every **3 years** at its own cost. "Ochrona zdrowia" is a listed sector, and the measures must cover continuity management of the essential service. Fines are **15,000–150,000 zł** ([Dziennik Ustaw PDF](https://dziennikustaw.gov.pl/D2026000081501.pdf), art. 6zt ust. 3–4, art. 6zz, art. 6zzr; `verified 2026-12-05`).
- **CER Art. 12(2):** the risk assessment must cover dependence on other sectors (e.g., a hospital on power and water), which maps directly to a survival simulator's cascade ([EUR-Lex](https://eur-lex.europa.eu/eli/dir/2022/2557/oj)) `[confirmed in source]`.
- **Why "the law alone makes them buy" fails** (desk research, 2026-12-05) `[confirmed in source]`:
  - fines are relatively low (15,000–150,000 zł);
  - art. 6zt ust. 11 lets an entity reuse existing assessments, so spreadsheets remain legally sufficient;
  - RCB publishes risk-assessment workflows using Excel templates ([RCB](https://archiwum.rcb.gov.pl/wp-content/uploads/ocenaryzyka.pdf));
  - the CER compliance market is dominated by legal and GRC consultancies rather than software tenders.
- **Use instead:** lead with operating value and the decision (the load-shedding plan, not raw fuel arithmetic). Name the hospital technical/maintenance director as payer `[hypothesis]`. Present CER only as a secondary fit ("our drill report slots into your art. 6zt assessment"), not the main hook. Because critical-infrastructure lists are classified, buyers favor local/on-prem tools, which supports offline-first architecture `[hypothesis]`.

## 2. Rivals and prior art

Online prior-art scan of crisis-routing, offline-comms, and shelter tools (desk research, 2026-12-05):

| Project / Service | What it covers | Gap left |
|---|---|---|
| BlackoutNav (PL) | Offline crisis navigation around flood-blocked roads (Kłodzko→Stronie demo) | No report verification, no hospital priority |
| ARIADNE (IT) | AI checks rescue requests against Sentinel-1, ranks who to save, routes teams | Residents simulated, no clear buyer/price |
| SAOL (IE) | Evacuation routes via SMS with offline fallback | Relies on slow satellite flood maps |
| BlackoutTAK (LT) | EMS flood map compressed to 1.1 KB for LoRa/ATAK | Still depends on upstream EMS map latency |
| Project Echo (LT) | SOS posts calling 112 over LoRa mesh | Requires dedicated hardware |
| GdzieSięUkryć.pl (MSWiA/PSP, 2.11.2026) | 88,218 shelter points nationwide | Shelter mapping is already a state service |

None of these prior-art routing tools combine verified citizen report filtering with a named buyer and price `[hypothesis]`.

## 3. Why standalone flood routing and shelter maps are weak

The space is crowded (BlackoutNav plus 40+ EU flood/shelter projects), a national shelter service already exists (`GdzieSięUkryć.pl`), and standalone maps lack a distinct paid decision or buyer (desk research, 2026-12-05). Even when citizen reports remove satellite latency, the crowding and state-app arguments still hit a plain resource or shelter map; routing works better as a secondary feature than a standalone product.

## 4. Evidence usable in the pitch

- **Official satellite maps lag field reality:** during the 2024 flood (Copernicus EMS EMSR756), rail operators (PKP PLK) reopened lines hours before EMS maps arrived, and automated EMS layers missed multiple flooded sites in Nysa; EMSR756 also places ~79 Polish substations within 50 m of flood water (desk research notes — re-verify against primary EMSR756 vectors before citing in `approved-claims`) `[hypothesis]`.
- **Public map APIs fail under load:** public Overpass/OSM endpoints frequently return 502s, timeouts, or 40–150 s tile responses during traffic spikes (desk research, 2026-12-05), which supports bundling offline data locally `[hypothesis]`.
- **Recent incidents** `[confirmed in source]`, not re-verified (fetch blocked, 2026-12-05): Berlin, Jan 2026 cable-bridge arson leaving 40–50k households without power for 4 days ([Politico](https://www.politico.eu/article/blackout-inside-germany-far-left-war-on-infrastructure)); Nov 2025 C4 sabotage on Polish rail line 7 ([gov.pl](https://www.gov.pl/web/prokuratura-krajowa/akty-sabotazu-kolej)). A multi-day outage against an 8–12 h fuel reserve is a realistic stress scenario.
- **OLiOC funds are allocated but under-spent:** municipalities had ~5 bn zł for 2025–26 with significant unspent allocations ([DGP](https://edgp.gazetaprawna.pl/samorzad/samorzad-terytorialny-i-finanse/artykuly/11329834,trzeba-ratowac-setki-milionow-zlotych-niewydanych-na-schrony-program.html), not re-verified: 403). Notes citing 102.4 bn zł for 2027–31 have no primary URL `[hypothesis]`. When quoting 33.9 bn zł, always specify "2025–26".
- **Still missing primary sources** (do not quote without verification): Nysa hospital fuel story, Iberia excess deaths, NIS2 "personal director liability" (already flagged in [00-synthesis.md](00-synthesis.md)).

## 5. Keyless offline data sources

Geofabrik OSM extracts (ODbL), GUGiK BDOT10k, `dane.gov.pl` shelter points (dataset 28058), Copernicus EMS EMSR756 vectors (attribution "© European Union, Copernicus EMS"). All keyless. Register any dataset actually used in `solution/` in [data-sources.md](../data-sources.md) and [data-ledger.md](../../submission/data-ledger.md).

## 6. Pitch structure and recurring jury Q&A

- **Recommended 5-minute flow:** hook with one verified incident and a hard number → who loses what → one-sentence promise → live demo (airplane mode) → measured numbers including an honest "no data / abstain" state → payer + pilot price → **team slide** (do not omit it) → close with QR left up for Q&A.
- **Recurring jury questions to prepare for:**
  - Who pays, and who signs the purchase?
  - Why now?
  - How was it tested, and against which baseline?
  - What runs live vs precomputed?
  - What happens when data is missing or stale? (Show an explicit abstain / pending state.)
  - How is it better than free or state tools?
  - Who owns what on the team?
  - Can it run on-prem / offline?
  - What is the 6-month roadmap?
- **Rule:** claim only what the live demo actually proves.

## 7. Execution guardrails

- **Falsify the buyer early:** validate the payer and decision before locking the idea, not only the algorithm.
- **Prevent claim drift:** every number in the deck must match [brief.md#approved-claims](../brief.md#approved-claims) or `solution/docs/data.md`; grep the deck for stale figures before submission.
- **Respect the freeze:** ensure the landing screen is real (not a placeholder) well ahead of feature freeze, and record a backup demo video before freezing features.
