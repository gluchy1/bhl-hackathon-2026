# BHL 2026 — Demo Workbench (`examples/demo-starter`)

Czysty szkielet aplikacji multi-demo (FastAPI + React + TanStack Router/Query + Orval + Tailwind/shadcn + Vite+) do szybkiego prototypowania i porównywania wielu pomysłów w jednym interfejsie.

## Uruchomienie

Wszystkie polecenia uruchamiaj z katalogu `examples/demo-starter`:

```bash
# Tryb deweloperski: FastAPI (:8000) + Vite (:5173 z proxy /api)
mise run dev

# Build produkcyjny serwowany z jednego originu (http://localhost:8000)
mise run serve

# Regeneracja OpenAPI -> klient TanStack Query (Orval) -> routeTree.gen.ts
mise run gen

# Pełna weryfikacja (format, lint, typy Python + TS, testy, spójność klienta, build)
mise run test

# Backtest offline (Baseline vs Candidate -> tabela Markdown + honest misses)
mise run backtest
```

Z katalogu głównego repozytorium `mise run check` i `mise run fmt` automatycznie obejmują ten podprojekt.

## Architektura w skrócie

- **Backend (`src/demo_api/`):**
  - `jobs/store.py` — generyczny `JobStore` w pamięci (zadania indeksowane hashem `(kind, request)`, osobny katalog cache na dysku `data/processed/<kind>/`).
  - `analyses/<kind>/` — wtyczkowe analizy (`models.py`, `pipeline.py`, `router.py`) rejestrowane w jednym miejscu: `analyses/__init__.py` (`ANALYSES`).
  - `openapi.py` & `spa.py` — eksport schematu OpenAPI bez uruchamiania wątków i serwowanie zbudowanego SPA (`web/dist`) z fallbackiem na `index.html`.
- **Frontend (`web/src/`):**
  - `lib/demos.ts` — auto-rejestracja dem przez `staticData.demo` na trasie TanStack Routera (bez edytowania wspólnych list).
  - `components/demo-page.tsx` — wspólny układ: panel `setup` + `action` (postęp kroków/błędy), centralny `stage` na wizualizację oraz panel `results` (`Headline`, `StatList`, `Footnote`) + mobilny sheet.
  - `lib/use-job.ts` — idempotentne uruchamianie i polling zadań powiązany ze stanem w URL (`searchParams`).

## Jak dodać nowe demo/pomysł w 5 minut

1. **Skopiuj analizę na backendzie:** utwórz katalog `src/demo_api/analyses/<nazwa>/` na wzór `analyses/sample/` (`models.py`, `pipeline.py`, `router.py`). Zdefiniuj modele `Request`/`Result`/`Job(JobBase)`, kroki w `steps` oraz logikę w `run(request, out_dir, on_step)`.
2. **Zarejestruj analizę:** dopisz jeden wpis `Analysis(MyPipeline(), my_router)` do listy `ANALYSES` w `src/demo_api/analyses/__init__.py`.
3. **Wygeneruj typowanego klienta API:** uruchom `mise run gen` — automatycznie odświeży `web/openapi.json`, hooki React Query w `web/src/api/generated/` i drzewo tras.
4. **Dodaj ekran i trasę na froncie:** skopiuj `web/src/features/sample/` do `web/src/features/<nazwa>/` (formularz, widok wyników, centralny `stage` i schemat `search.ts`) oraz utwórz `web/src/routes/<nazwa>.tsx` z `staticData: { demo: { label, description, tags, icon, accent, order } }`.
5. **Zweryfikuj całość:** uruchom `mise run gen` (zaktualizuje `routeTree.gen.ts` i zaktualizuj test listy tras w `web/src/lib/demos.test.ts`), a następnie `mise run test` — nowe demo pojawi się automatycznie na stronie głównej `/` i w switcherze w prawym górnym rogu.

## Jak zrobić backtest pomysłu i przenieść liczby do `docs/data.md`

1. **Uruchom domyślny backtest offline:**
   ```bash
   mise run backtest
   ```
   Polecenie porównuje proste baseline'y (średnia stała i heurystyka długości) z metodą kandydującą (`SamplePipeline`), wypisuje gotową tabelę Markdown oraz listę przypadków nieudanych (*honest misses*).
2. **Podmień zbiór na realny holdout i zapisz surowy raport JSON** (katalog `data/` jest w `.gitignore`):
   ```bash
   mise run backtest -- --dataset path/to/holdout.json --out data/backtests/latest.json
   ```
   Obsługiwane formaty: `.json`, `.jsonl`, `.csv` oraz `.parquet` (gdy w środowisku jest `pyarrow` lub `pandas`).
3. **Przenieś wyniki do dokumentacji:** wklej wygenerowaną tabelę i sekcję `Limits / Honest misses` do `solution/docs/data.md` (`## Evaluation & Backtest`), a kluczowe, zweryfikowane liczby wpisz do `prep/brief.md#approved-claims` wraz z komendą i datą uruchomienia.
