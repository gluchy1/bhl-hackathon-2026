# 04 — Demo fit: the four current demos vs. judging criteria

Date: 2026-12-05 (≈16:10 CET; external observations verified 2026-12-05). Method: read `examples/demo-starter` (backend, web, tests), `prep/{event,ideas,brief,methods,plan}.md`, `solution/`; ran `uv run --locked python -m demo_api.backtest_all` (all 5 pass, ~6 s) and pytest (94 passed / 0 failed / 3.85 s). Five parallel code audits (one per demo + shared platform). Frontend tests/build not run (no `node_modules`). All numbers are `[verified in code/data]` on **synthetic, self-authored cases** — none is promoted to [`prep/brief.md#approved-claims`](../brief.md#approved-claims), and none may be quoted as a product claim.

## Cross-cutting findings (matter more than any single demo)

1. **Nothing is truly offline in the browser.** There is no service worker, no PWA manifest, no IndexedDB, no Web Crypto, no QR library in `web/package.json`. Every demo is "POST job → poll `/api` every 800 ms → render" (`web/src/lib/use-job.ts`). The "tablets", CRDT merges and QR packets are simulated inside one Python request. The jury criterion *Resilience 20%* ("smooth offline operation, no cloud dependency") and *Completeness 10%* ("proper sync & conflict resolution on reconnect") are therefore **unproven in all four demos**. Only AegisDispatch has a partial client-side path (`features/aegisdispatch/offline.ts` + localStorage cache), and even that needs one online run and dies on airplane-mode reload (no app-shell cache). [`prep/methods.md`](../methods.md) promises SW/IndexedDB/QR courier; none is built.
2. **No QR is actually rendered or scannable anywhere** — LifeClock/PulseGrid show Base45 text or a byte-grid icon; AegisDispatch says "dane bez obrazu QR". The "QR courier" headline of ideas 1–4 and 7 is a codec, not a demo.
3. **Evidence is tautological in all four:** hand-authored case sets scored by the same code, baselines that are the same engine with a feature turned off (TarczaPass: floor limit = 10^9, `engine.py:811-813`; LifeClock: linear burn + last-write-wins; AegisDispatch: "first report closes road"). Domain parameters (Szpital Solec loads, genset curve `survival.py:62-77`, 17-node/11-node road graphs) are invented/hand-placed, not OSM or datasheet-sourced; PN-HD 60364-7-710 appears only in docstrings. A jury Q&A ("where does 62 kW come from?") exposes this. To the team's credit each backtest ships an "Honest misses" section — keep it, it is a credibility asset.
4. **Three demos duplicate the same primitives.** CRDT/PN-counter+codec exist in tarczapass, lifeclock, pulsegrid (3 copies); A* + trust clustering in aegisdispatch and pulsegrid; Time-to-Zero/shedding in lifeclock and pulsegrid. PulseGrid ≈ union of LifeClock + AegisDispatch glued by one loop.
5. **UX/i18n gaps:** language is mixed (AegisDispatch Polish; LifeClock English; shared chrome — "Setup/Results/Try again", `<html lang="en">` — English), no i18n layer, forced dark mode, many `text-xs`/`text-[11px]`, no online/offline/sync-state indicator, home tiles fire four jobs at once. Finals are in **Polish**. Interaction is wizard/stepper-style, not demonstrably "minimal clicks under stress".
6. **Practicality gap = no report→response loop.** Judging text asks for a "complete end-to-end workflow from report to response". Reports are synthetic server-generated lists; no citizen submit form, no dispatcher queue/assignment/ack in any demo.
7. **Provenance/rules OK:** all demo code was committed 2026-12-05 14:27–15:56, i.e. after coding start (12:00), so it satisfies the clean-slate rule (event.md §3). `examples/` stay out of the data ledger; `solution/` is still empty (only AGENTS/CLAUDE/docs). Final deliverable must live in `solution/`; [`examples/AGENTS.md`](../../examples/AGENTS.md) says copy, never import.

## Per-demo scorecard

Maturity scale: simulator (server-only) < prototype (client logic) < product.

| Demo | Claimed problem / payer | Evidence strength | Maturity | Verdict |
|---|---|---|---|---|
| **TarczaPass** (offline signed vouchers + Bloom shelter roster) | Payments/insulin/fuel + shelter check-in in blackout; banks, retail, PCZK | Weak/tautological (10 variants of one scripted scenario). "Merchants unpaid 16→0" is a policy choice (bank absorbs 650 zł, 6 legit sales refused vs 2). Bloom false-safe 3.13% overall, 25% when 3000 people share 1 KB (`backtest_all` [2/5]) — safety-critical for "Mama is safe". | Simulator. Ed25519 real but Python-only (`crypto.py`, RFC-8032 vector tested); bearer vouchers, screenshot-copy only detected post hoc; demo key from public seed. | **Merge (components only)** — drop bank/payer pitch (no provisioning, liability, or pilot story). |
| **LifeClock Pro + Convoy Link** (facility Time-to-Zero, load shedding, convoy ETA, fuel-claim CRDT) | Hospital/DC survives until convoy; hospital directors under NIS2 2027-04-03 | Weak: n=12 synthetic; "truth" model is same quadratic family as the engine (self-graded); loses to baseline on 2 metrics (unsafe over-forecast 2/12 vs 1/12; reach convoy 10/11 vs 11/11); "80% vs 40% claims served" rests on 4 pools. | Simulator; cleanest pure-Python engine (`survival.py`, `crdt.py`, `codec.py`, 25 tests). "Two tablets" = two `ReplicaState`s in one request. | **Merge — keep the engine** as the facility-survival module (most defensible domain model, best "survival-time simulation" fit to the jury's own example). |
| **PulseGrid** (survival + trust + A* + CRDT in one loop) | Isolated hospital burns diesel while blocked roads/false alarms delay convoy | Mixed: wins hospital-survives 9/10 vs 7/10, OIOM fuel claim 10/10 vs 0/10, sync bytes 61 vs 1098; loses block recall 0.57 vs 0.86, convoy-into-blocked-road 3/10 vs 0/10, arrival delay 8.7 vs 3.2 min. Cause: citizen weight 0.25, threshold 1.0 (`engine.py:124-137`, `models.py:56`) → tuning, not design flaw, but the headline feature underperforms its own baseline. Graph 17 nodes/19 edges hand-placed, `ROAD_FACTOR=1.25` fudge. | Simulator; 585-line engine + 479-line stage; third copy of CRDT/codec/A*/trust. | **Merge — keep as the pitch frame** (single "survival → verified alert → convoy → shed" loop), re-implemented on shared modules; fix recall with a "risky/unverified → route penalty" state instead of binary block. |
| **AegisDispatch** (trust filter + offline A* + courier) | Spam/duplicate reports paralyse dispatchers; cloud routing fails; gmina HQs | Weak and *safety-negative as framed*: trust engine 2 false / **3 missed closures / 3 unsafe routes** vs baseline 5 / 0 / 0 (`backtest_all` [5/5]). Six genuine witnesses dismissed as "burst" (`trust.py:39-44`); slow 3-account rumor still closes a road; one wrong field confirmation alone closes Solec. Goal is the *former* Szpital Solec; graph 11 nodes, not the "<200 KB OSM". | Closest to real: A* + courier decode + LWW merge ported to TS (`offline.ts`), SVG map clean/accessible, all-Polish UI, 15 tests. Trust scoring server-only. | **Merge — lift courier/`offline.ts` + A*** as the offline/sync layer; reframe trust as "held for human review", never "filters false alarms". |

## What is genuinely strong (keep in the pitch)

- Engines are small, stdlib-only, deterministic, tested (94 tests, <4 s) and each has honest-miss disclosure.
- Convoy/hospital storyline (Solec, Powiśle, Iberia 2025 blackout, NIS2 deadline) maps directly to the jury's own example list (false-alarm filtering, dynamic routing on outages, survival-time simulation).
- Wire formats exist: Ed25519 sign/verify, Base45 (RFC 9285), CRC-16 packets, varint op-CRDT, Bloom OR-merge, A*, Willans-line fuel burn, 2^8 exhaustive shed optimizer, priority fuel allocator.
- Platform is deployable: multi-stage non-root Dockerfile with healthcheck, `$PORT`, single-origin SPA serve (`spa.py`). Caveat: in-memory `JobStore` → single worker; Render free tier sleeps. No `fly.toml`/`render.yaml`/CI deploy step.

## Reusable building blocks → fastest path to a NEW idea

| Block | Path (under `examples/demo-starter/`) | Reuse cost |
|---|---|---|
| Job/pipeline scaffold + registry | `src/demo_api/jobs/*`, `analyses/sample/`, `analyses/__init__.py` | 15–60 min per new analysis (real time is the engine) |
| Orval/OpenAPI typed client + route self-registration | `mise run gen`, `web/src/routes/*.tsx` (`staticData.demo`) | ~2 min gen (needs `pnpm install`) |
| UI shell: `DemoPage`, `RunAction`, `Field`, `PanelSection`, `ExamplePicker`, `Stat`, `Notice`, mobile sheet | `web/src/components/*` | Copy; 30–90 min for the stage visual |
| CRDT (PNCounter, LwwSet, G-Set, op-CRDT), merge-order tests | `lifeclock/crdt.py`, `tarczapass/engine.py` Ledger, `pulsegrid/engine.py` | Pick ONE; port to TS |
| Codec (Base45, CRC-16, varint, binary rows) | `lifeclock/codec.py`, `tarczapass/crypto.py`, `aegisdispatch/courier.py` | Pick ONE; TS mirror exists only for courier |
| Ed25519 sign/verify | `tarczapass/crypto.py` | Browser needs Web Crypto rewrite (Ed25519 support varies — check) |
| Bloom with OR-merge | `tarczapass/engine.py:404-446` | Small JS port |
| A* + trust clustering | `aegisdispatch/{routing,trust}.py` (+TS `offline.ts`) | Easiest lift |
| Survival sim + shed optimizer | `lifeclock/survival.py` | Easy; params need sourcing |
| Backtest harness (baseline vs candidate + honest misses → [`solution/docs/data.md`](../../solution/docs/data.md)) | `src/demo_api/backtest*.py` | Copy pattern; repoint to real fixtures |
| SVG map / survival chart | `aegisdispatch/dispatch-map.tsx`, `lifeclock/survival-chart.tsx` | Medium (fixed viewBox, coupled to schema) |

**Migration to `solution/`:** ~30–60 min (copy dir, rename, add `solution/mise.toml` — existing one already has `dev/test/fmt` — write `solution/README.md`, shrink [`solution/AGENTS.md`](../../solution/AGENTS.md) to ≤12 lines, fixtures in `solution/demo-data/` LFS). Add every external dataset/model to [`submission/data-ledger.md`](../../submission/data-ledger.md) in the same PR.

## Recommendations for our team

1. **Do not submit the four demos as-is.** They are four server-side simulators; the jury will test "airplane mode" and "scan the QR". Treat `examples/demo-starter` as a parts bin + harness, not the product.
2. **Priority #1 (highest score/effort): build the missing offline layer once** — PWA shell with service worker (precache app + scenario JSON), IndexedDB event log, client-side CRDT + codec port to TypeScript, real QR render/scan (library choice open), visible online/offline/sync-state badge. This lifts Resilience (20%) and Completeness (10%) for *whatever* idea is chosen, and no existing demo has it.
3. **Pitch frame = PulseGrid loop on LifeClock + AegisDispatch engines**: facility Time-to-Zero beacon → verified road alert (held-for-review, not hard block) → A* convoy → load-shed plan → QR sync with fuel-claim conflict resolved in favor of OIOM. Delete the third copies of CRDT/codec/A*/trust; keep one shared module in `solution/`.
4. **Fix the trust story before pitching it:** replace binary "block/no-block" with confidence-weighted route penalty + "needs human confirmation" state; report the 3 missed closures openly; never claim "filters false alarms" unqualified. Alternatively demote it to supporting role.
5. **Add the missing report→response loop** (citizen/volunteer submit → dispatcher queue → assignment → acknowledgement, all on one offline-capable client) — this is the 20% Practicality criterion and absent everywhere.
6. **Source the numbers:** replace invented loads/genset curve/graph with a cited genset datasheet or OSM extract (+ ledger entry); otherwise label "illustrative" on screen. Do not copy any backtest figure into the deck/brief unless promoted via [`prep/brief.md#approved-claims`](../brief.md#approved-claims).
7. **Drop TarczaPass as a standalone pitch** (provisioning/bank-liability/bearer-voucher holes); salvage Ed25519 + Bloom only if a shelter-roster add-on is cheap. Self-scored "5.00" in [`prep/ideas.md`](../ideas.md) is not supported by code.
8. **Polish + stress UX pass:** one language (Polish), `lang="pl"`, light/high-contrast theme, ≥14 px text, ≤3 taps for the main action, stop firing four jobs on the home page.
9. **Schedule:** feature freeze Sun 09:30; deck due 11:45; record backup demo video; deploy a single-worker container early (Fly/Render) so jury can test.

## Open questions

- Is a brand-new idea actually on the table (other branches of the swarm), or is the plan to converge the four demos into one? Verdict "merge" assumes the latter.
- Which team member owns the PWA/offline client layer, and is there a TS-side CRDT/QR library the team already prefers?
- Is Ed25519 in Web Crypto reliable across the team's demo devices/browsers (Safari/Chrome versions)? Not verified here.
- Will the jury-facing hospital be named "Szpital Solec" given the goal node is a *former* hospital — pick a real/operating facility or label it fictional?
