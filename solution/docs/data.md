# Solution Data & Evaluation

Document how external inputs enter the solution, how models/heuristics are evaluated, and where the method fails. Keep external API/dataset specs in [data sources](../../prep/data-sources.md) and register every external source in [the data ledger](../../submission/data-ledger.md).

## Data Pipeline

- **Inputs:** list raw datasets, APIs, and offline fixtures stored under `solution/demo-data/`.
- **Processing & caching:** note deterministic preprocessing steps and local cache paths under `solution/data/`.

## Evaluation & Backtest

Run `mise run backtest` (copy the harness pattern from `examples/demo-starter/src/demo_api/backtest.py`) on a held-out split and paste the generated table below. Promote headline numbers to [approved claims](../../prep/brief.md#approved-claims) with the exact command and date.

- **Holdout split:** describe dataset, sample size (`n`), split/cutoff rule, and command used.

| Model | MAE | Median AE | P90 AE | Within tolerance | Precision / Recall | P50 latency (ms) |
|---|---|---|---|---|---|---|
| Baseline (naive / heuristic) | — | — | — | — | — | — |
| **Candidate model** | **—** | **—** | **—** | **—** | **—** | **—** |

### Limits / Honest misses

Record concrete cases where the candidate underperforms, fails silently, or loses to the baseline:

- Record case ID, expected vs predicted output, and root cause after the first holdout run.
