# Contributing

## Git, branches, and PRs

- Every change lands on `main` via a PR from a short-lived `<type>/<topic>` branch created with `git checkout --no-track -b <type>/<topic> origin/main` (or sibling `git worktree` for parallel agent sessions); squash-and-merge only, delete branch on merge.
- Active build target is [solution/](solution/AGENTS.md) (Offline Flood Engine SDK); keep Python and TS SDK in sync via golden vectors and do not add new `examples/` spikes.
- Use Conventional Commits (`feat`, `fix`, `docs`, `perf`, `refactor`, `chore`, `ci`, `test`, `build`) for commit messages and PR titles. Keep commit bodies empty unless noting `BREAKING CHANGE:` or human `Co-authored-by:`; no AI-tool banners in commits or PRs.
- Run `mise run fmt` and `mise run check` before pushing (`git push -u origin <branch>`) and opening a PR via `gh pr create --base main --head <branch>` using the sections in [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md). Request a quick teammate review, merge only on green CI, and fix a red `main` first.

## Large files

- Keep raw data, caches, and model weights in ignored `data/` dirs; share RegionPacks (`solution/demo-data/packs/`) and media via Git LFS ([.gitattributes](.gitattributes), `git lfs pull --include "solution/**"`).
- Host large final demo recordings externally and commit the link.

## Releases, tags, and packages

- Tag only a green `main` commit with an annotated SemVer tag (`git tag -a vX.Y.Z -m "Release vX.Y.Z" && git push origin vX.Y.Z`); hyphenated tags (e.g. `v0.1.0-rc.1`) publish as GitHub prereleases. Never move or re-tag a published release — cut the next patch/rc tag instead.
- [.github/workflows/release.yml](.github/workflows/release.yml) runs `mise run check` and `mise run backtest`, then publishes versioned packages (`region-packs-<tag>.tar.gz`, `flood-sdk-pwa-<tag>.tar.gz`, `backtest-data.md`) with `SHA256SUMS.txt` and an auto-generated changelog; never upload release assets manually.
- Keep package manifests (`solution/pyproject.toml`, `solution/web/package.json`) aligned with the release version in a PR on `main` before tagging.

## Secrets

- Store keys in ignored root `.env`; document names and setup instructions in [.env.example](.env.example). Share via one-time links; rotate leaked secrets immediately.

## Writing agent docs

- Applies to every `AGENTS.md` and docs under `prep/`, `solution/docs/`, and `submission/` (`README.md` is for humans).
- Keep one owner per decision/fact/gotcha (link via `#anchor`); let code and config own what they enforce; keep cross-task rules in `AGENTS.md` and detail behind trigger links.
- Key temporary rules to observable repo state (not calendar dates); date and cite external observations; `git mv` retired plans to `prep/archive/` and verify with `mise run check:docs`.
