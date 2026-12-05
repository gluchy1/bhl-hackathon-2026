# Ideas

Shortlist of candidate & unified hybrid ideas before locking MVP scope and priority hierarchy with the full team. Scored against official Software judging weights in [event.md](event.md#judging): Innovation **30%**, Resilience **20%**, Practicality **20%**, Design/UX **20%**, Completeness/Sync **10%**, plus VC / peacetime ROI potential.

Agent research swarm (input only, not decisions): [research/README.md](research/README.md).
CER law, prior art, offline data, and pitch notes (desk research): [research/07-cer-prior-art-and-pitch-notes.md](research/07-cer-prior-art-and-pitch-notes.md).

## Claim tagging

Tag every substantive claim in candidate evaluations and backtests:

- `[verified in code/data]` — directly measured by a script, backtest (`mise run backtest`), or live run
- `[confirmed in source]` — backed by a primary source or link (dated)
- `[hypothesis]` — unverified assumption requiring a Go/No-Go falsification test

## Falsification standard (candidate card template)

Before promoting any candidate from `hypothesis` to `go`, fill every field below, following the stages and verdict rubric in [validation.md](validation.md):

```markdown
### <Idea name>

- **Track:** Software / Hardware / ...
- **Verdict:** `hypothesis` | `go` | `go with changes` | `no-go`
- **User / Payer & concrete decision:** who pays/uses it and what exact decision changes
- **Core tech / data:** key datasets, protocols, models, and offline/latency constraints
- **Empirical evidence / Backtest (hard numbers):** baseline vs candidate metrics, command, sample size `n` (`[verified in code/data]`)
- **Edge cases / Honest misses:** concrete cases where the method fails or loses to a simpler baseline
- **Prior art / substitutes:** existing open-source tools, commercial products, or manual workflows it must beat
- **1 fast falsification test (Go/No-Go):** single concrete check (< 60 min) with a numeric pass/fail threshold
```

## Scoring

| Idea | Track | Innovation (30%) | Resilience (20%) | Practicality (20%) | Design/UX (20%) | Completeness (10%) | Weighted (/5) | VC / Peacetime ROI | 22h Risk |
|---|---|---|---|---|---|---|---|---|---|
| 1. PulseGrid (Unified: Survival + Dispatch + A* + CRDT/QR) | Software | 5 | 5 | 5 | 4.5 | 4.5 | **4.85** | Very High (NIS2/CER + OLiOC) | Medium-High |
| 2. LifeClock Pro + Convoy Link (80% Survival / 20% Routing) | Software | 5 | 4.5 | 5 | 5 | 5 | **4.90** | **Highest** (Hospitals/DC + energy ROI) | **Low** |
| 3. LifeClock (Pure Facility Survival Twin) | Software | 4.5 | 4.5 | 5 | 5 | 5 | **4.75** | Highest (NIS2 drills + peak-shaving) | Low |
| 4. AegisDispatch (Pure Dispatch + Anti-Disinfo + A*) | Software | 5 | 5 | 4.5 | 4.5 | 4.5 | **4.75** | High (PCZK / utilities / OLiOC) | Medium-High |
| 5. TriageMesh (Dual-Use START Triage + Hospital Routing) | Software | 4.5 | 4.5 | 5 | 5 | 4.5 | **4.70** | High (DefenseTech / PRM) | Medium |
| 6. RelayShield (Offline Continuity SDK / Protocol Layer) | Software | 4.5 | 5 | 3.5 | 3.5 | 4.5 | **4.25** | Medium (harder 5-min visual pitch) | Medium |
| 7. TarczaPass (TarczaPay + SafeRoster — proponowany przez: Jakub Polak) | Software | 5 | 5 | 5 | 5 | 5 | **5.00** | Very High (Fintech/Retail + OLiOC) | **Low** |

## Candidate cards

Filled from the demos in `examples/demo-starter/` per [validation.md](validation.md). "Author" = the author's own backtest (`mise run backtest`); "Red-team" = the blind, pre-registered set from a different model, run with `uv run --locked python -m demo_api.analyses.<slug>.backtest --suite redteam`. All cases are synthetic and deterministic, not field data (`[verified in code/data]`, 2026-12-05). Verdicts are **proposed** by the red-team and await team sign-off.

### TarczaPass (#7)

- **Track:** Software
- **Verdict:** `go with changes` (proposed): TarczaPay passes; SafeRoster fails the safety gate.
- **User / Payer & concrete decision:** see [Backlog #7](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** RFC 8032 Ed25519 vouchers (86 B), CRDT stock and receipts, SHA-256 Bloom-filter roster; stdlib only.
- **Empirical evidence:** Red-team `n=13` (pre-reg `04037b8`, results `51524a5`): double spends caught 13/13 (baseline 13/13); merchants unpaid **0** vs 19; sync **1260 B** vs 9451 B. Author set `n=10`: merchants unpaid 0 vs 16.
- **Edge cases / Honest misses:** false "safe" roster answers **13845/104039 (13.3%)** vs 0 for an exact tag list, with 2 cases giving a definite wrong "safe" message; the bank absorbs 950 zł of double-spend exposure; 8 vs 2 legitimate sales refused by per-till floor limits.
- **Prior art / substitutes:** not yet checked (offline card fallback, cash, paper vouchers).
- **1 fast falsification test:** use the Bloom filter only as a prefilter and require an exact synced record before "safe"; pass = 0 false "safe" on the red-team set.

### LifeClock Pro + Convoy Link (#2)

- **Track:** Software
- **Verdict:** `go with changes` (proposed): all 3 headline gates pass; both safety gates fail.
- **User / Payer & concrete decision:** see [Backlog #2](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** non-linear datasheet fuel curve, exhaustive load-shedding solver (Group 2 locked), PN-Counter and priority fuel CRDT, 43 B packet.
- **Empirical evidence:** Red-team `n=16` (pre-reg `0822a45`, results `684221e`): TTZ MAE **18.4 vs 34.6 min**; non-critical utility kept **60.2% vs 20.0%**; Group 2 fuel served in full **10/11 vs 4/11**. Author set `n=12`: MAE 9.8 vs 14.9 min.
- **Edge cases / Honest misses:** plans reaching the convoy **12/15 vs 15/15** (shed-all baseline); unsafe TTZ over-forecasts 5/16 vs 4/16. Root cause: trusts the vendor datasheet with no wear derating (+8–30% burn on worn gensets).
- **Prior art / substitutes:** BMS/EMS vendor tools and manual shedding SOPs not yet checked. CER risk assessments are done in Excel by consultancies (RCB template), and CER fines are only 15–150k zł, so compliance is not a reason to buy; sell the shedding decision to the technical director ([07 §1](research/07-cer-prior-art-and-pitch-notes.md#1-cer-law-a-real-hook-but-not-a-reason-to-buy)).
- **1 fast falsification test:** add a default +15–20% burn derating and online burn calibration; pass = survivable plans ≥ 15/15 while keeping MAE ratio ≤ 0.65.

### PulseGrid (#1)

- **Track:** Software
- **Verdict:** `no-go` (proposed): fails the convoy safety gate and both of its own headline gates.
- **User / Payer & concrete decision:** see [Backlog #1](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** Willans fuel model, greedy shedding, the same trust-engine family as AegisDispatch, A\* on a hand-placed Powiśle graph (not an OSM extract), bit-packed CRDT ops.
- **Empirical evidence:** Red-team `n=14` (pre-reg `e69b28b`, results `1e965f7`): hospitals survive to the convoy **9/14 vs 5/14**; sync 64 B vs 1051 B; block precision 0.70 vs 0.70 (gate +0.10 failed); non-critical kW kept 64.6 vs 90.0.
- **Edge cases / Honest misses:** convoy into a blocked road **3/14 vs 2/14**, including a real closure reported by 3 independent witnesses that the baseline avoided. The survival gain comes from deeper shedding (20 kW kept), which is a real clinical cost.
- **Prior art / substitutes:** same routing rivals as AegisDispatch (BlackoutNav, ARIADNE, [07 §2](research/07-cer-prior-art-and-pitch-notes.md#2-rivals-and-prior-art)); facility side as LifeClock.
- **1 fast falsification test:** the same trust-engine fix as AegisDispatch, then rerun; pass = convoy-into-block ≤ baseline with survival ≥ 9/14.

### AegisDispatch (#4)

- **Track:** Software
- **Verdict:** `no-go` (proposed): the headline "filtering makes dispatch safer" fails.
- **User / Payer & concrete decision:** see [Backlog #4](#backlog). Stage 0 desk check is still open.
- **Core tech / data:** spatio-temporal trust scoring, A\* on a bounded OSM-derived Powiśle graph, 7 B QR courier packet.
- **Empirical evidence:** Red-team `n=17` (pre-reg `41c12a7`, results `1e34b32`): false closures **2 vs 6** (pass); unnecessary no-route 0 vs 2. Author set `n=11`: false closures 2 vs 5.
- **Edge cases / Honest misses:** **unsafe routes 6 vs 0** (ambulance through a truly flooded road). Real witnesses are dropped when they arrive slowly, all at once, with clock skew, with GPS jitter, or out of order; the method still falls for slow sock-puppets and a spoofed field flag. Safe routes 10 vs 14; exact-match 9/17.
- **Prior art / substitutes:** 112/CPR dispatch practice and Waze-style crowd reports not yet checked. Existing crisis-routing tools such as BlackoutNav (offline flood routing, Kłodzko) and ARIADNE (rescue-request ranking with simulated residents) cover routing but not working report verification ([07 §2](research/07-cer-prior-art-and-pitch-notes.md#2-rivals-and-prior-art)).
- **1 fast falsification test:** add a routing state of "unverified, avoid if possible" instead of "open", plus a sliding window; pass = unsafe routes ≤ baseline (0) with false closures ≤ 3.

## Backlog

**1. PulseGrid — Unified Compromise A: Survival-Driven Crisis Dispatch** (Software: #2 + #3 + #4 combined)
- **Full spec:** [pulsegrid.md](pulsegrid.md) (3 role PWA, Zero-Hardware Poziom 0/1/2, backtest `n=10` `[verified in code/data]`, podział na 3 osoby, test Go/No-Go)
- **User / Buyer:** Hospitals/critical facilities (`Szpital Solec`) + municipal/utility dispatchers (`PCZK`) under OLiOC / NIS2 / CER budgets (see [data-sources.md](data-sources.md#domain--regulatory-evidence)).
- **Problem:** In blackouts/floods like Nysa 2024 or Iberia 2025, isolated hospitals burn through `8–12h` fuel reserves blindly while blocked roads & false alarms delay fuel convoys.
- **Core tech / data:** Unified [shared resilience layer](methods.md#shared-resilience-architecture) (60–90B CRDT packets + QR Courier + OLED Stress UI) powering two views: (a) Facility `Time-to-Zero` beacon & load-shedding solver, and (b) HQ Dispatcher receiving verified field alerts, running offline Powiśle A\* routing to prioritize dying hospitals first.
- **Demo story:** 90 s: (1) Hospital drops to `5h` fuel (red beacon); (2) Field spam burst filtered by Trust Engine while real bridge flood cuts road -> A\* reroutes fuel convoy around Powiśle; (3) Offline tablet syncs load-shedding + route via QR (<90B) and CRDT resolves fuel conflict in favor of OIOM.
- **Biggest risk:** Trying to build two full apps in 22h — must keep HQ + Facility as two clean views of one shared state model if chosen.

**2. LifeClock Pro + Convoy Link — Compromise B: 80% Facility Survival / 20% Outage-Aware ETA** (Software: #4 + light #2/#3)
- **Full spec:** [lifeclock-pro.md](lifeclock-pro.md) (Zero-Hardware Poziom 0/1/2, Human-in-the-Loop runbook, backtest `n=12` `[verified in code/data]`, podział na 3 osoby, test Go/No-Go)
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

**7. TarczaPass — Offline'owy Paszport Kryzysowy: TarczaPay + SafeRoster** (Software: Fintech/Retail + Zero-PII Evacuation; **Proponowany przez: Jakub Polak**)
- **Full spec:** [tarczapass.md](tarczapass.md) (pełny opis, backtest `n=10` `[verified in code/data]`, podział na 3 osoby, test Go/No-Go)
- **User / Buyer:** Citizens in blackout + retail/pharmacies/fuel stations & banks/BLIK (offline payment continuity) + municipal shelters & PCZK (`33.9 mld zł` OLiOC budget, see [data-sources.md](data-sources.md#domain--regulatory-evidence)).
- **Peacetime ROI:** Instant offline fallback during card-terminal/cloud outages for shops, pharmacies, and gas stations + RODO-safe check-in for shelters and mass events.
- **Empirical evidence / Backtest (`[verified in code/data]`):** `uv run --locked python -m demo_api.analyses.tarczapass.backtest` (`n=10`): `0` unpaid merchants (vs `16` baseline), `0` stock error (vs `11`), sync `984 B` vs `7,411 B` (`96 B` in `blackout_90s`), roster `20,084 B` vs `103,840 B`; honest misses: `0.14%` Bloom FP in `blackout_90s` (`25.15%` if `3000` evacuees crammed into `1 KB`, fixed to `0.27%` with `4 KB`), `50–200 zł` bank exposure on double-spend.
- **Problem:** When blackouts kill card terminals, BLIK, e-Recepta, and GSM, people without paper cash cannot buy water, fuel, or insulin, while panicked families jam 112 trying to locate evacuated relatives without leaking sensitive PII.
- **Core tech / data:** One unified offline-first PWA Citizen Pass ([shared resilience layer](methods.md#shared-resilience-architecture)): (1) **TarczaPay** — `Web Crypto API` (ECDSA/Ed25519) pre-signed emergency spending/ration/Rx vouchers (~90B QR spend token) verified completely offline by a POS tablet with CRDT stock deduction and deterministic **double-spend conflict detection** on reconnect; (2) **SafeRoster** — the exact same QR pass checks the citizen into a shelter via `SHA-256` hash inserted into a fixed ~1 KB **Bloom Filter** (~1,000 evacuees, zero plaintext PII), where bitwise `OR` acts as a mathematically pure constant-size CRDT synced across shelters via QR/2G so families can verify safety offline.
- **Demo story:** 90 s (Airplane Mode): (1) Citizen buys insulin/fuel in 2 taps via signed QR -> offline POS verifies bank signature instantly and updates local stock; (2) Attacker spends the same offline voucher at Shop B -> reconnect clearing catches exact double-spend conflict and protects honest merchant; (3) Citizen checks into a shelter with the same QR -> 1 KB Bloom Filter syncs via QR -> family confirms offline *"Mama bezpieczna w Szkole nr 4"* with zero PII leak.
- **Biggest risk:** Must explain pre-crisis provisioning clearly in 1 sentence (bank app / mObywatel refreshes the signed emergency limit & public key once daily in the background while online).

*(Note: Pure B2C `MeshAid` neighborhood map was deprioritized as Red Ocean with weak peacetime monetization; its QR Courier mechanism is kept in [methods.md](methods.md#shared-resilience-architecture).)*

## Tested and rejected

Log disproven or deprioritized concepts here so teammates and agents do not re-investigate dead ends.

| Idea | What was tested | Hard result | Reason for rejection |
|---|---|---|---|
| MeshAid (pure B2C neighborhood map) | Market/prior-art & peacetime monetization review (`[confirmed in source]`) | Crowded B2C crisis-map category with weak buyer/payer loop | Red Ocean with weak peacetime ROI; QR Courier transport retained in [methods.md](methods.md#shared-resilience-architecture) |
| Standalone flood routing / shelter map | Online prior-art and state-tool desk review (`[confirmed in source]`) | BlackoutNav plus 40+ EU flood/shelter projects; state GdzieSięUkryć.pl has 88,218 shelter points (2.11.2026) | Crowded, state service exists, no distinct payer; routing only as a feature ([07 §3](research/07-cer-prior-art-and-pitch-notes.md#3-why-standalone-flood-routing-and-shelter-maps-are-weak)) |
