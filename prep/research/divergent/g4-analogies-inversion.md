# G4 — Analogy transfer + inversion + constraint play (2026-12-05)

Method: 5 parallel research subagents (aviation/ATC · military/games/epidemiology · finance/logistics/OSS-triage · inversion/failure modes · zero-screen/voice/paper constraints). Novelty checks were web-search only; "nothing found" ≠ "does not exist". Scores are self-scores 0–5 (Innovation / Resilience / Practicality / Design / Completeness).

### 1. KARTKA — paper (and a phone screen) as the sync medium: a state sheet that is a CRDT delta
- Track: 1 (local coordination) / 3 (report verification)
- User & pain: gmina office, neighbourhood volunteers, a street with no network and one charged phone. Happens in every multi-hour blackout.
- Evidence: Haiti 2010 — manual verification/triage of reports was the bottleneck ([USIP, 2010-09](https://usip.org/publications/2010/09/crowdsourcing-crisis-information-disaster-affected-haiti)); animated-QR transport exists ([txqr](https://github.com/divan/txqr)).
- Build in 24h: (1) Phone A shows/prints an animated-QR "sheet" whose header is a version vector, so it carries only what the receiver lacks; (2) Phone B scans, merges (duplicates collapse, conflicts shown), and re-emits its own sheet; (3) a paper citizen form with checkboxes + QR ID is scanned and enters the same merge.
- Novel: txqr/blastqr are transport only; found nothing combining QR transport with CRDT merge + paper forms. Difference = merge semantics and "sheet = delta".
- Resilience: no radio, server or network at all; the sheet is a pin-on-the-board artefact.
- Wow: a printed sheet pinned to a wall *is* a replica, and the jury syncs two laptops by scanning paper. Risk: QR throughput and camera focus on stage; keep payloads small and rehearse.
- Score: 4 / 5 / 4 / 3 / 3

### 2. ETER — one-way "radio" for the situational picture (audio FSK + fountain codes, signed)
- Track: 3 (HQ picture) / theme "transfer minimization"
- User & pain: citizens when mobile data/SMS are down but loudspeakers, car radio and PMR handsets still work; HQ cannot receive acknowledgements.
- Evidence: FEMA/DHS RDS-CAP demo ([DHS, 2014](https://dhs.gov/publication/accessible-common-alerting-protocol-radio-data-system-demonstration-gulf-coast-states)); acoustic schemes fail in indoor multipath ([arXiv 2602.02249, Feb 2026](https://arxiv.org/abs/2602.02249)).
- Build: (1) HQ laptop encodes a priority-layered map delta (evacuation orders first, tiles later) into ggwave-style audio with RaptorQ fountain coding + Ed25519 signature; (2) a phone joins mid-stream and decodes; (3) inject noise/dropout — the picture still completes.
- Novel: closest is EchoMesh (IC Hack 2026, two-way text over walkie-talkies, [Devpost](https://devpost.com/software/echomesh)) and bare ggwave; difference = one-way carousel, priority layers, signed.
- Resilience: no uplink, no ACK, anyone can tune in late.
- Wow: a speaker plays a "sound", three phones fill their maps. Risk: audio robustness varies by device; demo at short range and claim no range figures.
- Score: 5 / 5 / 3 / 3 / 3

### 3. Pieczęć — offline "is this real?" check for official messages and rumors
- Track: 3 (verification)
- User & pain: resident in a blacked-out town receives "levees will be blown at 22:00" or a fake Alert RCB SMS. Poland 2024 flood saw both.
- Evidence: [Notes from Poland, 2024-09-26](https://notesfrompoland.com/2024/09/26/russian-accounts-spreading-flood-disinformation-in-poland-to-sow-panic-says-government/); [Euronews, 2025-04-29](https://www.euronews.com/2025/04/29/iberian-peninsula-blackout-sparks-spread-of-false-theories-online) (Iberian blackout rumors).
- Build: (1) issuer console signs short bulletins (Ed25519) → QR/BLE/audio payload; (2) phone caches them, shows green "official" vs grey "unverified"; (3) paste/scan a rumor → "contradicted by bulletin #14" or "no official source", plus pre-bunk cards (recycled footage, links in alerts).
- Novel: [FEMA Rumor Control](https://www.fema.gov/disaster/rumor-control) is central and online; CAP/IPAWS signing is not user-verifiable offline. Difference = cached signed bulletins checked on-device. Pair with ETER/KARTKA as the carrier.
- Resilience: trust anchored in pre-shared keys; verification needs no network.
- Wow: a forged "Alert RCB" turns red live. Risk: keyword contradiction matching is fuzzy; keep it to a small, curated bulletin set.
- Score: 4 / 4 / 4 / 4 / 4

### 4. Mgła — fog-of-war situational map with per-type half-lives
- Track: 3
- User & pain: HQ operator at hour 6 cannot tell a fresh report from a 5-hour-old one; residents re-report because nothing answers them.
- Evidence: Helene "People Finder" still listed ~400 missing with no verification ([WBTV, 2025-01-10](https://www.wbtv.com/2025/01/10/wbtv-investigates-true-number-missing-after-hurricane-helene/)); Waze users complain stale reports linger ([Waze suggestion box](https://waze.uservoice.com/forums/59223-waze-suggestion-box/suggestions/51348319-voice-confirm-or-expiry-of-reports)).
- Build: (1) events with last_seen, reliability, type-specific half-life, merged re-reports ("already known, 3 others"); (2) map with confidence rings, fog over unobserved cells, time-scrub slider; (3) a ranker spends a sync budget on the few "still true?" pings that matter most.
- Novel: TAK/ATAK Cursor-on-Target has a binary `stale` timeout ([FreeTAKServer docs](https://www.mintlify.com/FreeTAKTeam/FreeTakServer/api/cot/message-format)); Waze has "not there" votes. Difference = visible uncertainty UX + re-verification budget. Honest: mechanism is not new, UX is the edge.
- Resilience: decay computed locally from timestamps; tombstones merge cleanly.
- Wow: the map honestly shows what we do *not* know. Risk: innovation read as "a Waze clone"; combine with idea 5.
- Score: 3 / 4 / 4 / 5 / 4

### 5. Ile jeszcze nie wiemy — capture–recapture + nowcast of unreported incidents
- Track: 3
- User & pain: duplicates look like many incidents while a silent district looks calm; HQ cannot tell "quiet" from "no signal".
- Evidence: capture–recapture review ([arXiv 1812.09590](https://arxiv.org/pdf/1812.09590)); duplicate 311 reports used to estimate under-reporting ([arXiv 2204.08620](https://arxiv.org/pdf/2204.08620)); CDC nowcasting ([CDC](https://www.cdc.gov/cfa-behind-the-model/php/data-research/nowcasting.html)).
- Build: (1) cluster near-duplicates (geohash+time+text hash) to get overlap per channel pair (SMS, app, sentinels); (2) per-district "seen X, estimated Y (range)" via Chao/Lincoln–Petersen; (3) reporting-delay nowcast on a synthetic storm, clearly labelled synthetic.
- Novel: Ushahidi-style tools dedupe only; epidemiology does this routinely. Found no crisis tool combining them. Closest = academic papers above.
- Resilience: works from sparse, delayed, partial data.
- Wow: "HQ has seen 40 incidents; we estimate 60–75" — honest uncertainty is rare. Risk: independence assumptions are untestable ([arXiv 2101.09304](https://arxiv.org/abs/2101.09304)); show intervals, quote no real-world figures.
- Score: 5 / 3 / 3 / 3 / 3

### 6. HaltBoard — trading halts + reopening auction for rumor/report spikes
- Track: 3
- User & pain: a viral false report floods HQ in minutes and misdirects units.
- Evidence: Facebook "virality circuit breaker" ([NPR, 2020-09-22](https://www.npr.org/2020/09/22/915676948/can-circuit-breakers-stop-viral-rumors-on-facebook-twitter)); exchange limit-up/limit-down halts + collared auction ([Cboe FAQ](https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-limit-updown-faq)).
- Build: (1) replay 200 reports incl. a 40-report burst of near-identical "bridge collapsed"; (2) per-topic velocity vs baseline trips a halt, banner "Paused, 12 under review"; (3) operator clears the batch in one view, confidence recomputed, halt/reopen shown on a timeline.
- Novel: exists for social platforms; no crisis-HQ tool with an explicit reopening auction found.
- Resilience: deterministic load-shedding when bandwidth and operator attention collapse; local queue.
- Wow: a stock-exchange mechanism calms a panic live. Risk: a wrong halt delays a real alarm; needs a "genuine-source bypass".
- Score: 4 / 3 / 4 / 4 / 4

### 7. Fault Bisect — `git bisect` for infrastructure faults
- Track: 4 / 3 (facility/grid localisation)
- User & pain: utility/HQ gets hundreds of "no power" reports but cannot tell where the fault sits; each query costs bandwidth and a person.
- Evidence: passive outage localisation from calls/meters ([arXiv 2012.02877](https://arxiv.org/pdf/2012.02877)).
- Build: (1) load a 64-node feeder/pipe graph with a hidden fault; (2) engine picks the midpoint household and sends a 1-byte Y/N, tolerating noisy answers by re-asking weighted by reliability; (3) finds the faulty section in ~log2(64) questions; UI shows question count vs "call everyone".
- Novel: prior work infers passively from existing reports; active, query-minimising bisect not found (targeted search not run).
- Resilience: one bit per query; runs on a laptop.
- Wow: "6 questions instead of 600 calls". Risk: needs a believable topology data source; use synthetic graph and label it so.
- Score: 4 / 4 / 3 / 3 / 3

### 8. NIE-DWA-RAZY — deterministic resource-conflict advisories (TCAS for dispatch) + bounded-counter stock
- Track: 2 / 1
- User & pain: after a partition two sectors both promise the only defibrillator / last 10 insulin pens; the conflict surfaces after sync.
- Evidence: TCAS computes complementary resolution on each aircraft without communication ([MIT LL, Kochenderfer](https://www.ll.mit.edu/sites/default/files/publication/doc/2018-12/Kochenderfer_2011_ATC-371_WW-21458.pdf)); bounded counter CRDT ([arXiv 1503.09052, 2015](https://arxiv.org/abs/1503.09052)).
- Build: (1) three browser tabs = three offline nodes with an inventory; (2) each over-allocates — local rights block excess, double claims on the same unit are flagged on merge; (3) reconnect → every screen shows the same deterministic "you hold / you yield" with human override; invariant stock ≥ 0 shown throughout.
- Novel: CRDT guarantees convergence, not correctness — the gap is not served by generic offline-sync products. Overlaps the team's dispatch/needs themes, so keep the pitch on exclusivity invariants.
- Resilience: safe under partition, no coordinator.
- Wow: split laptops, double-book, reconnect, both agree instantly. Risk: hard to explain in 5 min and visually dry.
- Score: 3 / 5 / 4 / 3 / 4

## Combos worth considering
- **KARTKA + ETER + Pieczęć** share one core (signed, version-vectored report log): paper/audio in, signed broadcast out, rumor check on top. Strongest "resilience + wow" story.
- **Mgła + Ile jeszcze nie wiemy + HaltBoard** is a coherent track-3 "honest situational picture" product.

## Discarded ideas and why
- **Hearback (aviation readback for orders):** overlaps team's incident-handoff receipts.
- **Black-box recorder:** hash-chained logs are common (e.g. [DVP](https://dev.to/veritaschain/give-your-ai-a-black-box-a-verifiable-decision-log-in-150-lines-of-python-1io8)); also overlaps receipts.
- **NOTAM-Crisis (expiring geo-notices):** mostly CAP + offline merge; subsumed by Mgła.
- **QRH-Crew (role-split runbook checklists):** good UX, but checklist apps abound and weak on innovation.
- **Offline netting/clearing:** close to excluded vouchers.
- **Stampede Brake (anti-hoarding signal):** near vouchers; behavioural effect unprovable in 24h.
- **Reality Anchor (GNSS spoof-aware reports):** detection exists ([Android GnssLogger](https://developer.android.com/develop/sensors-and-location/sensors/gnss-spoof-jam)), needs real phones; keep as an add-on to Mgła.
- **Commander's-intent packet, battle-rhythm byte-budget sync:** infrastructure-heavy; fine as pitch narrative, thin on UX.
- **SZEPT (Polish voice report), 5% battery "dying gasp":** pipeline not novel (Whisper over mesh exists); best used as features inside others.
- **Contact-tracing/BLE transplants, flashlight Morse:** BLE permissions risk; flashlight too slow (~bits/s).
- **Report CI (stale/dedupe bot):** Waze/Ushahidi already do the core; merged into Mgła.
