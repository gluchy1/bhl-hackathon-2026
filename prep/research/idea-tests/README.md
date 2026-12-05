# Idea tests (2026-12-05)

Kill-tests of five candidate ideas, run in parallel on separate `test/idea-*` branches and then judged independently. **Research input only. These are NOT team decisions and NOT approved claims.** All backtest data is synthetic, except floodroute (real EMS/ISOK/IMGW/OSM data, fetched into ignored `data/`). Public figures stay sourced from [brief.md#approved-claims](../../brief.md#approved-claims) (or `solution/docs/data.md`); decided facts go to [brief.md#decisions](../../brief.md#decisions).

## What was tested and how

- **Tested:** the five ideas in the table below, from [ideas.md](../../ideas.md#candidate-cards).
- **Method per idea:** one agent tried to kill the idea. It built a feasibility spike (wire format, ledger or CRDT, QR size), ran a seeded synthetic backtest against the strongest honest baseline, spot-checked the problem evidence, and wrote a report with a self-score.
- **Code:** `examples/demo-starter/src/demo_api/analyses/<slug>/` with tests in `examples/demo-starter/tests/test_<slug>.py`. These are spikes, not web analyses.
- **Run all:** `cd examples/demo-starter && mise run backtest` (each idea is a suite named "Idea test: …"). Run one: `uv run --locked python -m demo_api.analyses.<slug>.backtest`.
- **Judge:** an independent reviewer re-ran every backtest in a detached worktree, compared the numbers with each report, and re-checked sources: [00-judge.md](00-judge.md) (Polish). The judge's verdicts and scores replace the self-scores.

## Status (final verdicts from the judge)

| Idea | Final verdict | Judge score (self) | Why | Report |
|---|---|---|---|---|
| handoff (Pokwitowanie) | **go with changes**: build, with conditions | 59 (62) | Strongest problem evidence (NIK, page-accurate). Edge over a diligent paper log is small in benign cases; the "digital log without signatures, with sync" baseline is missing. | [handoff.md](handoff.md) |
| pieczec | **no-go** as a product; usable as a module (plan B) | 64 (66) | Crypto works, but no documented forged municipal bulletin. Safety gate T1 fails: 2 false accepts vs 0 for the abstaining baseline. | [pieczec.md](pieczec.md) |
| lifeclock_drill | **no-go** standalone; only as a fuel-request scenario inside handoff | 56 (61) | Gates G1 and G2 fail, G3 holds by construction (single issuer); gates were defined after the run. | [lifeclock_drill.md](lifeclock_drill.md) |
| pukpuk | **no-go** | 60 (61) | Pre-registered gate failed: +5.9 pp 12 h detection (needed +10), +61% false escalations. One more volunteer beats the software. | [pukpuk.md](pukpuk.md) |
| reachcheck | **no-go** | 52 (52) | 1046 vs 1051 unwarned households (0.5% gain); an online form gives 1042, so offline adds nothing. 28 false "reached". | [reachcheck.md](reachcheck.md) |
| floodroute (flood-aware road passability) | **no-go** (standalone and as add-on to handoff); self-score; reproduced by an independent review ([floodroute-review.md](floodroute-review.md)) | — (47) | Real-data backtest (EMSR756, Sep 2024, 5,610 OSM segments): gauge layer blind at image time (43/43 flooded left passable); static ISOK zones cut off 45/80 responder pairs needlessly. Pre-registered gate fails G1, G3, G4. | [floodroute.md](floodroute.md) |
| floodmap (satellite flood-extent map) | **no-go** (standalone and as add-on to handoff); self-score, not judged | — (31) | Real-data backtest (EMSR756 AOI03 Nysa, S1 15 Sep 2024): Sentinel-1 change map IoU 0.20, false-dry 78% vs EMS; the free GFM ensemble scored IoU 0.13. Free substitutes exist (GFM ~3 h, EMS). Needs network and credentials, so not offline. Gate fails G1, G4. | [floodmap.md](floodmap.md) |
| coverage (emergency comms coverage / relay planning) | **no-go** (standalone and as add-on to handoff); self-score, not judged | — (42) | DEM link model + greedy relay planner on 83 real OSM sites (powiat kłodzki). No public measured-link ground truth (G0 fail), so no accuracy claim. NIK: the powiat DMR repeaters reached every gmina in 2024; power, backhaul and missing acks failed, not terrain. Free prior art: SPLAT!/ITM, Meshtastic Site Planner, CloudRF. | [coverage.md](coverage.md) |

Judge ranking: 1 handoff, 2 pieczec, 3 lifeclock_drill, 4 pukpuk, 5 reachcheck. The judge's build recommendation ("Pokwitowanie" = handoff with forward-to obligations) is **pending team decision**; see [ideas.md](../../ideas.md#current-status-2026-12-05-2100).

## Side research (2026-12-05)

- [blockchain.md](blockchain.md): blockchain/DLT fit. Verdict (b): no blockchain or consensus; use only Ed25519 signatures plus a per-sender hash chain where tamper evidence matters (Handoff, Pieczęć).
- [floods-navigation.md](floods-navigation.md): flood data and navigation predictions. Verdict (b): no route prediction; IMGW/ISOK data at most as context or prioritisation (e.g. an IMGW alarm as the content of a demo report). The judge finished before this report existed.
