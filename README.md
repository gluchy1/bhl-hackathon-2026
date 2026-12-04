# BHL Hackathon 2026

Collaborative 3-person hackathon workspace built for parallel human + AI-agent development with clean Git/PR hygiene.

## Repository

| Path | Contents |
|---|---|
| [solution/](solution/) | Production application (stack chosen at hackathon kickoff) |
| [submission/](submission/) | Deliverables, external data ledger, and team roles |
| [prep/](prep/) | Problem brief, external API notes, architecture decisions, and ownership plan |
| [examples/](examples/) | Runnable experiments, API spikes, and throwaway prototypes |
| [scripts/](scripts/) | Repo health, doc/ledger verification, and commit-title checks |

## Get started

1. Install [mise](https://mise.jdx.dev/getting-started.html), then bootstrap the pinned team environment:
   ```sh
   mise trust --all
   mise install
   mise exec -- git lfs install
   mise exec -- git lfs pull
   mise run hooks
   mise run doctor
   ```
2. If the project requires API keys, copy `.env.example` to `.env` and fill in the keys.
3. Verify everything locally with `mise run check`.
4. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the Git/PR workflow and [AGENTS.md](AGENTS.md) for agent rules and the knowledge index.

## 3-person workflow

- Claim your file/directory slice in [prep/plan.md](prep/plan.md#active-ownership) before starting parallel work or launching agents.
- Work on a short-lived `<type>/<topic>` branch (or sibling `git worktree`) so teammates and agents never collide on the same files.
- Before opening a PR, run `mise run fmt` and `mise run check`, request a quick teammate review, and squash-merge on green CI.
