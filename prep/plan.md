# Plan & Ownership

## Active ownership

Claim disjoint files/directories before launching parallel human or agent work.

| Area / Path | Owner | Branch / Worktree | Status | Next handoff |
|---|---|---|---|---|
| `prep/`, `submission/`, `AGENTS.md` (knowledge-base freeze) | @gluchy1 + agent | `feat/offline-flood-engine-sdk` | in review (SDK PR) | merge with the SDK PR |
| `solution/data_pipeline/`, `solution/engine/`, `solution/tests/`, `solution/docs/` | @gluchy1 + agent | `feat/offline-flood-engine-sdk` | in review (SDK PR) | team sign-off of the backtest verdict |
| `solution/web/` (TS SDK + offline map sandbox) | @gluchy1 + agent | `feat/offline-flood-engine-sdk` | in review (SDK PR) | demo rehearsal before `Sun 09:30` |
| `.github/workflows/release.yml` | @gluchy1 + agent | `feat/offline-flood-engine-sdk` | in review (SDK PR) | `v0.1.0` from `main` after merge |

## Before the event

- [ ] Fill `submission/team.md` by hand (GitHub Collaborators `@gluchy1`, `@dondoggo`, `@JakupBee` and `.github/CODEOWNERS` updated 2026-12-05)
- [ ] Verify `mise run doctor && mise run check` passes on all 3 laptops (verified on `@JakupBee`'s laptop; confirm on the other 2)
- [ ] Answer remaining open questions in [event.md](event.md#open-questions) via Discord / kickoff (website & Regulamin facts verified 2026-12-05)
- [ ] Prepare a backup phone hotspot and verify required API keys in `.env`
- [x] Submit GitHub repo link to `katarzyna.kowalska@best.pw.edu.pl` with subject `[BHL][SW][Startup Tesla]` by **Sat 14:00** (sent 2026-12-05; [event.md](event.md#logistics), Task PDF & Regulamin §3 ust. 5)

## Hackathon schedule

| Milestone | Exit criterion |
|---|---|
| Kickoff / ideation (`Sat 10:20–12:00`) | Track locked (**Software**); idea chosen in [ideas.md](ideas.md). Invariants locked in [brief.md](brief.md#invariants). |
| Repo & vertical slice (`Sat 12:00–14:00`) | Repo email sent to `katarzyna.kowalska@best.pw.edu.pl` by **14:00**; `solution/` scaffolded (`solution/AGENTS.md`) with end-to-end path + offline tests passing. |
| Mentoring checkpoint (`Sat afternoon`) | Working end-to-end flow on real or realistic sample data; business/user case checked with mentors (note Coffee Break with VC at **14:30**). |
| **Idea lock / research cutoff (`Sat 20:00`)** | **Hard stop on open-ended research, new idea proposals, and `examples/` prototyping** (or earlier once `solution/` is scaffolded). Winning idea locked in [ideas.md](ideas.md), invariants locked in [brief.md](brief.md#invariants), stack locked in [methods.md](methods.md); all agents switch strictly to building `solution/` (targeted technical lookups for `solution/` only). |
| **Feature freeze (`Sun 09:30–10:00`)** | **Only bugfixes and polish after this point** (deck due **11:45**!). Backup demo video recorded externally. One full 5-min pitch rehearsal done. |
| Presentation & portal buffer (`Sun 11:30–11:45`) | Multimedia presentation emailed to `katarzyna.kowalska@best.pw.edu.pl` by **11:45**; every field of [submission.md](../submission/submission.md) and [data-ledger.md](../submission/data-ledger.md) verified. |
| Hard deadline (`Sun 12:00`) | Final code & docs (solutions + technologies) pushed to `main`; ready for preeliminations (`12:00–13:00`) & finals (`13:30`, 5+3 min). |

## Open decisions

- None blocking. The direction is locked: **B2B2B Offline Flood Engine SDK + 3-zone A\*** ([brief.md#decisions](brief.md#decisions), [ideas.md#current-status](ideas.md#current-status)); stack in [methods.md](methods.md#locked-architecture). `solution/` is the only build target; no new ideation or `examples/` work.
- Remaining human tasks: fill [team.md](../submission/team.md) roles, record the backup demo video, and sign off the backtest verdict in `solution/docs/data.md` (the team, not an agent, signs verdicts per [validation.md](validation.md#pipeline)).
