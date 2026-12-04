# examples

- Throwaway spikes, API probes, and reference prototypes only; `solution/` never imports from `examples/`.
- Sources used only in `examples/` stay out of [data-ledger.md](../submission/data-ledger.md).
- Any kept subproject under `examples/<name>/` must add a `mise.toml` exposing `test` (Python extends `py:test`) and `fmt` so root `mise run check` and `mise run fmt` cover it automatically.
