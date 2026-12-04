# solution

Run these steps only while this directory contains only this file.

1. Confirm stack choices in [methods.md](../prep/methods.md) and invariants in [brief.md](../prep/brief.md#invariants).
2. Add `solution/mise.toml` exposing `dev`, `fmt`, and `test` (Python extends `py:test`) with exact cross-OS tool pins.
3. Build one thin vertical slice with offline tests (zero `unittest.mock`; mark live API tests `@pytest.mark.network`).
4. Add `solution/docs/` if needed, update links in [root AGENTS.md](../AGENTS.md), and replace this file with concise local operational rules and gotchas (max 12 lines).
