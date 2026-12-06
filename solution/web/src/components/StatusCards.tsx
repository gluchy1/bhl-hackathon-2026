import { OctagonX, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import type { RouteComparison, RouteResult, Stage } from "@/sdk";
import { km, minutes, num, reasonLabel, signed } from "@/lib/format";
import { ROUTE_STYLES } from "@/lib/overlay";
import { LineSwatch } from "./LayerSwitcher";
import { card } from "./styles";

const chip =
  "pointer-events-auto inline-flex min-h-9 flex-wrap items-center gap-x-2 gap-y-0.5 rounded-control border border-line bg-surface px-4 py-1.5 text-sm";

function ageText(ageH: number | null): string {
  return ageH === null ? "brak odczytu" : `wiek odczytu ${num(ageH, 1)} h`;
}

/** Forecast status on the map: code, data age and cause (status text only on a white surface). */
export function FloodStatusChip({ stage, ageH }: { stage: Stage | null; ageH: number | null }) {
  if (!stage) return null;
  if (stage.status === "OK") {
    return (
      <span className={chip}>
        <span className="font-medium">Prognoza OK</span>
        <span className="text-ink-muted">{ageText(ageH)}</span>
      </span>
    );
  }
  return (
    <span className={chip} title="Prognoza poza warunkami kalibracji: traktuj strefy jako niepewne">
      <TriangleAlert className="size-4 text-caution" aria-hidden />
      <span className="font-medium text-caution">UNCERTAIN</span>
      <span>{stage.reasons.map(reasonLabel).join(" • ")}</span>
      <span className="text-ink-muted">{ageText(ageH)}</span>
    </span>
  );
}

/** Compact route verdict on the map; the full explanation lives in the side panel. */
export function RouteStatusChip({ comparison }: { comparison: RouteComparison | null }) {
  if (!comparison) return null;
  const { aware } = comparison;
  if (aware.status === "NO_SAFE_ROUTE") {
    return (
      <span className={chip}>
        <OctagonX className="size-4 text-blocked" aria-hidden />
        <span className="font-medium text-blocked">NO_SAFE_ROUTE</span>
        <span>brak trasy flood-aware</span>
      </span>
    );
  }
  return (
    <span className={chip}>
      <span>Flood-aware A*</span>
      {aware.caution_m > 0 ? (
        <span className="font-medium text-caution">CAUTION {km(aware.caution_m)}</span>
      ) : (
        <span className="font-medium">CLEAR</span>
      )}
      <span className="text-ink-muted tabular-nums">{km(aware.distance_m)}</span>
    </span>
  );
}

function cell(r: RouteResult, field: "distance_m" | "time_s"): string {
  if (r.status !== "OK") return "—";
  return field === "distance_m" ? km(r.distance_m) : minutes(r.time_s);
}

function Row({ k, v, sub }: { k: ReactNode; v: ReactNode; sub?: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-0.5">
      <span className="text-ink-muted">{k}</span>
      <span className="text-right tabular-nums">
        {v}
        {sub && <span className="ml-1 text-xs text-ink-muted">{sub}</span>}
      </span>
    </div>
  );
}

function Verdict({
  aware,
  profile,
  horizonH,
  dCritCm,
}: {
  aware: RouteResult;
  profile: string;
  horizonH: number;
  dCritCm: number;
}) {
  if (aware.status === "NO_SAFE_ROUTE") {
    return (
      <div className="flex gap-3">
        <OctagonX className="mt-0.5 size-5 shrink-0 text-blocked" aria-hidden />
        <div>
          <p className="text-base font-medium text-blocked">NO_SAFE_ROUTE</p>
          <p className="mt-1">
            Flood-aware A* nie znalazł przejazdu bez odcinków BLOCKED dla profilu {profile} przy T+
            {num(horizonH, 2)} h. Start lub cel jest odcięty.
          </p>
        </div>
      </div>
    );
  }
  if (aware.caution_m > 0) {
    return (
      <div className="flex gap-3">
        <TriangleAlert className="mt-0.5 size-5 shrink-0 text-caution" aria-hidden />
        <div>
          <p className="text-base font-medium text-caution">CAUTION</p>
          <p className="mt-1">
            {km(aware.caution_m)} trasy, gdzie woda P90 ≥ {num(dCritCm, 0)} cm lub p_flood
            przekracza próg ostrzeżenia; czas tych odcinków liczony z karą.
          </p>
        </div>
      </div>
    );
  }
  return <p className="text-base font-medium">CLEAR: brak sygnału w naszych danych</p>;
}

/** Route result in the side panel: verdict, baseline vs flood-aware A*, data age. */
export function RouteResultCard({
  comparison,
  profile,
  horizonH,
  dCritM,
  ageH,
  stage,
  gaugeInput,
}: {
  comparison: RouteComparison | null;
  profile: string;
  horizonH: number;
  dCritM: number;
  ageH: number | null;
  stage: Stage | null;
  /** Gauge stage H and the what-if offset ΔH (cm); null without a reading. */
  gaugeInput: { stageCm: number; deltaCm: number } | null;
}) {
  if (!comparison) {
    return (
      <div className={`${card} p-4 text-sm text-ink-muted`}>
        Wybierz preset korytarza albo Start i Cel na mapie, aby porównać trasy.
      </div>
    );
  }
  const { naive, aware } = comparison;
  const dCritCm = dCritM * 100;
  const both = naive.status === "OK" && aware.status === "OK";
  return (
    <div className={`${card} space-y-4 p-4 text-sm`}>
      <Verdict aware={aware} profile={profile} horizonH={horizonH} dCritCm={dCritCm} />

      <div>
        <div className="grid grid-cols-[minmax(0,1fr)_auto_auto] gap-x-3 pb-1 text-xs text-ink-muted">
          <span />
          <span className="w-20 text-right">dystans</span>
          <span className="w-16 text-right">czas</span>
        </div>
        {(
          [
            ["Flood-aware A*", aware, ROUTE_STYLES.clear],
            ["Naive A*", naive, ROUTE_STYLES.baseline],
          ] as const
        ).map(([label, r, style]) => (
          <div
            key={label}
            className="grid grid-cols-[minmax(0,1fr)_auto_auto] items-center gap-x-3 py-1 tabular-nums"
          >
            <span className="flex min-w-0 items-center gap-2 whitespace-nowrap">
              <LineSwatch style={style} />
              <span className="truncate">{label}</span>
            </span>
            <span className="w-20 text-right">{cell(r, "distance_m")}</span>
            <span className="w-16 text-right">{cell(r, "time_s")}</span>
          </div>
        ))}
      </div>

      {naive.status === "OK" && (
        <p>
          {naive.blocked_m > 0 || naive.caution_m > 0 ? (
            <>
              Naive A* przejeżdża{" "}
              {naive.blocked_m > 0 && (
                <>
                  <span className="font-medium text-blocked">BLOCKED</span> {km(naive.blocked_m)}{" "}
                  (woda P50 ≥ {num(dCritCm, 0)} cm lub wysokie p_flood)
                  {naive.caution_m > 0 && " i "}
                </>
              )}
              {naive.caution_m > 0 && (
                <>
                  <span className="font-medium text-caution">CAUTION</span> {km(naive.caution_m)}
                </>
              )}
              .
            </>
          ) : (
            "Naive A* — CLEAR: brak sygnału w naszych danych."
          )}
        </p>
      )}

      <div className="border-t border-line pt-3">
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
          v={both ? `${num(comparison.avoidedWetM, 0)} m` : "—"}
          sub={both ? `d_crit ${num(dCritCm, 0)} cm` : "brak przejazdu flood-aware"}
        />
        <Row
          k="H + ΔH"
          v={
            gaugeInput
              ? `${num(gaugeInput.stageCm)} + ${num(gaugeInput.deltaCm)} = ${num(gaugeInput.stageCm + gaugeInput.deltaCm)} cm`
              : "brak odczytu"
          }
        />
        <Row k="Wiek odczytu" v={ageH === null ? "—" : `${num(ageH, 1)} h`} />
        <Row
          k="Prognoza"
          v={
            stage?.status === "UNCERTAIN" ? (
              <span className="font-medium text-caution">UNCERTAIN</span>
            ) : (
              (stage?.status ?? "—")
            )
          }
        />
      </div>
    </div>
  );
}
