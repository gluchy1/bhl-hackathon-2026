import type { ReactNode } from "react";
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
            value={Number.isFinite(value) ? value : 0}
            step={step}
            disabled={disabled}
            onChange={(e) => {
              const v = e.currentTarget.valueAsNumber;
              if (Number.isFinite(v)) onChange(v);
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
        value={Math.min(max, Math.max(min, value))}
        disabled={disabled}
        onChange={(e) => onChange(e.currentTarget.valueAsNumber)}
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
