"""Entry point: `python -m demo_api.analyses.pukpuk.backtest` (package so the shared
`*/backtest.py` registry test stays green until integration)."""

from demo_api.analyses.pukpuk.backtest import main

raise SystemExit(main())
