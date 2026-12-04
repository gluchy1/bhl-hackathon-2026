# Contributing

## Git, branches, and PRs

- Every change lands on `main` via a PR from a short-lived `<type>/<topic>` branch (or sibling `git worktree` for parallel agent sessions); squash-and-merge only, delete branch on merge.
- Use Conventional Commits (`feat`, `fix`, `docs`, `perf`, `refactor`, `chore`, `ci`, `test`, `build`) for commit messages and PR titles. Keep bodies empty unless noting `BREAKING CHANGE:` or human `Co-authored-by:`; no AI-tool banners.
- Run `mise run fmt` and `mise run check` before opening a PR. Request a quick teammate review, merge only on green CI, and fix a red `main` first.

## Large files

- Keep raw data, caches, and model weights in ignored `data/` dirs; share small fixtures and media via Git LFS ([.gitattributes](.gitattributes)).
- Host large final demo recordings externally and commit the link.

## Secrets

- Store keys in ignored root `.env`; document names and setup instructions in [.env.example](.env.example). Share via one-time links; rotate leaked secrets immediately.

## Writing agent docs

- Applies to every `AGENTS.md` and docs under `prep/`, `solution/docs/`, and `submission/` (`README.md` is for humans).
- Keep one owner per decision/fact/gotcha (link via `#anchor`); let code and config own what they enforce; keep cross-task rules in `AGENTS.md` and detail behind trigger links.
- Key temporary rules to observable repo state (not calendar dates); date and cite external observations; `git mv` retired plans to `prep/archive/` and verify with `mise run check:docs`.
