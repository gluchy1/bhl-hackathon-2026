# 01 — Ideation methods: how to generate (and converge on) winning hackathon ideas

Research-only, 2026-12-05; cited sources verified 2026-12-05. Built from 5 parallel sub-agents (winner patterns, crisis-hackathon winners, method evidence, jury/filters, team-edge + agent protocol). Sources are blogs, news and press releases more often than studies. **No study tests ideation methods inside a hackathon.** Anything marked GUESS is inference. Sub-agent-sourced URLs were not all re-opened by me, so verify before they go into public copy (see AGENTS.md "Claims").

## 1. Context that shapes the method
- We are not at a blank page. [`prep/ideas.md`](../ideas.md) has 7 candidates (PulseGrid, LifeClock(+Pro), AegisDispatch, TriageMesh, RelayShield, TarczaPass; MeshAid rejected) and 4 working demos. The session is therefore **convergence + differentiation + kill-testing**, not open brainstorming.
- Jury weights: innovation 30 / theme 20 / practical 20 / design 20 / completeness 10. Finals are 5 min + 3 min Q&A in Polish ([event.md](../event.md)). Preliminaries judge presentation plus repo code.
- Existing self-scores in ideas.md (4.25–5.00) are all high and lightly differentiated. This looks like self-scoring inflation. GUESS: independent scoring (below) will spread them.

## 2. What the evidence says about methods

| Method | Evidence | Use? |
|---|---|---|
| Silent solo generation, then pool (brainwriting, Crazy 8s) | **Strong.** Groups brainstorming aloud lose ideas to production blocking ([Diehl & Stroebe 1987](https://www.uni-muenster.de/imperia/md/content/psyifp/aeechterhoff/wintersemester2011-12/seminarthemenfelderdersozialpsychologie/08_diehl_stoebe_productivityloss-brainstorming_jpsp1987.pdf); [Mullen 1991 meta-analysis](https://ibl.kb.nl/article/0000000121379//1/114)). Alone-then-meet beats working together throughout ([Girotra et al.](https://repository.upenn.edu/oid_papers/191)). | Yes, 10–15 min |
| Independent scoring before discussion (mediating-assessments style) | Medium, indirect ([Kahneman et al., MIT Sloan](https://sloanreview.mit.edu/article/a-structured-approach-to-strategic-decisions/)). Groups are weak evaluators ([Girotra](https://repository.upenn.edu/oid_papers/191)). People reject novel ideas when uncertain ([Mueller et al.](https://repository.upenn.edu/mgmt_papers/66)). | Yes, ≤4 criteria |
| Pre-mortem | Medium. Prospective hindsight is a real finding ([Mitchell, Russo & Pennington 1989](https://colab.ws/articles/10.1002%2Fbdm.3960020103)). The "+30%" figure is secondhand, so don't cite it. | Yes, 10 min, doubles as kill-criteria |
| Constraints / templates | Medium ([Haught-Tromp 2016](https://www.rider.edu/sites/default/files/docs/tromp_haught-tromp_PACA_2016.pdf); [2024 J. Acad. Mark. Sci. study](https://link.springer.com/article/10.1007/s11747-024-01063-4)) | Yes, as a forcing function |
| Distant analogies ("X for Y") | Medium-weak. People rarely transfer spontaneously without a hint ([Gick & Holyoak](https://link.springer.com/content/pdf/10.3758/BF03197035.pdf)); far-vs-near evidence is split ([Chan, Dow & Schunn](https://www.lrdc.pitt.edu/Schunn/papers/Chan-Dow-Schun-desstudies-nearfar-inpress.pdf)). | Yes, but have an LLM supply the analogies explicitly |
| Problem-first vs tech/data-first | **Weak, no head-to-head.** Only "no market need" as the top startup post-mortem cause ([Inc./CB Insights](https://www.inc.com/erik-sherman/42-percent-of-startups-that-fail-trip-over-this-one-critical-avoidable-point.html)); founder essays, not causal. | Use problem-first for story, data-first as an advantage lens |
| JTBD, How Might We, SCAMPER, Opportunity Solution Tree, RICE | Weak/anecdotal ([HBS critique of JTBD "86%"](https://www.library.hbs.edu/working-knowledge/clay-christensens-milkshake-marketing); [Product Talk](https://producttalk.org/opportunity-solution-tree)). | JTBD/HMW only as 5-min phrasing; skip SCAMPER/OST/RICE |

**LLMs in ideation:** they raise individual quality but cut collective diversity ([Doshi & Hauser](https://arxiv.org/abs/2312.00506v2)); cross-model outputs are strikingly similar ([Artificial Hivemind](https://arxiv.org/abs/2510.22954)); ChatGPT-assisted brainstorming narrowed idea sets in 37 of 45 comparisons ([Wharton Mack Institute](https://mackinstitute.wharton.upenn.edu/2025/new-in-nature-chatgpt-decreases-idea-diversity-in-brainstorming/)). Mitigations with support: chain-of-thought prompting ([Meincke et al.](https://arxiv.org/abs/2402.01727)) and verbalized sampling ([paper](https://arxiv.org/html/2510.01171v2)). LLMs are unreliable evaluators of ideas ([Si et al.](https://arxiv.org/pdf/2409.04109)), and all five tested assistants showed sycophancy ([Anthropic](https://www.anthropic.com/research/towards-understanding-sycophancy-in-language-models)). Citation hallucination in LLMs was 11.4–56.8% in one preprint on academic citations ([arXiv](https://arxiv.org/abs/2603.03299v1)). Conclusion: **agents generate options and do recon; humans score and decide; no agent sees another's output or our favourite.**

## 3. What distinguishes winners (patterns, with caveats)
Evidence is mostly news write-ups and individual judge blogs, so treat the patterns as moderate.
1. **One working end-to-end demo beats an ambitious one.** A judge across three events: a live demo "beats a more ambitious project shown as slides almost every time"; platforms in 36 h read as unfinished; naming a known weakness raised scores ([Kurbaitaev, DEV](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)). MLH-style judging allots about 4 min per project ([MLH](https://guide.mlh.com/general-information/judging-and-submissions/judging-plan)).
2. **Concrete failure + named user + real input.** GridGuard (blackout-prevention; HackZurich 2022 winner, won a "Winter is coming" challenge) ([Netzwoche](https://www.netzwoche.ch/news/2022-09-22/hackzurich-und-swiss-blockchain-hackathon-das-sind-die-gewinner)); Make Sauna Great Again set thresholds from 22 surveys ([Aalto](https://www.aalto.fi/news/winning-team-hack-the-sauna-experience-to-a-new-level-at-junction)).
3. **Unusual hardware, data or access.** Duet got EEG headsets by contacting the vendor before the event ([Stanford Daily](https://stanforddaily.com/2024/11/20/stanford-students-win-cal-hacks/)); TreeHacks grand prizes 2024–26 were mostly physical-world projects ([2026](https://stanforddaily.com/2026/02/15/12th-annual-treehacks/)).
4. **Domain owners near the work.** Call for Code 2019 winner Prometeo was led by a firefighter and a nurse ([callforcode.org](https://www.callforcode.org/2019-call-for-code)). HackNation 2025's fire-service track winner (WiWav, a "digital tag" for rescuers) was mentored and judged by fire-service staff ([gov.pl](https://www.gov.pl/web/kgpsp/panstwowa-straz-pozarna-na-hacknation-2025), [chip.pl](https://www.chip.pl/2025/12/hacknation-2025-relacja)).
5. **Reuse, don't reinvent.** ~85.6% of code in 22,183 Devpost projects predated the event ([arXiv](https://ar5iv.labs.arxiv.org/html/2103.01145)); public data and pretrained models were not a differentiator when reused ([Eugene Yan](https://eugeneyan.com/writing/how-to-win-data-hackathon)). Note BHL rule: no private pre-built solutions, public OSS is fine ([event.md](../event.md#eligibility--ip)).
6. **Boring-but-real data work can win** (HackNation 2026 AED dataset tied to dane.gov.pl, per [chip.pl](https://www.chip.pl/2026/12/hacknation-2026-relacja-zwyciezcy-projekty) as reported by the sub-agent; I did not re-open it).

**Crisis-theme specifics (sub-agent found, with coverage gaps):** the crowded lanes are maps/request-offer boards and BLE/Wi-Fi mesh chat ([TechCrunch Disrupt 2017: ~30 disaster entries](https://techcrunch.com/?p=1542136); recent unplaced examples such as [MeshNet](https://devpost.com/software/meshnet)). Project OWL (offline LoRa mesh) is the archetype winner ([Linux Foundation](https://www.linuxfoundation.org/press-release/2020/03/the-linux-foundation-open-sources-hardware-of-disaster-relief-project-that-won-first-call-for-code-global-challenge-led-by-ibm/)). GUESS: decision/operations layers, measured sync/conflict resolution, survival-time modelling and trust/verification are under-explored — the sub-agent found no winners in them, but absence of evidence is weak. I found no verified winner lists for earlier BHL editions.

## 4. Kill filter (any NO → drop or re-scope)
Mostly GUESS-based synthesis; sourced items are linked ([AngelHack](https://angelhack.com/blog/hackathon-tips-for-winners/), [Builderbase](https://intercom.help/builderbase/en/articles/14836119-builder-s-guide-ch-09-scoping-your-project)).
1. One sentence + one number (e.g. "hospital X survives N h longer").
2. A stranger understands it from the screen alone, no voiceover.
3. Wow within 90 s on a single end-to-end path.
4. Core feature is real; only data feeds are mocked. Judges can usually tell, per AngelHack.
5. Divide our plan by 4 (teams finish ~25% of scope, per Builderbase): still a demo worth showing?
6. Works in airplane mode with no live API (theme + removes venue-Wi-Fi risk).
7. Skeleton running by hour 6.
8. "Why not just X?" answerable in one line; not the 5th team's crisis map.
9. Named user, concrete decision that changes, realistic first deployment (feeds the 20% practicality criterion).
10. Pre-mortem: if the live demo dies, we have a recorded fallback.

## 5. Scoring rubric (independent, 0–5, then weighted)
| Criterion (weight) | 1 | 3 | 5 |
|---|---|---|---|
| Innovation (30) | A known app + AI | Known idea, clear offline-first twist | Judge says "haven't seen that"; visible in demo |
| Theme (20) | Mentions resilience | Works offline in a scenario | Offline is the core mechanism, killed live |
| Practical (20) | Hypothetical user | Named user, one real scenario | Quantified pain, believable first deployment |
| Design (20) | Needs explaining | Clear in 30 s | Stranger can use it unguided, minimal taps |
| Completeness (10) | Mock | One real E2E flow | E2E + README runs <5 min + stated limits |

Anchors are my GUESS. Add two team-fit columns (0–2 each): "uses an edge we can *prove*" and "would another team's demo look the same?". Proposed ship threshold: ≥3.5 weighted **and** all kill-filter items pass (GUESS).

## 6. Edge inventory (15 min, team-specific "unfair advantage")
Silent solo list (4 min) of things we have that most teams don't: data/API access; hardware (phones, BLE/LoRa, Pi); allowed reusable public code; mesh/QR/CRDT/offline-sync skills; Polish language and local civil-protection context; a reachable domain contact (firefighter, medic, gmina crisis office); agent capacity (who can steer 3–5 agents). Tag each `proof` (demonstrable in 24 h), `claim`, or `access` (needs a contact). Write "Only we can do X because Y"; if Y is a `claim`, the idea drops. Framing based on YC's unfair-advantage idea ([YC](https://www.ycombinator.com/blog/office-hours-with-michael-seibel)) and a student-founder-fit guide ([Starting Up](https://echai.ventures/startingup/founder-market-fit/i-m-a-student-with-no-work-experience-can-i-have-founder-market-fit-at-all-or-should-i-wait)); the checklist itself is our synthesis.

## 7. The 75-minute protocol
| Min | Who | Step | Output |
|---|---|---|---|
| 0–5 | Humans | Read theme + weights; re-read ideas.md "Tested and rejected" | Shared frame |
| 5–20 | Humans, silent | **Edge inventory** (§6) + each writes personal top-2 and 1 "wildcard" idea (use one forced constraint, e.g. "must also save energy/bytes measurably", or "X for Y" analogy) | 3 top-2 lists, edge map |
| 5–20 (parallel) | 3–4 isolated agents | **Diversity generation**: each gets a different persona/constraint/analogy, chain-of-thought, "list 3 most conventional versions first, then 3 that differ in user or failure". Neutral prompt, no favourite named | Pool of fresh angles, clustered to dedupe |
| 20–35 | Humans | Cluster candidates (7 existing + new), cap at 5; silent independent rubric scoring (§5), reveal together, discuss only >1-point gaps | Ranked top 3 |
| 20–45 | One isolated agent per top-3 idea | Prior art (5 real competitors, each with URL opened, quote, date, else UNVERIFIED); data/API recon (exists? licence? rate limit? offline?); sizing (built/reused/new, hours; cut to 12 h; label GUESS) | Recon cards |
| 45–55 | Isolated red-team agents + humans | **Pre-mortem**: "assume this lost at the jury; 5 likely reasons mapped to criteria" | Kill-criteria per idea |
| 55–65 | Humans, no agent opinion shown first | Kill filter (§4), human veto, pick 1 + 1 fallback | Decision |
| 65–75 | Humans + 1 agent | **60-min falsification test** with a numeric threshold; write the 90-s demo script with failure moments; assign owners; log in [`prep/plan.md`](../plan.md) | Go/No-Go + demo beats |

Guardrails: URLs must be opened by a second agent or a human; unopened claims are dropped. Numbers go to the pitch only if in [`prep/brief.md#approved-claims`](../brief.md#approved-claims) or [`solution/docs/data.md`](../../solution/docs/data.md). New datasets/APIs/models go in [`submission/data-ledger.md`](../../submission/data-ledger.md). Agents inform; humans decide.

## Recommendations for our team
1. **Run convergence, not brainstorming.** Silent solo → pool → independent scoring is the best-supported mechanism; skip verbal group brainstorming, SCAMPER, OST and RICE.
2. **Re-score the 7 ideas independently** with the rubric above. The current 4.25–5.00 self-scores in ideas.md are clustered; a spread will make the choice obvious. TarczaPass has a perfect 5.00 and needs the sharpest challenge (e.g. does a bank/BLIK signed-voucher trust model survive "who provisions it?" in Q&A).
3. **Choose for differentiation**, not for the crowded map/mesh lanes. Prefer lanes with measurable offline behaviour (sync/conflict resolution, survival time, trust filtering) and show **bytes, battery and time numbers logged by ourselves**, with a "what's real / what's simulated" slide (GUESS that honesty helps; Kurbaitaev supports naming weaknesses).
4. **Make the demo the filter**: one end-to-end path, airplane mode, live network kill, recorded backup, rehearsed first 30 s in Polish, lock code ~4 h before the deadline (AngelHack tip).
5. **Pull in one real domain contact today** (firefighter, hospital technician, OSP volunteer) for a single threshold or quote; Prometeo/WiWav-type wins pair teams with domain owners. Ask about past behaviour, not "would you like this".
6. **Replay real events** (Nysa flood 2024, Iberian blackout 2025) as input data where licensing allows, and log sources in the data ledger.
7. **Agents:** isolate them, never reveal our favourite, require opened URLs, and keep the human veto.

## Open questions
- Is ideation already closed (event schedule had kickoff 10:20–12:00) and are the 4 demos the de facto shortlist? If so only §4–§5 and the falsification test apply.
- Do we have any reachable domain contact (hospital, PSP/OSP, gmina crisis office) or an on-site mentor to validate one assumption?
- Which of the 3 members can credibly own the core offline mechanism vs UX/pitch (Polish)? Not stated in [`submission/team.md`](../../submission/team.md).
- Previous BHL editions' winners and jury composition are unverified; ask organizers/Discord.
