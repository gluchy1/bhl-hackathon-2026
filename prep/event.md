# Event Rules & Facts

Last verified: 2026-12-06 (from [besthackingleague.pl](https://besthackingleague.pl/), [Regulamin 12. BEST Hacking League.pdf](https://besthackingleague.pl/files/Regulamin%2012.%20BEST%20Hacking%20League.pdf) effective 2026-11-09, organizer email `besthackingleague@best.warszawa.pl` on 2026-12-03, official task PDF `ZADANIE Software — Cyfrowa Tarcza`, and the organizer FAQ *Klaryfikacje – kategoria Software i AI* on 2026-12-06, which overrides older sources where they differ).

## Logistics

- **Event:** 12th edition of BEST Hacking League (24-hour on-site student hackathon by BEST Warsaw).
- **Dates & venue:** December 5–6, 2026, **The Tides**, ul. Wioślarska 8, 00-411 Warszawa. Coding runs **Sat 12:00 – Sun 12:00**.
- **Official channels:** Website (`https://besthackingleague.pl/`), Discord (`https://discord.com/invite/D7KqZmH9pn`), official emails (`besthackingleague@best.warszawa.pl`, `besthackingleague@best.pw.edu.pl`).
- **On-site check-in & food:** Registration opens **Sat 08:30** (do not be late); valid student / PhD / 42 Warsaw ID (traditional or mObywatel) + photo ID required; Saturday lunch & Sunday breakfast (`Sun 09:00`) provided (bring own snacks); bring laptop, charger, and power strip (`przedłużacz`).
- **Repository submission (Task PDF & §3 ust. 5–6):** Send GitHub repo link to **`katarzyna.kowalska@best.pw.edu.pl`** by **Sat 14:00** with subject **`[BHL][SW][Startup Tesla]`**. Project docs in the repo must describe used solutions & technologies. Push all final code and docs before **Sun 12:00** (post-deadline commits ignored).
- **Presentation submission (organizer FAQ 2026-12-06; replaces the Task PDF's `Sun 11:45`):**
  - **Deadline:** email the multimedia presentation to **`katarzyna.kowalska@best.pw.edu.pl`** by **Sun 12:00**.
  - **Subject:** **`[BHL][SW][Startup Tesla]`** (format `[BHL][SW][team name]`; the AI track uses `[BHL][AI][…]`).
  - **Format:** **PDF or .pptx** recommended. HTML is at our own risk: organizers do not recommend it and take no responsibility if it fails to display.
  - **Videos:** may be embedded (e.g. a demo), but must **also** go in the same email as a separate attachment or link, so organizers can play them outside the deck if something breaks.
- **Backup network:** Keep at least one phone hotspot ready in case venue Wi-Fi drops.

## Judging

Two-stage evaluation (Task PDF, §5 & organizer FAQ 2026-12-06):

- **Preeliminations (`Sun 12:00–13:00`):** Three jurors judge **only the emailed presentation and the repository**. There is no table-by-table jury walk, so the deck and README must stand alone without us. They pick up to **10 finalists per category** (10 Software, 10 AI). Finalists announced at **13:15**.
- **Finals (`Sun 13:30`):** Presentation in front of audience & Jury — **5 min presentation + 3 min Q&A**, in **Polish** (English only with prior Jury consent). Tie-breaker: Jury Chair's vote (§5).

| Criterion | Weight | What wins points |
|---|---|---|
| Pomysłowość i innowacyjność rozwiązania | **30%** | Original approach to continuity, comms, or logistics in crisis (e.g. false-alarm filtering, dynamic evacuation/routing on outages, survival-time simulation) |
| Związek z tematyką (inżynieria odpornościowa) | **20%** | Smooth offline operation, no cloud dependency, unstable-link handling, transfer minimization, energy saving |
| Praktyczne zastosowanie | **20%** | Real utility for residents, volunteers, hospitals, or crisis HQs + complete end-to-end workflow from report to response |
| Design i łatwość interakcji | **20%** | Maximum readability (high contrast, clear hierarchy), intuitive without instructions, minimal clicks under stress |
| Kompletność i wartość wdrożeniowa | **10%** | Stable working prototype, proper sync & conflict resolution on reconnect, real deployment potential |

## Schedule

### Sunday deliverables

Both official deadlines are **Sun 12:00**; our internal targets and countdown are in [plan.md](plan.md#hackathon-schedule).

| Deadline | Deliverable | How |
|---|---|---|
| **Sun 12:00** | Multimedia presentation | Email to `katarzyna.kowalska@best.pw.edu.pl`, subject `[BHL][SW][Startup Tesla]`; deck as PDF or .pptx; demo video attached or linked in the same email ([rules](#logistics)) |
| **Sun 12:00** | Final code + docs describing the solutions & technologies | Merged to `main` on GitHub; commits after 12:00 are ignored |

### Full timetable

From organizer email (2026-12-03), Software Task PDF and organizer FAQ (2026-12-06):

| When | Event |
|---|---|
| Sat 2026-12-05, 08:30 | Registration opens (check-in, ID check, starter pack) |
| Sat 2026-12-05, 10:20 | Official opening ceremony & challenge briefing |
| Sat 2026-12-05, 12:00 | Coding starts (24h window begins) |
| Sat 2026-12-05, 14:00 | **GitHub repo email deadline** (`katarzyna.kowalska@best.pw.edu.pl`, subject `[BHL][SW][Startup Tesla]`) |
| Sat 2026-12-05, 14:30 | Coffee Break with VC by Kogito Ventures (open Q&A, no pitches) |
| Sat 2026-12-05, 23:00 | Quiet hours (cisza nocna) |
| Sun 2026-12-06, 09:00 | Breakfast |
| Sun 2026-12-06, 12:00 | **Coding ends — hard deadline** for the presentation email and final code + docs in repo |
| Sun 2026-12-06, 12:00–13:00 | Preeliminations (3 jurors pick up to 10 finalists per category from presentation + repo; no table visits) |
| Sun 2026-12-06, 13:15 | Finalists announced |
| Sun 2026-12-06, 13:30 | **Final presentations** (5 min presentation + 3 min Q&A) |
| Sun 2026-12-06, 16:30 | Official closing & winners announced |

## Eligibility & IP

- **Clean-slate & pre-existing code (§3 ust. 2–4):** Solution must be built during the 24h hackathon. Private pre-built solutions are prohibited (disqualification). Public open-source libraries/frameworks are allowed per their licenses. Pre-existing *public* own code requires prior disclosure to Organizers and Mentors.
- **GenAI (§3 ust. 2b):** Allowed (Copilot, ChatGPT, Gemini, Claude, etc.); team owns correctness, security, licensing, and must independently understand and defend the project.
- **IP & licenses (§7):** Economic and moral copyrights remain **100% with Participants**. 5-year non-exclusive, royalty-free promo/info license to Organizer (descriptions, screenshots, decks, photo/video); 5-year PR/Employer Branding license to Partners/Sponsors on basic project info only (no access to full source code, no commercial use without a separate agreement signed by all team members).
- **Software deployment (§4 ust. 3):** Working, testable prototype; deploy on a free public hosting platform where technically feasible so Jury can test it smoothly.

## Open questions

- [x] Confirm official team name for `[BHL][SW][Startup Tesla]` email subject before **Sat 14:00** (sent 2026-12-05)
- [ ] Confirm repo visibility (public vs shared with Jury) and pre-event tooling scaffold with Organizers/Mentors
