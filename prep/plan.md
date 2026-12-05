# Plan & Ownership

## Active ownership

Claim disjoint files/directories before launching parallel human or agent work.

| Area / Path | Owner | Branch / Worktree | Status | Next handoff |
|---|---|---|---|---|
| `prep/pulsegrid.md`, `prep/ideas.md` (#1) | `@JakupBee` | `docs/pulsegrid-spec` (PR #8) | open PR | teammate review & squash-merge |
| `prep/lifeclock-pro.md`, `prep/ideas.md` (#2), `prep/methods.md` | `@JakupBee` | `docs/lifeclock-pro-spec` (PR #9) | open PR | teammate review & squash-merge |
| `prep/tarczapass.md`, `prep/ideas.md` (#7), `prep/methods.md`, `submission/pitch.md` | `@JakupBee` | `docs/tarczapass-spec` (PR #10) | open PR | teammate review & squash-merge |
| `prep/research/*`, `prep/ideas.md` (intro) | `@gluchy1` | `docs/idea-research` (PR #7) | open PR | teammate review & squash-merge |
| `AGENTS.md`, `prep/validation.md`, `prep/ideas.md` (cards), `examples/demo-starter/**` (red-team) | `@gluchy1` | `test/redteam-all` (PR #6) | open PR | teammate review & squash-merge |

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
| **Feature freeze (`Sun 09:30–10:00`)** | **Only bugfixes and polish after this point** (deck due **11:45**!). Backup demo video recorded externally. One full 5-min pitch rehearsal done. |
| Presentation & portal buffer (`Sun 11:30–11:45`) | Multimedia presentation emailed to `katarzyna.kowalska@best.pw.edu.pl` by **11:45**; every field of [submission.md](../submission/submission.md) and [data-ledger.md](../submission/data-ledger.md) verified. |
| Hard deadline (`Sun 12:00`) | Final code & docs (solutions + technologies) pushed to `main`; ready for preeliminations (`12:00–13:00`) & finals (`13:30`, 5+3 min). |

## Open decisions

- Track locked: **Software** (Cyfrowa Tarcza); pick winning idea from [ideas.md](ideas.md) and lock stack in [methods.md](methods.md).
