import type { Scenario } from "@/api/generated/api.schemas";
import { cn } from "@/lib/utils";
import { hm } from "./format";

export interface ChartSeries {
  scenario: Scenario;
  label: string;
  /** Tailwind stroke/fill color class suffix, e.g. "red-400". */
  tone: "red" | "emerald" | "amber" | "sky";
}

export interface EtaMark {
  min: number;
  label: string;
  muted?: boolean;
}

const W = 640;
const H = 250;
const M = { left: 46, right: 14, top: 14, bottom: 30 };

const STROKE = {
  red: "stroke-red-400",
  emerald: "stroke-emerald-400",
  amber: "stroke-amber-400",
  sky: "stroke-sky-400",
} as const;
const FILL = {
  red: "fill-red-400",
  emerald: "fill-emerald-400",
  amber: "fill-amber-400",
  sky: "fill-sky-400",
} as const;

/** Fuel level over time per scenario, with convoy ETA lines and Time-to-Zero markers. */
export function SurvivalChart({ series, etas }: { series: ChartSeries[]; etas: EtaMark[] }) {
  const maxFuel = Math.max(...series.flatMap((s) => s.scenario.timeline.map((p) => p.fuel_l)), 1);
  const xMax =
    Math.ceil(
      (Math.max(...series.map((s) => s.scenario.ttz_min), ...etas.map((e) => e.min)) * 1.06) / 120,
    ) * 120;
  const x = (min: number) => M.left + (min / xMax) * (W - M.left - M.right);
  const y = (l: number) => H - M.bottom - (l / maxFuel) * (H - M.top - M.bottom);
  const hourStep = xMax > 2400 ? 8 : xMax > 1200 ? 4 : 2;
  const ticks = Array.from(
    { length: Math.floor(xMax / 60 / hourStep) + 1 },
    (_, i) => i * hourStep * 60,
  );

  return (
    <svg
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Fuel remaining over time with convoy arrival and Time-to-Zero markers"
      className="h-auto w-full"
    >
      {ticks.map((t) => (
        <g key={t}>
          <line x1={x(t)} x2={x(t)} y1={M.top} y2={H - M.bottom} className="stroke-foreground/10" />
          <text
            x={x(t)}
            y={H - 10}
            textAnchor="middle"
            className="fill-muted-foreground text-[11px]"
          >
            {t / 60}h
          </text>
        </g>
      ))}
      <line x1={M.left} x2={W - M.right} y1={y(0)} y2={y(0)} className="stroke-foreground/30" />
      <text
        x={M.left - 6}
        y={y(maxFuel) + 4}
        textAnchor="end"
        className="fill-muted-foreground text-[11px]"
      >
        {Math.round(maxFuel)} L
      </text>
      <text
        x={M.left - 6}
        y={y(0) + 4}
        textAnchor="end"
        className="fill-muted-foreground text-[11px]"
      >
        0
      </text>

      {etas.map((eta, i) => (
        <g key={eta.label}>
          <line
            x1={x(eta.min)}
            x2={x(eta.min)}
            y1={M.top}
            y2={H - M.bottom}
            strokeDasharray="5 4"
            strokeWidth={2}
            className={eta.muted ? "stroke-foreground/35" : "stroke-foreground"}
          />
          <text
            x={x(eta.min) - 4}
            y={M.top + 11 + i * 13}
            textAnchor="end"
            className={cn(
              "text-[11px] font-medium",
              eta.muted ? "fill-muted-foreground" : "fill-foreground",
            )}
          >
            {eta.label} {hm(eta.min)}
          </text>
        </g>
      ))}

      {series.map((s) => {
        const gen = s.scenario.timeline.filter((p) => p.source === "generator");
        const fuelOut = s.scenario.fuel_out_min;
        const genPts = [...gen.map((p) => [p.t_min, p.fuel_l] as const), [fuelOut, 0] as const];
        const poly = (pts: readonly (readonly [number, number])[]) =>
          pts.map(([t, l]) => `${x(t)},${y(l)}`).join(" ");
        return (
          <g key={s.label}>
            <polyline
              points={poly(genPts)}
              fill="none"
              strokeWidth={3}
              strokeLinejoin="round"
              className={STROKE[s.tone]}
            />
            <polyline
              points={poly([
                [fuelOut, 0],
                [s.scenario.ttz_min, 0],
              ])}
              fill="none"
              strokeWidth={3}
              strokeDasharray="2 5"
              strokeLinecap="round"
              className={STROKE[s.tone]}
            />
            <circle cx={x(s.scenario.ttz_min)} cy={y(0)} r={5.5} className={FILL[s.tone]} />
          </g>
        );
      })}
    </svg>
  );
}

export function ChartLegend({ series }: { series: ChartSeries[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
      {series.map((s) => (
        <li key={s.label} className="flex items-center gap-1.5">
          <span className={cn("inline-block h-1 w-5 rounded-full", FILL[s.tone])} />
          <span className="text-foreground">{s.label}</span>
          <span className="tabular-nums">Time-to-Zero {hm(s.scenario.ttz_min)}</span>
        </li>
      ))}
      <li>Solid = diesel, dotted = UPS on Group 2 only, dot = Time-to-Zero</li>
    </ul>
  );
}
