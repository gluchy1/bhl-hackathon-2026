# Challenges & Tracks

Verified 2026-12-05 from official task PDF (`ZADANIE Software — Cyfrowa Tarcza`), [besthackingleague.pl](https://besthackingleague.pl/), and [Regulamin 12. BEST Hacking League.pdf](https://besthackingleague.pl/files/Regulamin%2012.%20BEST%20Hacking%20League.pdf).

## Theme

- **Theme:** **Cyfrowa Tarcza: Systemy Odporne na Kryzys** — build a working software prototype ensuring operational continuity, resource coordination, or human safety under crisis conditions (blackouts, natural disasters, infrastructure failure) where cloud access is absent or unstable.
- **Technical constraints to address:** Offline-first operation, sync & conflict resolution upon reconnect, transfer minimization, energy saving, and prioritization mechanisms.
- **Category Sponsors (site `#partnerzy`):** JetBrains, Farnell (Event & Strategic Partners: The Tides, Netcompany, 42 Warsaw, Kogito Ventures).
- **Eligible tools:** Any programming language/tech stack; open-source libs & GenAI tools allowed (see [event.md](event.md#eligibility--ip)).

## Selected Track — Software

- **Team & deliverables:** 2–4 members; all competition work created between `2026-12-05 12:00` and `2026-12-06 12:00`. Mandatory: GitHub repo email (`Sat 14:00`), project documentation describing solutions & technologies, multimedia presentation email (`Sun 12:00`, PDF or .pptx; see [event.md](event.md#logistics)), and free public hosting deployment where feasible (§4 ust. 3).
- **Proposed sub-challenges (choose one, combine, or define own resilience problem):**
  1. **Lokalna koordynacja zasobów i pomocy sąsiedzkiej (Offline-First):** Map & coordination of water points, generators, meds, and safe shelters on unstable links.
  2. **Dyspozytornia floty awaryjnej i mikro-logistyka kryzysowa:** Routing technical crews / critical supplies around dynamically failing road nodes (flooded streets, hospital prioritization).
  3. **Weryfikacja zagrożeń:** Aggregating citizen crisis reports, filtering duplicates and false alarms, generating a clear situational picture for crisis HQ.
  4. **Optymalizator zużycia zasobów w obiekcie autonomicznym:** Monitoring & survival-time simulation for an isolated facility (field hospital / campus) on shrinking energy, water, and fuel reserves.
- **Target users:** B2: navigation, TMS and fleet-telematics platforms embedding the SDK; B3: logistics, courier and field-service fleet dispatchers & drivers ([brief.md](brief.md#goals)).
- **Strongest demo angle:** 100% offline airplane-mode PWA sandbox comparing naive shortest A\* vs flood-aware 3-zone A\* on real 2024 EMSR756 regions (`nysa-2024`, `krapkowice-2024`) plus zero-shot `warszawa-powisle` ([pitch.md](../submission/pitch.md)).
