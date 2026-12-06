import { useState, type ReactNode } from "react";
import { field } from "./styles";

export function Section({
  title,
  children,
  aside,
}: {
  title: string;
  children: ReactNode;
  aside?: ReactNode;
}) {
  return (
    <section className="border-b border-line px-5 py-4">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-xl leading-tight">{title}</h2>
        {aside}
      </div>
      <div className="space-y-3">{children}</div>
    </section>
  );
}

export function SliderField({
  label,
  unit,
  min,
  max,
  step,
  value,
  onChange,
  disabled,
  hint,
}: {
  label: string;
  unit: string;
  min: number;
  max: number;
  step: number;
  value: number;
  onChange: (v: number) => void;
  disabled?: boolean;
  hint?: string;
}) {
  const id = `f-${label.replace(/\W+/g, "-")}`;
  const [draft, setDraft] = useState<string | null>(null);
  const clamp = (v: number) => Math.min(max, Math.max(min, v));
  const safeVal = Number.isFinite(value) ? value : min;
  const commit = (raw: string) => {
    const parsed = Number(raw);
    if (raw.trim() !== "" && Number.isFinite(parsed)) {
      onChange(clamp(parsed));
    }
    setDraft(null);
  };
  return (
    <div className={disabled ? "opacity-45" : undefined} title={hint}>
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-sm">
          {label}
        </label>
        <span className="flex items-center gap-2">
          <input
            type="number"
            aria-label={`${label} (${unit})`}
            className={`${field} w-24 text-right tabular-nums`}
            min={min}
            max={max}
            step={step}
            value={draft ?? String(safeVal)}
            disabled={disabled}
            onFocus={() => setDraft(String(safeVal))}
            onChange={(e) => {
              const raw = e.currentTarget.value;
              setDraft(raw);
              const v = Number(raw);
              if (raw.trim() !== "" && Number.isFinite(v) && v >= min && v <= max) {
                onChange(v);
              }
            }}
            onBlur={(e) => commit(e.currentTarget.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                commit(e.currentTarget.value);
                e.currentTarget.blur();
              } else if (e.key === "Escape") {
                setDraft(null);
                e.currentTarget.blur();
              }
            }}
          />
          <span className="w-9 text-xs text-ink-muted">{unit}</span>
        </span>
      </div>
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={clamp(safeVal)}
        disabled={disabled}
        onChange={(e) => {
          setDraft(null);
          onChange(clamp(e.currentTarget.valueAsNumber));
        }}
        className="block h-12 w-full split:h-8"
      />
    </div>
  );
}

export function Toggle({
  label,
  checked,
  onChange,
  disabled,
  hint,
}: {
  label: string;
  checked: boolean;
  onChange: (v: boolean) => void;
  disabled?: boolean;
  hint?: string;
}) {
  return (
    <label
      className={`flex min-h-10 cursor-pointer items-center justify-between gap-3 text-sm ${disabled ? "cursor-not-allowed opacity-45" : ""}`}
      title={hint}
    >
      <span>{label}</span>
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.currentTarget.checked)}
        className="size-5 shrink-0"
      />
    </label>
  );
}
