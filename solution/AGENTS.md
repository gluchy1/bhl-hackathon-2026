# solution

Run these steps only while this directory contains only this file and its `CLAUDE.md` pointer.

1. Confirm stack choices in [methods.md](../prep/methods.md), invariants in [brief.md](../prep/brief.md#invariants), and the proposed solution spec in [flood-prediction-proposal.md](../prep/flood-prediction-proposal.md) (once team-approved); copy patterns from `../examples/` rather than importing them.
2. Add `solution/mise.toml` exposing `dev`, `fmt`, and `test` (Python extends `py:test`) with exact cross-OS tool pins.
3. Build one thin vertical slice with offline tests (zero `unittest.mock`; mark live API tests `@pytest.mark.network`). Store raw data in `solution/data/` (ignored) and small offline-demo fixtures in `solution/demo-data/` (Git LFS) so demos survive venue Wi-Fi failure.
4. Add `solution/README.md` (and `solution/docs/` if needed), update links in [root AGENTS.md](../AGENTS.md), and replace this file with concise local operational rules (max 12 lines).
