import type { ReactNode } from "react";
import type { FieldSummary, PackSource, RouteComparison, RouteResult } from "@/sdk";
import { km, kb, minutes, ms, num, signed } from "@/lib/format";

const BUDGET_MS = 20;

function Row({ k, v, sub }: { k: string; v: ReactNode; sub?: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-0.5">
      <span className="text-xs text-slate-400">{k}</span>
      <span className="text-right text-xs text-slate-100 tabular-nums">
        {v}
        {sub && <span className="ml-1 text-slate-500">{sub}</span>}
      </span>
    </div>
  );
}

function Json({ title, value }: { title: string; value: unknown }) {
  return (
    <details className="group rounded border border-slate-800">
      <summary className="cursor-pointer px-2 py-1 font-mono text-[11px] text-slate-300 select-none">
        {title}
      </summary>
      <pre className="max-h-64 overflow-auto border-t border-slate-800 bg-slate-950 p-2 font-mono text-[10.5px] leading-snug text-slate-300">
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

function routeCells(r: RouteResult | undefined, field: "distance_m" | "time_s") {
  if (!r || r.status !== "OK") return "—";
  return field === "distance_m" ? km(r.distance_m) : minutes(r.time_s);
}

export function TelemetryCard({
  summary,
  comparison,
  packBytes,
  packSource,
  loadMs,
  dCritM,
}: {
  summary: FieldSummary | null;
  comparison: RouteComparison | null;
  packBytes: number;
  packSource: PackSource | null;
  loadMs: number;
  dCritM: number;
}) {
  const fieldMs = summary?.computeMs ?? 0;
  const routeMs = comparison?.computeMs ?? 0;
  const total = fieldMs + routeMs;
  const n = comparison?.naive;
  const a = comparison?.aware;
  const both = n?.status === "OK" && a?.status === "OK";
  return (
    <div className="space-y-3 p-4">
      <div>
        <h2 className="text-sm font-semibold text-slate-100">
          SDK Telemetry &amp; B2B Integration Preview
        </h2>
        <p className="text-[11px] text-slate-500">
          Wszystkie liczby z bieżącego wywołania SDK na tym urządzeniu.
        </p>
      </div>

      <div className="rounded border border-slate-800 bg-slate-900/50 p-2.5">
        <Row
          k="predictFloodField()"
          v={summary ? ms(fieldMs) : "—"}
          sub={summary ? `${num(summary.cells)} komórek` : undefined}
        />
        <Row
          k="compareWithNaiveAStar()"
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
              <span className={total <= BUDGET_MS ? "text-emerald-300" : "text-amber-300"}>
                {ms(total)} / {BUDGET_MS} ms
              </span>
            ) : (
              "—"
            )
          }
        />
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

      <div className="rounded border border-slate-800 bg-slate-900/50 p-2.5">
        <div className="mb-1 grid grid-cols-[1fr_auto_auto] gap-x-3 text-[11px] text-slate-500">
          <span />
          <span className="w-20 text-right">dystans</span>
          <span className="w-16 text-right">czas</span>
        </div>
        {(
          [
            ["Baseline Shortest A*", n, "text-red-300"],
            ["Flood-Aware A*", a, "text-emerald-300"],
          ] as const
        ).map(([label, r, cls]) => (
          <div
            key={label}
            className="grid grid-cols-[1fr_auto_auto] gap-x-3 py-0.5 text-xs tabular-nums"
          >
            <span className={`whitespace-nowrap ${cls}`}>
              {label}
              {r && r.status !== "OK" && (
                <span className="block font-mono text-[10px] text-amber-300">{r.status}</span>
              )}
            </span>
            <span className="w-20 text-right text-slate-100">{routeCells(r, "distance_m")}</span>
            <span className="w-16 text-right text-slate-100">{routeCells(r, "time_s")}</span>
          </div>
        ))}
        {comparison && (
          <div className="mt-1.5 border-t border-slate-800 pt-1.5">
            <Row
              k="Δ dystans / czas"
              v={
                both
                  ? `${signed(km(Math.abs(comparison.extraDistanceM)), comparison.extraDistanceM)} / ${signed(minutes(Math.abs(comparison.extraTimeS)), comparison.extraTimeS)}`
                  : "—"
              }
            />
            <Row
              k="Ominięte mokre odcinki"
              v={`${num(comparison.avoidedWetM, 0)} m`}
              sub={`d_crit ${num(dCritM * 100, 0)} cm`}
            />
            <Row
              k="Baseline: CAUTION / BLOCKED"
              v={n?.status === "OK" ? `${num(n.caution_m, 0)} / ${num(n.blocked_m, 0)} m` : "—"}
            />
            <Row
              k="Flood-aware: CAUTION"
              v={a?.status === "OK" ? `${num(a.caution_m, 0)} m` : "—"}
            />
          </div>
        )}
      </div>

      <div className="space-y-1.5">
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
        <details className="rounded border border-slate-800">
          <summary className="cursor-pointer px-2 py-1 font-mono text-[11px] text-slate-300 select-none">
            Integracja (TypeScript)
          </summary>
          <pre className="overflow-auto border-t border-slate-800 bg-slate-950 p-2 font-mono text-[10.5px] leading-snug text-slate-300">{`import { FloodEngine } from "@/sdk";

const engine = await FloodEngine.load("nysa-2024"); // offline-cached
const input = { stage_cm: 420, rate_cm_h: 5, horizon_h: 2 };
const field = engine.predict(input);   // P10/P50/P90 + p_flood
const cmp = engine.compare(input, {
  start: [lon, lat], goal: [lon, lat], d_crit_m: 0.3,
});
if (cmp.aware.status === "NO_SAFE_ROUTE") holdDispatch();`}</pre>
        </details>
      </div>
    </div>
  );
}
