import type { ReactNode } from "react";
import type { FieldSummary, PackSource, RouteComparison } from "@/sdk";
import { kb, ms, num } from "@/lib/format";
import type { Badge } from "@/lib/network";
import { card } from "./styles";

const BUDGET_MS = 20;

function Row({ k, v, sub }: { k: ReactNode; v: ReactNode; sub?: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-1">
      <span className="text-ink-muted">{k}</span>
      <span className="text-right tabular-nums">
        {v}
        {sub && <span className="block text-xs text-ink-muted">{sub}</span>}
      </span>
    </div>
  );
}

const disclosure = "rounded-card border border-line bg-surface";
const disclosureSummary =
  "flex min-h-10 cursor-pointer items-center px-4 font-mono text-xs select-none";
const code =
  "overflow-auto border-t border-line bg-page p-3 font-mono text-xs leading-relaxed text-ink";

function Json({ title, value }: { title: string; value: unknown }) {
  return (
    <details className={disclosure}>
      <summary className={disclosureSummary}>{title}</summary>
      <pre className={`${code} max-h-64`}>
        {JSON.stringify(
          value,
          (_k, v: unknown) =>
            typeof v === "number" && !Number.isInteger(v) ? Number(v.toFixed(4)) : v,
          2,
        )}
      </pre>
    </details>
  );
}

export function TelemetryCard({
  summary,
  comparison,
  packBytes,
  packSource,
  loadMs,
  network,
}: {
  summary: FieldSummary | null;
  comparison: RouteComparison | null;
  packBytes: number;
  packSource: PackSource | null;
  loadMs: number;
  network: Badge;
}) {
  const fieldMs = summary?.computeMs ?? 0;
  const routeMs = comparison?.computeMs ?? 0;
  const total = fieldMs + routeMs;
  const n = comparison?.naive;
  const a = comparison?.aware;
  return (
    <section className="space-y-3 px-5 py-4">
      <div>
        <h2 className="text-xl leading-tight">SDK Telemetry &amp; B2B Integration Preview</h2>
        <p className="mt-1 text-sm text-ink-muted">
          Wszystkie liczby z bieżącego wywołania SDK na tym urządzeniu.
        </p>
      </div>

      <div className={`${card} p-4 text-sm`}>
        <Row
          k="computeMs · predictFloodField()"
          v={summary ? ms(fieldMs) : "—"}
          sub={summary ? `${num(summary.cells)} komórek` : undefined}
        />
        <Row
          k="routeMs · compareWithNaiveAStar()"
          v={comparison ? ms(routeMs) : "—"}
          sub={
            comparison
              ? `naive ${ms(n?.compute_ms ?? 0)} • aware ${ms(a?.compute_ms ?? 0)}`
              : undefined
          }
        />
        <Row
          k="Razem / budżet"
          v={
            summary ? (
              <span className={total <= BUDGET_MS ? undefined : "font-medium text-caution"}>
                {ms(total)} / {BUDGET_MS} ms
              </span>
            ) : (
              "—"
            )
          }
        />
        <div className="my-2 border-t border-line" />
        <Row k="Sieć" v={network.label} />
        <Row
          k="RegionPack"
          v={packSource ? kb(packBytes) : "—"}
          sub={packSource ? (packSource === "cache" ? "IndexedDB" : "fetch/SW") : undefined}
        />
        {packSource && <Row k="Ładowanie + parse + warm-up" v={ms(loadMs)} />}
        {summary && (
          <Row
            k="Komórki mokre P10 / P50 / P90"
            v={`${num(summary.wetP10)} / ${num(summary.wetP50)} / ${num(summary.wetP90)}`}
          />
        )}
      </div>

      <div className="space-y-2">
        {summary && <Json title="predictFloodField() → summary" value={summary} />}
        {a && <Json title="routeFloodAwareAStar() → RouteResult" value={a} />}
        {comparison && (
          <Json
            title="compareWithNaiveAStar() → deltas"
            value={{
              extraDistanceM: comparison.extraDistanceM,
              extraTimeS: comparison.extraTimeS,
              avoidedWetM: comparison.avoidedWetM,
              computeMs: comparison.computeMs,
              naive: {
                status: n?.status,
                distance_m: n?.distance_m,
                time_s: n?.time_s,
                caution_m: n?.caution_m,
                blocked_m: n?.blocked_m,
              },
            }}
          />
        )}
        <details className={disclosure}>
          <summary className={disclosureSummary}>Integracja (TypeScript)</summary>
          <pre className={code}>{`import { FloodEngine } from "@/sdk";

const engine = await FloodEngine.load("nysa-2024"); // offline-cached
const input = { stage_cm: 420, rate_cm_h: 5, horizon_h: 2 };
const field = engine.predict(input);   // P10/P50/P90 + p_flood
const cmp = engine.compare(input, {
  start: [lon, lat], goal: [lon, lat], d_crit_m: 0.3,
});
if (cmp.aware.status === "NO_SAFE_ROUTE") holdDispatch();`}</pre>
        </details>
      </div>
    </section>
  );
}
