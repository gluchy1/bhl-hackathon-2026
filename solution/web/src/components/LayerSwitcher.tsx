import type { LayerDef, LayerId } from "@/lib/overlay";

export function LayerSwitcher({
  layers,
  value,
  onChange,
  showPois,
  onShowPois,
}: {
  layers: LayerDef[];
  value: LayerId;
  onChange: (id: LayerId) => void;
  showPois: boolean;
  onShowPois: (v: boolean) => void;
}) {
  return (
    <div className="flex flex-wrap items-center gap-1.5 border-b border-slate-800 bg-slate-950 px-3 py-1.5">
      <span className="mr-1 text-[11px] tracking-wider text-slate-500 uppercase">Warstwa</span>
      <div role="radiogroup" aria-label="Warstwa mapy" className="flex flex-wrap gap-1">
        {layers.map((l) => (
          <button
            key={l.id}
            type="button"
            role="radio"
            aria-checked={value === l.id}
            disabled={!l.available}
            title={l.hint}
            onClick={() => onChange(l.id)}
            className={`rounded border px-2 py-0.5 text-xs ${
              value === l.id
                ? "border-cyan-400 bg-cyan-400/10 text-cyan-100"
                : "border-slate-700 text-slate-300 hover:bg-slate-800"
            } disabled:cursor-not-allowed disabled:border-slate-800 disabled:text-slate-600 disabled:hover:bg-transparent`}
          >
            {l.label}
          </button>
        ))}
      </div>
      <label className="ml-auto flex items-center gap-1.5 text-xs text-slate-300">
        <input
          type="checkbox"
          checked={showPois}
          onChange={(e) => onShowPois(e.currentTarget.checked)}
          className="accent-cyan-400"
        />
        POI
      </label>
    </div>
  );
}

export function Legend({ layer }: { layer: LayerId }) {
  const swatch = (color: string, label: string, dashed = false) => (
    <div className="flex items-center gap-1.5">
      <span
        className="inline-block h-2.5 w-4 rounded-sm"
        style={dashed ? { borderTop: `2px dashed ${color}`, height: 0 } : { background: color }}
      />
      {label}
    </div>
  );
  return (
    <details
      open
      className="pointer-events-auto rounded border border-slate-800 bg-slate-950/85 px-2.5 py-1.5 text-[11px] text-slate-300"
    >
      <summary className="cursor-pointer text-[10.5px] tracking-wider text-slate-500 uppercase select-none">
        Legenda
      </summary>
      <div className="mt-1 grid grid-cols-2 gap-x-4 gap-y-1">
        {layer === "forecast" && (
          <>
            {swatch("rgb(30,64,175)", "P10 > 0 (zalane już w P10)")}
            {swatch("rgb(34,211,238)", "P50 > 0 (mediana)")}
            {swatch("rgba(245,158,11,0.55)", "P90 > 0 (obwiednia)")}
          </>
        )}
        {layer === "isok" && swatch("rgba(167,139,250,0.8)", "ISOK Q1% (statyczne)")}
        {layer === "ems" && (
          <>
            {swatch("rgba(236,72,153,0.9)", "EMSR756 woda (obserwacja)")}
            {swatch("rgba(148,163,184,0.5)", "obszar AOI")}
          </>
        )}
        {layer === "gfm" && swatch("rgba(56,189,248,0.9)", "GFM woda (SAR)")}
        <div className="col-span-2 border-t border-slate-800" />
        {swatch("#f87171", "Baseline Shortest A*", true)}
        {swatch("#4ade80", "Flood-Aware A*")}
        {swatch("rgba(239,68,68,0.6)", "odcinek BLOCKED")}
        {swatch("rgba(245,158,11,0.6)", "odcinek CAUTION")}
        {swatch("rgba(216,180,254,0.95)", "most")}
      </div>
    </details>
  );
}
