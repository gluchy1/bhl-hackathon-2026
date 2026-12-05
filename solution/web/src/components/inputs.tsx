import type { ReactNode } from "react";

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
    <section className="border-b border-slate-800 px-4 py-3">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
          {title}
        </h2>
        {aside}
      </div>
      <div className="space-y-2.5">{children}</div>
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
    <div className={disabled ? "opacity-50" : undefined} title={hint}>
      <div className="flex items-baseline justify-between gap-2">
        <label htmlFor={id} className="text-xs text-slate-300">
          {label}
        </label>
        <span className="flex items-baseline gap-1">
          <input
            type="number"
            aria-label={`${label} (${unit})`}
            className="w-20 rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-right text-xs text-slate-100 tabular-nums"
            value={Number.isFinite(value) ? value : 0}
            step={step}
            disabled={disabled}
            onChange={(e) => {
              const v = e.currentTarget.valueAsNumber;
              if (Number.isFinite(v)) onChange(v);
            }}
          />
          <span className="w-8 text-[11px] text-slate-500">{unit}</span>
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
        className="mt-1 w-full accent-cyan-400"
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
      className={`flex items-center justify-between gap-2 text-xs ${disabled ? "opacity-50" : "text-slate-300"}`}
      title={hint}
    >
      <span>{label}</span>
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        disabled={disabled}
        onChange={(e) => onChange(e.currentTarget.checked)}
        className="size-4 accent-cyan-400"
      />
    </label>
  );
}
