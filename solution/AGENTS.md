# solution

- Scope: B2B2B Offline Flood Engine SDK only ([decision](../prep/brief.md#decisions), [architecture](../prep/methods.md#locked-architecture)); never import from `../examples/`.
- Layout: `data_pipeline/` (fetch + build `RegionPack`), `engine/` (Python reference: flood field, A\*, calibration, backtest), `web/` (TS SDK in `src/sdk/` + offline PWA), `demo-data/packs/` (LFS, served by the PWA), `docs/data.md` (results), [`docs/frontend-design.md`](docs/frontend-design.md) (UI guidelines).
- Tasks: `mise run dev` · `preview` (Service Worker, airplane-mode test) · `build-packs` (network) · `backtest` · `fmt` · `test`.
- Engine changes go to Python and `web/src/sdk/` together, then regenerate golden vectors (`uv run python -m engine.golden`); both test suites must pass.
- The engine may never read truth layers (`ems`, `ems_aoi`); only the backtest scores against them.
- Backtest gates in `engine/backtest.py` are pre-registered: never edit thresholds after a run; add rows instead.
- Tests: zero `unittest.mock`; live API tests get `@pytest.mark.network`. Raw data stays in ignored `data/`.
- Every external host in non-test code goes into [the data ledger](../submission/data-ledger.md) in the same PR.
