import type { RouteComparison, Stage } from "@/sdk";
import { km, num, reasonLabel } from "@/lib/format";

export function FloodStatusChip({ stage }: { stage: Stage | null }) {
  if (!stage) return null;
  if (stage.status === "OK") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-600 bg-slate-950/85 px-2.5 py-0.5 font-mono text-[11px] text-slate-300">
        status OK
      </span>
    );
  }
  return (
    <span
      className="inline-flex flex-wrap items-center gap-1.5 rounded-full border border-amber-500/60 bg-slate-950/85 px-2.5 py-0.5 text-[11px] text-amber-200"
      title="Prognoza poza warunkami kalibracji: traktuj strefy jako niepewne"
    >
      <span className="font-mono">UNCERTAIN</span>
      <span className="text-amber-300/80">{stage.reasons.map(reasonLabel).join(" • ")}</span>
    </span>
  );
}

export function RouteStatusCard({
  comparison,
  profile,
  horizonH,
}: {
  comparison: RouteComparison | null;
  profile: string;
  horizonH: number;
}) {
  if (!comparison) return null;
  const { naive, aware } = comparison;
  if (aware.status === "NO_SAFE_ROUTE") {
    const wet = naive.status === "OK" ? naive.blocked_m + naive.caution_m : 0;
    return (
      <div className="pointer-events-auto max-w-sm rounded border border-slate-700 border-l-4 border-l-amber-400 bg-slate-950/90 px-3 py-2 text-xs text-slate-200 shadow-lg">
        <div className="font-mono text-[11px] text-amber-300">NO_SAFE_ROUTE</div>
        <div className="mt-0.5">
          Flood-Aware A* nie znalazł przejazdu bez odcinków BLOCKED dla profilu {profile} przy T+
          {num(horizonH, 2)} h. Start lub cel jest odcięty.
        </div>
        {naive.status === "OK" && (
          <div className="mt-1 text-slate-400">
            Baseline przejeżdża {km(naive.blocked_m)} odcinków BLOCKED i {km(naive.caution_m)}{" "}
            CAUTION (razem {km(wet)}).
          </div>
        )}
      </div>
    );
  }
  if (aware.status === "OK" && naive.status === "OK") {
    return (
      <div className="pointer-events-auto max-w-sm rounded border border-slate-800 bg-slate-950/85 px-3 py-1.5 text-[11px] text-slate-300">
        <span className="text-emerald-300">Flood-Aware A*</span> {km(aware.distance_m)} • CAUTION{" "}
        {km(aware.caution_m)}
        <span className="mx-1.5 text-slate-600">|</span>
        <span className="text-red-300">Baseline</span> {km(naive.distance_m)} • mokre{" "}
        {km(naive.caution_m + naive.blocked_m)}
      </div>
    );
  }
  return null;
}
