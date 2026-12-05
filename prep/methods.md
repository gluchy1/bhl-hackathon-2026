# Methods & Architecture

## Shared resilience architecture

Reusable engineering core regardless of final idea choice in [ideas.md](ideas.md):

1. **Offline-First PWA:** Service Worker precaching (`<1 MB` bundle) + local `IndexedDB` append-only event log; full functionality in Airplane Mode.
2. **Deterministic CRDT Sync & Conflict Resolver:** `LWW-Element-Set` for status/blocked nodes + `PN-Counter` for consumable stock (fuel, water, meds) + **priority-aware domain resolver** (life-critical Group 2 / OIOM reservations win over non-critical allocations, surfaced in a visual Conflict Audit Diff on merge).
3. **Compact Wire Format & Byte Meter:** Binary/CBOR bit-packed delta packets (`~60–90 B` per update vs multi-KB JSON) with a live UI transfer-savings meter proving low-bandwidth resilience.
4. **Dual Transport (Auto-Sync + Zero-Internet QR Courier):** Automatic delta-sync when any link returns, plus phone-to-phone QR code store-and-forward bridge when cellular BTS towers are dead (`0%` network).
5. **Stress UX & Battery Saver:** High-contrast OLED dark mode (AAA contrast), suspended animations/background polling, and max 2–3 taps per critical action.
6. **Explicit Uncertainty & Abstain States:** Display conservative ranges (e.g., derated survival windows) and explicit `pending verification` / `no data` states instead of single overconfident point estimates; avoid simulated or placeholder screens in the live app.
7. **Printable Audit Artifact:** Provide a 1-click `@media print` A4 drill/incident report (data-only, zero external assets) so peacetime buyers get a tangible operational/audit output.

## Domain engine options

- **Facility Survival & Load-Shedding Solver (`LifeClock` / `PulseGrid`):** Discrete 15-min horizon simulation enforcing PN-HD 60364-7-710 Group 2 constraints (`OIOM`/`OR` uninterruptible), non-linear generator fuel curves, UPS buffers, and greedy/LP load-shedding optimization maximizing `Time-to-Zero` past Convoy ETA. Operates on a **3-tier Zero-Hardware model** (Level 0: one-time CSV/panel schematic + 2-tap manual technician readings — works in 100% of buildings Day 1; Level 1: optional read-only Modbus/BACnet LAN agent; Level 2: optional BMS) with **Human-in-the-Loop runbook checklists** (technician flips physical breaker and taps confirm, generating an audit log; see [lifeclock-pro.md](lifeclock-pro.md)).
- **Anti-Disinfo Trust Engine & Offline A\* Router (`AegisDispatch` / `PulseGrid`):** Spatio-temporal clustering (Haversine + time window) merging duplicate citizen reports, burst/spoofing anomaly penalty + role-weighted Trust Score filtering false alarms, and pre-extracted Warsaw Powiśle/Śródmieście OSM graph (`<200 KB`) with dynamic blocked-edge weights and hospital-priority A\*.
- **Offline Cryptographic Clearing & Bloom-Filter Roster (`TarczaPass`):** `Ed25519` / `Web Crypto API` pre-signed offline vouchers (`~90–96 B`), per-till floor limits + `PN-Counter` stock CRDT + deterministic `double-spend` clearing guaranteeing honest merchant payout, paired with `SHA-256` adaptive Bloom filters (`1–4 KB`) whose bitwise `OR` forms a constant-size, zero-PII state-based CRDT (see [tarczapass.md](tarczapass.md)).
- **Offline Flood Prediction & CER Exposure Engine (Proposed `solution/` candidate):** Universal region-pack engine (`< 5 MB` packs: `nysa-2024` for scientific hindcast + `warszawa-powisle` for portability proof) combining pre-computed `HAND` terrain grids, `ISOK` zones, and historical `Copernicus EMSR756` calibration with damped wave propagation (`T+0/+6h/+12h/+24h`, `P10/P50/P90` uncertainty + explicit `UNCERTAIN` abstain state), offline `Ed25519`-signed field data assimilation (`<= 150 B` Base45 QR + `G-Set CRDT` + physical `Plausibility Gate` + Conflict Audit Diff), and `CER` Art. 12(2) inter-sector dependency cascade + A4 print report. Full agent-ready implementation spec: [flood-prediction-proposal.md](flood-prediction-proposal.md).

## Stack & architecture

Candidate stacks (to lock with team once idea priority is finalized):

- **Option A (Full TypeScript):** React + Vite PWA (`vite-plugin-pwa`, IndexedDB, QR encode/scan) + optional lightweight Node/Fastify sync relay (single deployable bundle for free hosting per Regulamin §4 ust. 3).
- **Option B (TS Frontend + Python Backend):** React + Vite PWA + FastAPI (Python) for solver/routing/sync API and offline `pytest` verification.
- **HTTPS & Offline Data Bundling:** Mobile `Web Crypto API` (Ed25519) and camera QR scanning (`getUserMedia`) require a public **HTTPS** origin — prefer static PWA hosting (Cloudflare Pages, Vercel, or GitHub Pages) over sleeping or paid container hosts. Never call live public map/GIS endpoints (Overpass, WCS) at runtime; pre-bundle static extracts (Geofabrik `.osm.pbf`, `dane.gov.pl`, local JSON/SQLite fixtures) inside the app bundle.

## Baselines & evaluation

Target offline verification gates once `solution/` is scaffolded:

- **CRDT convergence & conflict tests:** Deterministic merge across out-of-order/concurrent offline partitions; critical-priority conflict resolution verified via unit tests.
- **Transfer efficiency benchmark:** Delta packet size `<100 B` vs baseline JSON payload (`>1 KB`).
- **Domain performance:** Offline Powiśle A\* reroute `<20 ms`; survival solver monotonicity (shedding non-critical loads strictly increases `Time-to-Zero` without violating Group 2 constraints).

## Trade-offs

- **Bounded offline OSM extract (`<200 KB`) vs live map tiles:** Guarantees zero-network routing reliability and tiny bundle size at the cost of scoping the demo to Warsaw Powiśle/Śródmieście (`The Tides` + `Szpital Solec`).
- **Custom lightweight CRDT + bit-packed delta vs heavy sync DB:** Keeps bundle tiny, makes conflict resolution transparent for Jury demo, and avoids black-box external sync services.
- **QR Courier Bridge vs WebBluetooth / LoRa hardware:** Works immediately on any smartphone camera/screen in Software track without special hardware (`Hardware` track) or iOS WebBluetooth restrictions.
