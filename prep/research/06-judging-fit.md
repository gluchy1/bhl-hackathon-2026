# 06 — Aligning with BHL 2026 judging (Software / "Cyfrowa Tarcza")

Sources (external ones verified 2026-12-05): [`prep/event.md`](../event.md), [`submission/pitch.md`](../../submission/pitch.md), [`prep/ideas.md`](../ideas.md), [`prep/brief.md`](../brief.md), plus 3 research subagents (BHL history, judging best practice, jury/sponsors). Tags: **[repo]** = our docs, **[ext]** = external with URL, **[guess]** = my inference.

## 1. What we actually know about the jury (and don't)

- **Official rubric [repo: event.md, from Task PDF §5]:** Innovation 30 / Theme fit (inżynieria odpornościowa) 20 / Practical use 20 / Design & ease of interaction 20 / Completeness & deployment value 10. Two stages: preeliminations Sun 12:00–13:00 on **presentation + code** (10 finalists), finals 13:30 = **5 min + 3 min Q&A, in Polish**. Tie → Jury Chair.
- **Jury composition: not published.** besthackingleague.pl says only "industry mentors and jurors"; no names ([ext] https://besthackingleague.pl). Kogito Ventures is a partner and runs a Saturday coffee break; no source says it judges ([ext] https://www.linkedin.com/company/best-hacking-league/). [guess] Mixed panel: partner-company engineers (Netcompany, JetBrains), maybe academics, maybe a VC → optimize for both an engineer's "is it real?" and a VC's "who pays?".
- **Past editions (thin evidence):** only stated earlier criteria are 2020: "creativity, functionality, development potential" ([ext] https://cyberdefence24.pl/zespol-wojskowej-akademii-technicznej-wygral-best-hacking-league) — same shape as today's rubric. Identifiable winners are concrete, demo-able, single-user-story apps: illegal-dump reporting app (2020), warehouse-worker routing app with React+FastAPI ([ext] https://github.com/percival33/bhl2023, 3rd place per team README), LLM phishing-training system with admin panel + tests (cybersecurity category; [ext] https://eng.pw.edu.pl/News/WUT-hackathon-champions-our-students-in-the-AngelHack-finals). Themes follow sponsors/social good. No winner post-mortems or juror Q&A reports found. Instagram/Facebook feeds (https://www.instagram.com/best_hacking_league) were unreadable — a human could check them in 5 min.
- **Polish hackathon conventions:** HackNation 2025 participants called the pitch "subjectively the most important part", and noted the jury "judges more broadly than the stated criteria" ([ext] https://solvro.pwr.edu.pl/en/blog/hacknation-2025/). HackYeah finals = working-version demo then juror questions ([ext] https://deviniti.com/pl/blog/aktualnosci/zwyciezcy-hackathon-hackyeah-2018/).

## 2. General judging evidence (practitioner-grade, not controlled studies)

- A working live demo "beats a more ambitious project shown as slides almost every time"; judges burn about a third of a slot figuring out what they're looking at; rehearse the first 30 s; naming a known weakness raised scores; vague users scored worse than a specific persona ([ext] https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l).
- Record a ~60 s backup capture; "Wifi fails at most events" (same source; JetBrains judging notes give the same advice: https://blog.jetbrains.com/ai/2026/06/how-to-win-a-hackathon-notes-from-the-judging-table/ — page 403, seen via search snippet only).
- ETHGlobal finals use 4 min demo + 3 min Q&A, async screening first ([ext] https://ethglobal.com/events/lfgho/info/details) — close analogue of our preelims → finals.
- Repo screening: reviewers read `git log` first ("if the process was real"); one 6,000-line commit is a red flag; README features that don't exist in code, failing tests and template leftovers hurt ([ext] https://hackernoon.com/the-git-log-never-lies).
- Halo effect: a better oral presentation raised marks on identical written work (n=159, academic grading; [ext] https://doaj.org/article/5c982c291a1f4f2db20db23dd42a8e68). [guess] strong first 30 s lifts every criterion.
- Crisis UX thresholds: WCAG text 4.5:1 AA / 7:1 AAA, UI-component contrast 3:1, targets ≥24 px (AA) / 44 px (AAA) ([ext] https://www.w3.org/WAI/WCAG21/Understanding/contrast-enhanced, https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/). No published crisis tap-count standard exists → **define and publish our own** (e.g. critical action ≤2 taps) [guess].
- Offline/CRDT proof: no source defines what a jury accepts. [guess] best proof = live airplane-mode two-device diverge→merge, a property-based convergence test with visible pass count, a reproducible byte-count script.

## 3. Criterion → evidence → tactics → red flags

**A. Innovation (30%)** — the examples named by the jury: false-alarm filtering, dynamic routing on outages, survival-time simulation [repo].
- *Jury must see:* one non-obvious mechanism, shown working, and a one-line "why existing tools fail" (Meshtastic/Ushahidi/Everbridge battlecard in pitch.md Q4 is good).
- *Tactics:* name ONE signature mechanism (e.g. priority-aware conflict resolution that lets life-critical load win) and demo its result visibly (conflict audit diff). Show a baseline-vs-ours number from `mise run backtest`. Spend ≤40 s on the "how".
- *Red flags:* "dashboard + map with pins"; 4 equal "pillars" (VoLL solver + CRDT + delta + NIS2 report) = no single idea remembered; claiming novelty from a vendor blog; unmeasured "<100 B".

**B. Theme fit — resilience engineering (20%)** — smooth offline, no cloud, unstable-link handling, transfer minimization, energy saving [repo].
- *Jury must see:* airplane mode on stage; a byte meter; a link-drop and reconnect with convergence; a battery/polling-off mention.
- *Tactics:* make this checkable, not narrated: on-slide table "offline ✔ measured / sync-on-reconnect ✔ test / bytes per update X (measured) / energy: no polling". Put the sync/reconnect moment inside the live demo.
- *Red flags:* any network call during demo; "offline" via cached screenshot; transfer claims without a script; resilience covered in <30 s (current pitch.md gives it ~30 s for a 20% criterion).

**C. Practical use (20%)** — real utility for residents/volunteers/hospitals/HQ + end-to-end report→response [repo].
- *Jury must see:* one named user (e.g. dyrektor techniczny szpitala / dyspozytor PCZK), a decision that changes, the full loop in one pass.
- *Tactics:* demo follows a single persona's decision (alert → decision → action → audit); cite only `approved claims`; 15-min "zero-hardware" onboarding answer ready.
- *Red flags:* two buyers in one pitch; 8+ statistics in the first minute; claims stronger than source (pitch.md says Iberian deaths "wykazała analiza naukowa" but brief.md marks it a preprint; the 55–63% VoLL figure is sourced from a vendor blog, not the paper — [repo: brief.md]).

**D. Design & interaction (20%)** — readability, intuitive without instructions, minimal clicks under stress [repo].
- *Jury must see:* a first-time user (a juror!) operating it in seconds.
- *Tactics:* publish measurable targets on a slide (contrast ≥7:1, targets ≥44 px, critical action ≤2 taps); hand the phone to a juror in Q&A / have the preelim deck include a 20-s screen capture; one red/green state change as the "wow".
- *Red flags:* dense panels, small text on projector, needing narration to understand the screen, animations draining battery contradicting the theme.

**E. Completeness & deployment value (10%)** — stable prototype, sync + conflict resolution on reconnect, real deployment potential [repo].
- *Jury must see:* green tests, deployed URL (Regulamin §4 ust. 3: free public hosting where feasible [repo]), README with run steps + honest built-vs-roadmap split, granular 24-h commit history.
- *Red flags:* README claiming unbuilt features; failing/unrunnable tests; template leftovers; **pre-event code in history** — `examples/demo-starter` predates the 12:00 start; §3 ust. 2–4 requires prior disclosure of public pre-existing code [repo: event.md]. Confirm disclosure.

## 4. Scoring rubric for ANY idea (apply before and after building)

Score 0–5 per criterion using the anchors; weighted total = Σ(weight × score) × 20 → /100.

| Criterion (w) | 0–1 | 3 | 5 | Evidence needed to claim ≥4 |
|---|---|---|---|---|
| Innovation (.30) | known tool re-skinned | known parts, new combo | one mechanism a juror can't name a substitute for | measured baseline-vs-ours number; named substitutes beaten |
| Theme fit (.20) | needs network | offline reads only | full offline write + sync + conflict + byte/energy proof | airplane-mode demo + convergence test + byte script |
| Practical (.20) | no user | user named, partial loop | named user, full report→response loop on realistic data | demo path covers whole loop; every number in approved claims |
| Design (.20) | needs explanation | clean but dense | novice-operable in <10 s, ≤2 taps critical action | contrast/target metrics met; unfamiliar person test |
| Completeness (.10) | mockups | happy path only | deployed, tests green, reconnect handled | public URL, CI/test output, honest README |

**Gates (any fail = don't pick / fix first):** (1) demo path runs fully offline on a laptop (brief P0); (2) buildable to ≥4 on Theme+Design in the time left; (3) every public number traceable to `approved claims` or [`solution/docs/data.md`](../../solution/docs/data.md); (4) pre-existing code disclosed. **Tie-breakers:** fewer moving parts; demo wow within first 60 s; peacetime ROI answer ready (VC).
**Calibration note:** [`ideas.md`](../ideas.md) self-scores are inflated (TarczaPass 5.00 on every axis; most ideas ≥4.7). Re-score with the evidence column; a "5" requires something already running. [repo]

## 5. Pitch & demo structure (5:00 pitch, Polish; weights drive time)

Current [`pitch.md`](../../submission/pitch.md) spends ~55 s on business/roadmap (criteria weight ≈10%, plus VC appeal), ~30 s on resilience (20%), and a 90 s demo for 60% of the weight (Practical+Design+Theme share). Rebalance: [guess ~130–150 wpm in Polish ⇒ ≤ ~600 spoken words total; the demo should be mostly silent action + short callouts]

| Time | Content | Criterion |
|---|---|---|
| 0:00–0:25 | ONE sentence of urgency + named user + one stat (not three). Show the red state immediately. | Innovation / Practical |
| 0:25–0:45 | "Co zbudowaliśmy w 24 h": 1-line solution + one-line differentiator | Innovation |
| 0:45–3:15 | **Live demo, 150 s, airplane mode**, single persona flow: alert → false-alarm rejected → decision → 2nd device conflict resolved on reconnect → audit. Byte meter always visible. | Theme, Practical, Design |
| 3:15–4:05 | Proof slide: baseline-vs-ours numbers, tests passing, bytes, latency (all measured) + 1 honest limitation | Innovation, Completeness |
| 4:05–4:40 | Who pays / deployment path (NIS2 2027-04-03, pilot) — 1 slide | Completeness/VC |
| 4:40–5:00 | Close + team | — |

- **Preeliminations:** deck is judged without us speaking — it must stand alone (title = claim, 20-s demo GIF/video embedded, links to repo/URL/README). Due Sun 11:45; push final code before 12:00 [repo].
- **Demo hygiene:** pre-seeded scenario, one-click reset, phone hotspot fallback, 60-s backup video recorded after feature freeze, second person narrates while first drives, rehearse the first 30 s aloud (≥3 full runs, timed).
- **Q&A (3 min):** keep the 6-question battlecard; add (i) "co powstało w 24 h vs roadmapa" (answer from git log + [`solution/docs/data.md`](../../solution/docs/data.md)), (ii) "dlaczego CRDT/custom a nie Automerge/Yjs", (iii) "co nie działa" — stating a known limitation first scored better [ext, dev.to above].

## Recommendations for our team

1. **Pick the idea by the §4 rubric with evidence, not self-scores**; prefer the idea where Theme fit + Design can be *demonstrated* in the first 60 s of the demo.
2. **Cut pitch.md to one signature mechanism** and one persona; today it carries Spain + Nysa + NIS2 + OLiOC + 4 pillars + roadmap — too many ideas for 5 minutes and a likely Q&A target.
3. **Re-time to ~150 s live demo, ≤55 s business**; embed resilience evidence in the demo rather than a slide.
4. **Soften/repair claims**: mark Iberia 167 deaths as preprint on slide; cite the VoLL 55–63% only with its true source; never state `<100 B` until measured (brief.md already requires this).
5. **Make the repo preelim-ready now:** honest README (built vs planned), runnable `mise run test`, CI green, small meaningful commits, deployed URL; disclose `examples/demo-starter` as pre-existing public code.
6. **Publish our own UX targets** (contrast ≥7:1, targets ≥44 px, critical action ≤2 taps) and verify them before freeze.
7. **Have the VC answer ready in one sentence** (who pays, why now), but don't let it displace demo time.
8. **Human to-do (5 min):** check BHL Instagram/Facebook for past winners/jury photos; ask a mentor on Discord who judges the Software track.
