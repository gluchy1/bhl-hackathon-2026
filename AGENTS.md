# AGENTS.md

## Decision rules

- **Priority:** Prefer changes that satisfy the highest-priority unmet invariant in [product brief](prep/brief.md#invariants).
- **Claims:** Every published accuracy, latency, or benchmark figure traces to [approved claims](prep/brief.md#approved-claims) or `solution/docs/data.md`.
- **Ledger:** Add every external dataset, API, or pretrained model that `solution/` starts using to [the data ledger](submission/data-ledger.md) in the same PR; `examples/` stay out of it.

## Repo rules

- **Scope:** Read applicable nested `AGENTS.md` files before working in a directory; the nearest wins on conflicts.
- **Parallel work (3 people + agents):** Claim your file/directory slice in [plan](prep/plan.md#active-ownership) before starting parallel work. Keep teammates and subagents on disjoint files/dirs — never edit shared indices, lockfiles, or generated files concurrently; integrate and run `mise run fmt && mise run check` in the main thread before opening a PR.
- **Tooling:** Use `mise` tasks for all automation and pin exact cross-OS versions in `mise.toml`. New subprojects under `examples/*` or `solution/` get a `mise.toml` exposing `test` (Python extends `py:test`) and `fmt`.
- **Contributing:** Read [CONTRIBUTING.md](CONTRIBUTING.md) before committing, opening PRs, handling secrets, adding large files, or editing agent docs.

## Where to look

- [product brief](prep/brief.md) — before proposing features or writing public copy.
- [data sources](prep/data-sources.md) — before integrating external APIs or datasets.
- [methods](prep/methods.md) — before choosing the stack, architecture, or evaluation baseline.
- [plan](prep/plan.md) — for active ownership, milestones, and open decisions.
- [feedback](prep/feedback.md) — for raw mentor/jury notes (opinions, not decisions).
- [archive](prep/archive/README.md) — when asked why an earlier direction was dropped.
- [team](submission/team.md) — for teammate roles (never edit human placeholders).
