import { Crosshair, Flag, MapPin, X } from "lucide-react";
import type { RegionPack, Stage } from "@/sdk";
import { LIVE_SCENARIO, PROFILE_OPTIONS, type Controls, type RouteState } from "@/lib/controls";
import { num } from "@/lib/format";
import { Section, SliderField, Toggle } from "./inputs";

export type PickMode = "start" | "goal" | null;

export function ControlPanel({
  pack,
  controls,
  onChange,
  onScenario,
  stage,
  route,
  pickMode,
  onPickMode,
  onPreset,
  onClearRoute,
}: {
  pack: RegionPack;
  controls: Controls;
  onChange: (patch: Partial<Controls>) => void;
  onScenario: (id: string) => void;
  stage: Stage | null;
  route: RouteState;
  pickMode: PickMode;
  onPickMode: (m: PickMode) => void;
  onPreset: (id: string) => void;
  onClearRoute: () => void;
}) {
  const c = controls;
  const gauge = pack.meta.gauge;
  const scenarios = pack.meta.scenarios ?? {};
  const hasGfm = pack.arrays.gfm !== undefined;
  const maxStage = Math.max(Number(gauge.max_calibrated_cm) + 200, 800);
  return (
    <div className="flex flex-col">
      <Section title="Profil pojazdu">
        <div className="grid grid-cols-2 gap-1.5">
          {PROFILE_OPTIONS.map((p) => (
            <button
              key={p.id}
              type="button"
              aria-pressed={c.profile === p.id}
              onClick={() => onChange({ profile: p.id })}
              className={`rounded border px-2 py-1 text-xs ${
                c.profile === p.id
                  ? "border-cyan-400 bg-cyan-400/10 text-cyan-200"
                  : "border-slate-700 text-slate-300 hover:bg-slate-800"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
        {c.profile === "custom" && (
          <SliderField
            label="Krytyczna głębokość"
            unit="cm"
            min={5}
            max={100}
            step={1}
            value={c.customCm}
            onChange={(v) => onChange({ customCm: v })}
          />
        )}
      </Section>

      <Section title="Scenariusz i wodowskaz">
        <label className="block text-xs text-slate-300">
          <span className="sr-only">Scenariusz</span>
          <select
            aria-label="Scenariusz"
            value={c.scenarioId}
            onChange={(e) => onScenario(e.currentTarget.value)}
            className="w-full rounded border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-100"
          >
            {c.scenarioId === LIVE_SCENARIO && (
              <option value={LIVE_SCENARIO}>Odczyt IMGW (live)</option>
            )}
            {Object.entries(scenarios).map(([id, s]) => (
              <option key={id} value={id}>
                {id} — {s.label ?? id}
              </option>
            ))}
          </select>
        </label>
        <div className="text-[11px] leading-snug text-slate-500">
          {gauge.station ?? "wodowskaz"} ({gauge.river ?? "?"}) • ref {num(Number(gauge.ref_cm))} cm
          • ostrz. {num(Number(gauge.warning_cm))} • alarm {num(Number(gauge.alarm_cm))} •
          kalibracja ≤ {num(Number(gauge.max_calibrated_cm))} cm
        </div>
        <SliderField
          label="Stan wody H"
          unit="cm"
          min={0}
          max={maxStage}
          step={1}
          value={c.stageCm}
          disabled={c.noReading}
          onChange={(v) => onChange({ stageCm: v })}
        />
        <SliderField
          label="+ΔH (what-if)"
          unit="cm"
          min={-100}
          max={400}
          step={5}
          value={c.deltaCm}
          disabled={c.noReading}
          hint="Przesunięcie stanu: wejście SDK stage_cm = H + ΔH"
          onChange={(v) => onChange({ deltaCm: v })}
        />
        <SliderField
          label="dH/dt"
          unit="cm/h"
          min={-20}
          max={40}
          step={0.5}
          value={c.rateCmH}
          disabled={c.noReading}
          onChange={(v) => onChange({ rateCmH: v })}
        />
        <SliderField
          label="Wiek odczytu"
          unit="h"
          min={0}
          max={24}
          step={0.5}
          value={c.dataAgeH}
          disabled={c.noReading}
          onChange={(v) => onChange({ dataAgeH: v })}
        />
        <SliderField
          label="Horyzont T+"
          unit="h"
          min={0}
          max={24}
          step={0.25}
          value={c.horizonH}
          onChange={(v) => onChange({ horizonH: v })}
        />
        <Toggle
          label="Przerwanie wału (levee_breach)"
          checked={c.leveeBreach}
          onChange={(v) => onChange({ leveeBreach: v })}
          hint="Komórki w strefie ISOK BREACH zalewają się od poziomu REM"
        />
        <Toggle
          label="Sentinel-1 GFM (use_gfm)"
          checked={hasGfm && c.useGfm}
          disabled={!hasGfm}
          onChange={(v) => onChange({ useGfm: v })}
          hint={
            hasGfm
              ? "Jednostronny dowód SAR: może tylko podnieść p_flood"
              : "Brak warstwy GFM w tej paczce"
          }
        />
        <Toggle
          label="Brak odczytu (stage_cm = null)"
          checked={c.noReading}
          onChange={(v) => onChange({ noReading: v })}
          hint="Wymusza stan UNCERTAIN: pełny zakres kalibracji"
        />
        <details className="text-xs text-slate-400">
          <summary className="cursor-pointer select-none">Fala z górnego biegu</summary>
          <div className="mt-2 space-y-2.5">
            <SliderField
              label="ΔH_up"
              unit="cm"
              min={0}
              max={300}
              step={5}
              value={c.upstreamDeltaCm}
              onChange={(v) => onChange({ upstreamDeltaCm: v })}
            />
            <SliderField
              label="Opóźnienie fali"
              unit="h"
              min={0}
              max={24}
              step={0.5}
              value={c.upstreamLagH}
              onChange={(v) => onChange({ upstreamLagH: v })}
            />
          </div>
        </details>
        {stage && (
          <div className="grid grid-cols-3 gap-1 rounded border border-slate-800 bg-slate-900/60 p-2 text-center text-[11px] tabular-nums">
            {(
              [
                ["P10", stage.h10_cm, stage.w10_m],
                ["P50", stage.h50_cm, stage.w50_m],
                ["P90", stage.h90_cm, stage.w90_m],
              ] as const
            ).map(([q, h, w]) => (
              <div key={q}>
                <div className="text-slate-500">H{q.slice(1)}</div>
                <div className="text-slate-100">{num(h, 0)} cm</div>
                <div className="text-slate-500">+{num(w, 2)} m</div>
              </div>
            ))}
          </div>
        )}
      </Section>

      <Section
        title="Trasa"
        aside={
          (route.start || route.goal) && (
            <button
              type="button"
              onClick={onClearRoute}
              className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-slate-200"
            >
              <X className="size-3" aria-hidden /> wyczyść
            </button>
          )
        }
      >
        <div className="grid grid-cols-2 gap-1.5">
          <button
            type="button"
            aria-pressed={pickMode === "start"}
            onClick={() => onPickMode(pickMode === "start" ? null : "start")}
            className={`inline-flex items-center justify-center gap-1 rounded border px-2 py-1 text-xs ${
              pickMode === "start"
                ? "border-cyan-400 bg-cyan-400/10 text-cyan-200"
                : "border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            <MapPin className="size-3.5" aria-hidden /> Start
          </button>
          <button
            type="button"
            aria-pressed={pickMode === "goal"}
            onClick={() => onPickMode(pickMode === "goal" ? null : "goal")}
            className={`inline-flex items-center justify-center gap-1 rounded border px-2 py-1 text-xs ${
              pickMode === "goal"
                ? "border-cyan-400 bg-cyan-400/10 text-cyan-200"
                : "border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
          >
            <Flag className="size-3.5" aria-hidden /> Cel
          </button>
        </div>
        <p className="flex items-center gap-1 text-[11px] text-slate-500">
          <Crosshair className="size-3" aria-hidden />
          {pickMode === "start"
            ? "Kliknij mapę, aby ustawić start"
            : pickMode === "goal"
              ? "Kliknij mapę, aby ustawić cel"
              : "Wybierz Start/Cel i kliknij mapę lub użyj presetu"}
        </p>
        <div className="space-y-1">
          {(pack.meta.presets ?? []).map((p) => (
            <button
              key={p.id}
              type="button"
              aria-pressed={route.presetId === p.id}
              onClick={() => onPreset(p.id)}
              title={p.name}
              className={`block w-full truncate rounded border px-2 py-1 text-left text-[11px] ${
                route.presetId === p.id
                  ? "border-cyan-400 bg-cyan-400/10 text-cyan-100"
                  : "border-slate-800 text-slate-300 hover:bg-slate-800"
              }`}
            >
              <span className="mr-1 font-mono text-slate-500">{p.id}</span>
              {p.name}
            </button>
          ))}
        </div>
      </Section>
    </div>
  );
}
