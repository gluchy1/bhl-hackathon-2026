## What changed

-

## Verification

- [ ] `mise run fmt`
- [ ] `mise run check` (lint, docs/ledger, Python + TS SDK & golden-parity tests)

## Flood Engine & scope

- [ ] If `solution/engine/` or `solution/web/src/sdk/` changed: kept Python & TS SDK in sync and regenerated golden vectors (`mise run //solution:golden`)
- [ ] If engine/calibration changed: no truth-layer (`ems`, `ems_aoi`) leakage and no edits to pre-registered gates in `engine/backtest.py` (re-ran `mise run //solution:backtest` if results changed)
- [ ] Updated `submission/data-ledger.md` if `solution/` added an external host, dataset, or model
- [ ] Coordinated shared files / updated `prep/plan.md` ownership if needed
