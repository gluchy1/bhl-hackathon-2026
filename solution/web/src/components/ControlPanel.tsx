import { Crosshair, Flag, MapPin, X } from "lucide-react";
import type { ReactNode } from "react";
import type { RegionPack, Stage } from "@/sdk";
import { LIVE_SCENARIO, PROFILE_OPTIONS, type Controls, type RouteState } from "@/lib/controls";
import { num } from "@/lib/format";
import { COLORS, rgba } from "@/lib/overlay";
import { Section, SliderField, Toggle } from "./inputs";
import { field, pressable } from "./styles";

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
  result,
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
  /** Route result card, shown right after the corridor. */
  result: ReactNode;
}) {
  const c = controls;
  const gauge = pack.meta.gauge;
  const scenarios = pack.meta.scenarios ?? {};
  const hasGfm = pack.arrays.gfm !== undefined;
  const maxStage = Math.max(Number(gauge.max_calibrated_cm) + 200, 800);
  return (
    <div className="flex flex-col">
      <Section title="Profil pojazdu">
        <div className="grid grid-cols-2 gap-2">
          {PROFILE_OPTIONS.map((p) => (
            <button
              key={p.id}
              type="button"
              aria-pressed={c.profile === p.id}
              onClick={() => onChange({ profile: p.id })}
              className={pressable(c.profile === p.id)}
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

      <Section
        title="Korytarz"
        aside={
          (route.start || route.goal) && (
            <button
              type="button"
              onClick={onClearRoute}
              className="inline-flex min-h-10 items-center gap-1 rounded-control px-3 text-sm text-ink-muted transition-colors duration-150 hover:bg-page hover:text-ink"
            >
              <X className="size-4" aria-hidden /> Wyczyść
            </button>
          )
        }
      >
        <div className="space-y-2">
          {(pack.meta.presets ?? []).map((p) => (
            <button
              key={p.id}
              type="button"
              aria-pressed={route.presetId === p.id}
              onClick={() => onPreset(p.id)}
              title={p.name}
              className={`${pressable(route.presetId === p.id)} w-full justify-start`}
            >
              <span className="shrink-0 opacity-70">{p.id}</span>
              <span className="truncate font-normal">{p.name}</span>
            </button>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            aria-pressed={pickMode === "start"}
            onClick={() => onPickMode(pickMode === "start" ? null : "start")}
            className={pressable(pickMode === "start")}
          >
            <MapPin className="size-4" aria-hidden /> Start
          </button>
          <button
            type="button"
            aria-pressed={pickMode === "goal"}
            onClick={() => onPickMode(pickMode === "goal" ? null : "goal")}
            className={pressable(pickMode === "goal")}
          >
            <Flag className="size-4" aria-hidden /> Cel
          </button>
        </div>
        <p className="flex items-center gap-2 text-sm text-ink-muted">
          <Crosshair className="size-4 shrink-0" aria-hidden />
          {pickMode === "start"
            ? "Kliknij mapę, aby ustawić start"
            : pickMode === "goal"
              ? "Kliknij mapę, aby ustawić cel"
              : "Preset uruchamia porównanie od razu; Start i Cel ustawisz kliknięciem mapy"}
        </p>
      </Section>

      <Section title="Wynik trasy">{result}</Section>

      <Section title="Scenariusz i wodowskaz">
        <label className="block text-sm">
          <span className="sr-only">Scenariusz</span>
          <select
            aria-label="Scenariusz"
            value={c.scenarioId}
            onChange={(e) => onScenario(e.currentTarget.value)}
            className={`${field} w-full`}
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
        <p className="text-xs leading-relaxed text-ink-muted">
          {gauge.station ?? "wodowskaz"} ({gauge.river ?? "?"}) • ref {num(Number(gauge.ref_cm))} cm
          • ostrz. {num(Number(gauge.warning_cm))} • alarm {num(Number(gauge.alarm_cm))} •
          kalibracja ≤ {num(Number(gauge.max_calibrated_cm))} cm
        </p>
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
        <details className="text-sm">
          <summary className="flex min-h-10 cursor-pointer items-center select-none">
            Fala z górnego biegu
          </summary>
          <div className="mt-2 space-y-3">
            <SliderField
              label="ΔH_up"
              unit="cm"
              min={0}
              max={300}
              step={5}
              value={c.upstreamDeltaCm}
              disabled={c.noReading}
              onChange={(v) => onChange({ upstreamDeltaCm: v })}
            />
            <SliderField
              label="Opóźnienie fali"
              unit="h"
              min={0}
              max={24}
              step={0.5}
              value={c.upstreamLagH}
              disabled={c.noReading}
              onChange={(v) => onChange({ upstreamLagH: v })}
            />
          </div>
        </details>
        {stage && (
          <div className="grid grid-cols-3 gap-2 rounded-card bg-page p-3 text-center text-sm tabular-nums">
            {(
              [
                ["P10", stage.h10_cm, stage.w10_m, COLORS.p10],
                ["P50", stage.h50_cm, stage.w50_m, COLORS.p50],
                ["P90", stage.h90_cm, stage.w90_m, COLORS.p90],
              ] as const
            ).map(([q, h, w, color]) => (
              <div key={q}>
                <div className="flex items-center justify-center gap-1.5 text-xs text-ink-muted">
                  <span
                    className="inline-block size-2.5 rounded-full"
                    style={{ background: rgba(color) }}
                    aria-hidden
                  />
                  H{q.slice(1)}
                </div>
                <div>{num(h, 0)} cm</div>
                <div className="text-xs text-ink-muted">+{num(w, 2)} m</div>
              </div>
            ))}
          </div>
        )}
      </Section>
    </div>
  );
}
