# AGENTS.md

## Decision rules

- **Locked direction:** B2B2B Offline Flood Engine SDK + 3-zone A\* ([decision](prep/brief.md#decisions), [architecture](prep/methods.md#locked-architecture)); build only in [solution/](solution/AGENTS.md).
- **Scoring:** Prioritize what maximizes jury score ([judging criteria](prep/event.md#judging)) and unmet [product invariants](prep/brief.md#invariants).
- **Research cutoff:** After the idea-lock cutoff ([schedule](prep/plan.md#hackathon-schedule)) or once `solution/` is scaffolded, stop open-ended research, new ideation, and `examples/` prototyping — lock one idea and build `solution/` only.
- **Freeze:** Between the feature freeze and submission deadline ([schedule](prep/plan.md#hackathon-schedule)), only fix bugs and polish.
- **Claims:** Every published accuracy, latency, or benchmark figure traces to [approved claims](prep/brief.md#approved-claims) or `solution/docs/data.md`.
- **Ledger:** Add every external dataset, API, or pretrained model that `solution/` starts using to [the data ledger](submission/data-ledger.md) in the same PR; `examples/` stay out of it.

## Repo rules

- **Scope:** Read applicable nested `AGENTS.md` files before working in a directory; the nearest wins on conflicts.
- **Branching:** Before editing files, check `git branch` and start a fresh `<type>/<topic>` branch (or sibling `git worktree` for parallel sessions) from `origin/main` ([Git workflow](CONTRIBUTING.md#git-branches-and-prs)).
- **Parallel work (3 people + agents):** Claim your file/directory slice in [plan](prep/plan.md#active-ownership) before starting parallel work. Keep teammates and subagents on disjoint files/dirs — never edit shared indices, lockfiles, or generated files concurrently; integrate and run `mise run fmt && mise run check` in the main thread before opening a PR.
- **Tooling:** Use `mise` tasks for all automation and pin exact cross-OS versions in `mise.toml`. New subprojects under `examples/*` or `solution/` get a `mise.toml` exposing `test` (Python extends `py:test`) and `fmt`.
- **Contributing:** Read [CONTRIBUTING.md](CONTRIBUTING.md) before committing, opening PRs, handling secrets, adding large files, or editing agent docs.

## Where to look

- [event rules](prep/event.md), [challenges](prep/challenges.md), [ideas](prep/ideas.md#current-status) — before proposing features (ideation is closed).
- [product brief](prep/brief.md) — before writing public copy or changing core UX/product invariants.
- [validation playbook](prep/validation.md) — before writing a backtest, judging an idea Go/No-Go, or quoting any number.
- [data sources](prep/data-sources.md) & [methods](prep/methods.md) — before integrating external APIs, datasets, or choosing the stack/baseline.
- [plan](prep/plan.md) & [feedback](prep/feedback.md) — for active ownership, milestones, and raw mentor/jury notes.
- [archive](prep/archive/README.md) — when asked why an earlier direction was dropped.
- [submission](submission/submission.md), [pitch](submission/pitch.md), [team](submission/team.md) — for deliverables (never edit human placeholders).
