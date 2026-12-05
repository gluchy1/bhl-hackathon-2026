"""`python -m demo_api.analyses.reachcheck.backtest` entry point.

The backtest is a package (not `backtest.py`) so the shared `backtest_all` suite list and its
test stay untouched until the integration PR adds Reach-Check.
"""

from demo_api.analyses.reachcheck.backtest import main

raise SystemExit(main())
