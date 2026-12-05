# demo-starter

- Keep shared backend modules (`jobs/`, `spa.py`, `openapi.py`) free of concrete analysis imports.
- Register new analyses only in `src/demo_api/analyses/__init__.py` (`ANALYSES`).
- Register new frontend demos by setting `staticData.demo` in `web/src/routes/<name>.tsx`.
- After editing FastAPI models or routes, run `mise run gen` from this directory so `check:client` passes.
- Run `mise run test` (or root `mise run check`) before committing.
