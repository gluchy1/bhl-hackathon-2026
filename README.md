<div align="center">

# ⚡ BHL Hackathon 2026

**Build fast together — 3 teammates, parallel agents, clean Git.**

Our team's workspace for BHL Hackathon 2026 — **Offline Flood Engine SDK** (B2B2B on-device flood prediction + 3-zone, time-aware A\* router).

![Team](https://img.shields.io/badge/Team-3%20builders-0b4ea2?style=flat-square)
![Workflow](https://img.shields.io/badge/Workflow-PRs%20%2B%20Agents-0b4ea2?style=flat-square)
![Toolchain](https://img.shields.io/badge/Toolchain-mise%20%2B%20uv%20%2B%20ruff-0b4ea2?style=flat-square)

</div>

## Repository

| Path | Contents |
|---|---|
| [`solution/`](solution/README.md) | **Offline Flood Engine SDK** — Python reference engine, TypeScript SDK, offline PWA sandbox, and `RegionPack` pipeline |
| [`submission/`](submission/) | Pitch outline, portal submission draft, data ledger, and team roles |
| [`prep/`](prep/) | Event rules, challenges, idea scoring, data sources, methods, and ownership plan |
| [`examples/`](examples/) | Pre-lock starter scaffold (frozen; not part of `solution/`) |
| [`scripts/`](scripts/) | Environment health, doc/ledger verification, and commit-title checks |

## Get started

1. Install [mise](https://mise.jdx.dev/getting-started.html) (with shell activation or shims on `PATH` so Git hooks find `git-lfs`), then run:
   ```sh
   mise trust --all && mise install && mise exec -- git lfs install && mise exec -- git lfs pull && mise run hooks && mise run doctor
   ```
2. Run the offline map sandbox with `cd solution && mise run dev` (or `mise run preview` for the Service Worker airplane-mode test; see [solution/README.md](solution/README.md)). Copy `.env.example` to `.env` only if external keys are needed, and verify with `mise run check`.
3. Everything else — rules, plan, ownership, and deliverables — is indexed in [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Team workflow

- Claim your file/directory slice in [prep/plan.md](prep/plan.md#active-ownership) before launching parallel work or agents.
- Work on a short-lived `<type>/<topic>` branch (or sibling `git worktree`) so teammates never collide on shared files.
- Run `mise run fmt` and `mise run check`, open a PR with a Conventional Commit title, get a quick teammate review, and squash-merge on green CI.

## Releases & packages

- Pushing an annotated SemVer tag (`v0.1.0-rc.1` for prereleases, `v1.0.0` for stable) on a green `main` commit triggers [.github/workflows/release.yml](.github/workflows/release.yml), which verifies `mise run check` + `mise run backtest` and attaches `region-packs-<tag>.tar.gz`, `flood-sdk-pwa-<tag>.tar.gz`, `backtest-data.md`, and `SHA256SUMS.txt` to the GitHub Release (details in [CONTRIBUTING.md](CONTRIBUTING.md#releases-tags-and-packages)).
