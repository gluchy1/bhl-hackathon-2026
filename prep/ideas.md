# Ideas

Shortlist of candidate & unified hybrid ideas before locking MVP scope and priority hierarchy with the full team. Scored against official Software judging weights in [event.md](event.md#judging): Innovation **30%**, Resilience **20%**, Practicality **20%**, Design/UX **20%**, Completeness/Sync **10%**, plus VC / peacetime ROI potential.

## Scoring

| Idea | Track | Innovation (30%) | Resilience (20%) | Practicality (20%) | Design/UX (20%) | Completeness (10%) | Weighted (/5) | VC / Peacetime ROI | 22h Risk |
|---|---|---|---|---|---|---|---|---|---|
| 1. PulseGrid (Unified: Survival + Dispatch + A* + CRDT/QR) | Software | 5 | 5 | 5 | 4.5 | 4.5 | **4.85** | Very High (NIS2/CER + OLiOC) | Medium-High |
| 2. LifeClock Pro + Convoy Link (80% Survival / 20% Routing) | Software | 5 | 4.5 | 5 | 5 | 5 | **4.90** | **Highest** (Hospitals/DC + energy ROI) | **Low** |
| 3. LifeClock (Pure Facility Survival Twin) | Software | 4.5 | 4.5 | 5 | 5 | 5 | **4.75** | Highest (NIS2 drills + peak-shaving) | Low |
| 4. AegisDispatch (Pure Dispatch + Anti-Disinfo + A*) | Software | 5 | 5 | 4.5 | 4.5 | 4.5 | **4.75** | High (PCZK / utilities / OLiOC) | Medium-High |
| 5. TriageMesh (Dual-Use START Triage + Hospital Routing) | Software | 4.5 | 4.5 | 5 | 5 | 4.5 | **4.70** | High (DefenseTech / PRM) | Medium |
| 6. RelayShield (Offline Continuity SDK / Protocol Layer) | Software | 4.5 | 5 | 3.5 | 3.5 | 4.5 | **4.25** | Medium (harder 5-min visual pitch) | Medium |

## Backlog

**1. PulseGrid — Unified Compromise A: Survival-Driven Crisis Dispatch** (Software: #2 + #3 + #4 combined)
- **User / Buyer:** Hospitals/critical facilities (`Szpital Solec`) + municipal/utility dispatchers (`PCZK`) under OLiOC / NIS2 / CER budgets (see [data-sources.md](data-sources.md#domain--regulatory-evidence)).
- **Problem:** In blackouts/floods like Nysa 2024 or Iberia 2025, isolated hospitals burn through `8–12h` fuel reserves blindly while blocked roads & false alarms delay fuel convoys.
- **Core tech / data:** Unified [shared resilience layer](methods.md#shared-resilience-architecture) (60–90B CRDT packets + QR Courier + OLED Stress UI) powering two views: (a) Facility `Time-to-Zero` beacon & load-shedding solver, and (b) HQ Dispatcher receiving verified field alerts, running offline Powiśle A\* routing to prioritize dying hospitals first.
- **Demo story:** 90 s: (1) Hospital drops to `5h` fuel (red beacon); (2) Field spam burst filtered by Trust Engine while real bridge flood cuts road -> A\* reroutes fuel convoy around Powiśle; (3) Offline tablet syncs load-shedding + route via QR (<90B) and CRDT resolves fuel conflict in favor of OIOM.
- **Biggest risk:** Trying to build two full apps in 22h — must keep HQ + Facility as two clean views of one shared state model if chosen.

**2. LifeClock Pro + Convoy Link — Compromise B: 80% Facility Survival / 20% Outage-Aware ETA** (Software: #4 + light #2/#3)
- **User / Buyer:** Hospital technical directors (`>= 50` staff facing **2027-04-03** NIS2/KSC BCP deadline with personal director liability), data centers, pharma cold-chain.
- **Peacetime ROI:** Mandatory NIS2/CER blackout drills without cutting live power + daily peak-shaving saving 5–10% on electricity bills.
- **Problem:** Facilities lack an offline, norm-aware (PN-HD 60364-7-710 Group 2) survival optimizer that adapts load-shedding dynamically when external road/convoy disruptions delay fuel resupply.
- **Core tech / data:** [Shared resilience architecture](methods.md#shared-resilience-architecture) + [Facility Survival & Load-Shedding Solver](methods.md#domain-engine-options) + lightweight verified road-disruption feed shifting Convoy ETA (no heavy interactive map needed).
- **Demo story:** 90 s: (1) Hospital has `6h 40m` battery/fuel vs `8h` convoy ETA; (2) Verified flood alert pushes Convoy ETA to `11h` -> UI goes critical; (3) Click `[Optimize Survival Plan]` -> solver sheds elevators/HVAC, extends OIOM to `14h 15m`; (4) Two offline tablets (Maszynownia + OIOM) reserve fuel concurrently -> CRDT resolves conflict protecting OIOM.
- **Biggest risk:** Must clearly highlight multi-station offline sync & conflict resolution so it is never seen as a single-user calculator.

**3. LifeClock — Pure Cyfrowy Bliźniak Przetrwania Obiektu Autonomicznego** (Software: #4)
- **User / Buyer:** Same hospital / critical infrastructure B2B buyers as #2.
- **Problem:** Isolated facilities cannot accurately simulate non-linear fuel/battery depletion or coordinate multi-ward power rationing when cloud telemetry and GSM fail.
- **Core tech / data:** [Shared resilience architecture](methods.md#shared-resilience-architecture) + deep PN-HD 60364-7-710 Group 2 solver + interactive What-If failure simulator + multi-ward CRDT sync.
- **Demo story:** 90 s: Toggle generator failure -> Time-to-Zero drops -> apply solver shedding plan -> merge conflicting offline ward updates via QR/reconnect.
- **Biggest risk:** Slightly narrower crisis-coordination narrative than #2 if Jury expects external field-to-HQ loop.

**4. AegisDispatch — Offline-First Dyspozytornia Kryzysowa i Weryfikacja Zagrożeń** (Software: #2 + #3)
- **User / Buyer:** Municipal crisis HQs (2,477 Polish gminas under `0.3% PKB` OLiOC law), water/power utilities, emergency fleets.
- **Problem:** During blackouts, unverified duplicate/spam citizen reports paralyze dispatchers while failing roads break cloud routing.
- **Core tech / data:** [Shared resilience architecture](methods.md#shared-resilience-architecture) + [Anti-Disinfo Trust Engine & Offline A\* Router](methods.md#domain-engine-options) on bounded Warsaw Powiśle/The Tides OSM graph (`<200 KB`).
- **Demo story:** 90 s: Flood of duplicate/bot spam reports filtered by Trust Engine -> confirmed road outage cuts graph edge -> A\* reroutes ambulance to Szpital Solec in `<20 ms` offline -> 74B QR Courier sync.
- **Biggest risk:** Map/graph UI complexity in 22h; crowded category if other teams also build crisis maps.

**5. TriageMesh — Dual-Use Offline START Triage & Hospital Capacity Routing** (Software: Wildcard #2 + #4)
- **User / Buyer:** DefenseTech / NATO medical units, Państwowe Ratownictwo Medyczne (PRM), mass-casualty coordinators (OLiOC casualty-flow mandate).
- **Problem:** In mass blackouts/disasters, ambulances overwhelm the nearest hospital blindly without knowing which SOR still has power, CT, or OIOM capacity.
- **Core tech / data:** [Shared resilience architecture](methods.md#shared-resilience-architecture) + 3-tap gloved START triage -> 80B QR patient tag + CRDT hospital bed/power ledger + offline routing.
- **Demo story:** 90 s: Paramedic tags Red patient in 3 taps offline -> generates 80B QR wristband -> ambulance routes to powered hospital with open OIOM instead of flooded/blackout SOR.
- **Biggest risk:** Domain-specific medical triage accuracy questions from Jury if not strictly scoped.

**6. RelayShield — Offline Continuity SDK / Protocol Layer** (Software: Wildcard horizontal infra)
- **User / Buyer:** B2B HIS/SCADA/112 software vendors needing quick NIS2 offline resilience compliance.
- **Problem:** Existing critical software stacks assume always-on cloud REST APIs and crash or lose writes during blackouts.
- **Core tech / data:** Drop-in CRDT + 60B delta serializer + QR fallback transport SDK + small reference demo app.
- **Demo story:** 90 s: Wrap a legacy REST workflow with RelayShield -> kill network -> continue operations -> reconnect/QR sync with zero data loss.
- **Biggest risk:** Too abstract for a 5-min hackathon visual pitch unless wrapped inside #1 or #2.

*(Note: Pure B2C `MeshAid` neighborhood map was deprioritized as Red Ocean with weak peacetime monetization; its QR Courier mechanism is kept in [methods.md](methods.md#shared-resilience-architecture).)*
