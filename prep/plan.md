# Plan & Ownership

## Active ownership

Claim disjoint files/directories before launching parallel human or agent work.

| Area / Path | Owner | Branch / Worktree | Status | Next handoff |
|---|---|---|---|---|

## Before the event

- [ ] Fill `submission/team.md` by hand (GitHub Collaborators `@gluchy1`, `@dondoggo`, `@JakupBee` and `.github/CODEOWNERS` updated 2026-12-05)
- [ ] Verify `mise run doctor && mise run check` passes on all 3 laptops (verified on `@JakupBee`'s laptop; confirm on the other 2)
- [ ] Answer remaining open questions in [event.md](event.md#open-questions) via Discord / kickoff (website & Regulamin facts verified 2026-12-05)
- [ ] Prepare a backup phone hotspot and verify required API keys in `.env`
- [ ] Submit public/shared repository link to Organizer by **Sat 14:00** (within **2 hours** of 12:00 coding start; [event.md](event.md#logistics), Regulamin §3 ust. 5)

## Hackathon schedule

| Milestone | Exit criterion |
|---|---|
| Kickoff / ideation (`Sat 10:20–12:00`) | Track locked (**Software**); idea chosen in [ideas.md](ideas.md). Invariants locked in [brief.md](brief.md#invariants). |
| Repo & vertical slice (`Sat 12:00–14:00`) | Repo link submitted by **14:00**; `solution/` scaffolded (`solution/AGENTS.md`) with end-to-end path + offline tests passing. |
| Mentoring checkpoint (`Sat afternoon`) | Working end-to-end flow on real or realistic sample data; business/user case checked with mentors (note Coffee Break with VC at **14:30**). |
| **Feature freeze (`Sun 09:30–10:00`)** | **Only bugfixes and polish after this point** (presentations start at **12:30**, 30 min after coding ends). Backup demo video recorded externally. One full pitch rehearsal done. |
| Portal buffer (`Sun 11:30`) | Every field of [submission.md](../submission/submission.md) and [data-ledger.md](../submission/data-ledger.md) complete and verified. |
| Hard deadline (`Sun 12:00`) | Final code & docs pushed to `main`; pitch deck and backup demo ready for **12:30** presentations. |

## Open decisions

- Track locked: **Software**; select idea and target stack after challenge prompt kickoff.
