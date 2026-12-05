import { num } from "@/lib/format";

const TICKS = [0, 6, 12, 18, 24];

/** Forecast horizon slider under the map (T+0..T+24h). */
export function TimeBar({ value, onChange }: { value: number; onChange: (h: number) => void }) {
  return (
    <div className="flex items-center gap-4 border-t border-line bg-surface px-4 py-2">
      <label htmlFor="horizon" className="text-sm whitespace-nowrap text-ink-muted">
        Horyzont
      </label>
      <div className="min-w-0 flex-1">
        <input
          id="horizon"
          type="range"
          min={0}
          max={24}
          step={0.25}
          value={Math.min(24, Math.max(0, value))}
          aria-valuetext={`T+${num(value, 2)} h`}
          onChange={(e) => onChange(e.currentTarget.valueAsNumber)}
          className="block h-12 w-full split:h-8"
        />
        <div
          className="flex justify-between px-0.5 text-xs text-ink-muted tabular-nums"
          aria-hidden
        >
          {TICKS.map((t) => (
            <span key={t}>T+{t}</span>
          ))}
        </div>
      </div>
      <output htmlFor="horizon" className="w-24 text-right text-base tabular-nums">
        T+{num(value, 2)} h
      </output>
    </div>
  );
}
