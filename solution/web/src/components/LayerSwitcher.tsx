import { useId, useRef, useState, type ReactNode } from "react";
import {
  CASING_PX,
  COLORS,
  MAP,
  ROUTE_STYLES,
  rgba,
  type LayerDef,
  type LayerId,
  type LineStyle,
} from "@/lib/overlay";
import { card, pressable } from "./styles";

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
  const btnRefs = useRef<Partial<Record<LayerId, HTMLButtonElement | null>>>({});
  const enabled = layers.filter((l) => l.available);
  const move = (curId: LayerId, delta: number) => {
    const idx = enabled.findIndex((l) => l.id === curId);
    if (idx < 0 || enabled.length < 2) return;
    const next = enabled[(idx + delta + enabled.length) % enabled.length];
    onChange(next.id);
    btnRefs.current[next.id]?.focus();
  };
  return (
    <div className="flex items-center gap-2 border-b border-line bg-surface px-3 py-1">
      <span className="ml-1 shrink-0 text-sm text-ink-muted">Warstwa</span>
      <div
        role="radiogroup"
        aria-label="Warstwa mapy"
        className="flex min-w-0 flex-1 gap-2 overflow-x-auto p-1"
      >
        {layers.map((l) => (
          <button
            key={l.id}
            ref={(el) => {
              btnRefs.current[l.id] = el;
            }}
            type="button"
            role="radio"
            aria-checked={value === l.id}
            tabIndex={value === l.id ? 0 : -1}
            disabled={!l.available}
            title={l.hint}
            onClick={() => onChange(l.id)}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight" || e.key === "ArrowDown") {
                e.preventDefault();
                move(l.id, 1);
              } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
                e.preventDefault();
                move(l.id, -1);
              }
            }}
            className={`${pressable(value === l.id)} shrink-0 whitespace-nowrap`}
          >
            {l.label}
          </button>
        ))}
      </div>
      <label className="ml-auto flex min-h-10 shrink-0 cursor-pointer items-center gap-2 pr-1 text-sm">
        <input
          type="checkbox"
          checked={showPois}
          onChange={(e) => onShowPois(e.currentTarget.checked)}
          className="size-5"
        />
        POI
      </label>
    </div>
  );
}

export function LineSwatch({ style, cross = false }: { style: LineStyle; cross?: boolean }) {
  return (
    <svg width="40" height="14" viewBox="0 0 40 14" aria-hidden className="shrink-0">
      <line
        x1="3"
        y1="7"
        x2="37"
        y2="7"
        stroke={MAP.casing}
        strokeWidth={style.width + 2 * CASING_PX}
        strokeLinecap="round"
      />
      <line
        x1="4"
        y1="7"
        x2="36"
        y2="7"
        stroke={style.color}
        strokeWidth={style.width}
        strokeDasharray={style.dash.length ? style.dash.join(" ") : undefined}
        strokeLinecap={style.cap}
      />
      {cross && (
        <>
          <circle cx="20" cy="7" r="6" fill={MAP.casing} />
          <path
            d="M17 4l6 6M23 4l-6 6"
            stroke={style.color}
            strokeWidth="2"
            strokeLinecap="round"
          />
        </>
      )}
    </svg>
  );
}

function BaseSwatch({ color, width }: { color: string; width: number }) {
  return (
    <svg width="40" height="14" viewBox="0 0 40 14" aria-hidden className="shrink-0">
      <line x1="4" y1="7" x2="36" y2="7" stroke={color} strokeWidth={width} strokeLinecap="round" />
    </svg>
  );
}

function AreaSwatch({ color, hatched = false }: { color: string; hatched?: boolean }) {
  const id = useId();
  return (
    <svg width="40" height="14" viewBox="0 0 40 14" aria-hidden className="shrink-0">
      {hatched && (
        <defs>
          <pattern id={id} width="6" height="6" patternUnits="userSpaceOnUse">
            <path d="M-1 1l2-2M0 6l6-6M5 7l2-2" stroke={color} strokeWidth="2.4" />
          </pattern>
        </defs>
      )}
      <rect
        x="4"
        y="1"
        width="32"
        height="12"
        rx="2"
        fill={hatched ? `url(#${id})` : color}
        stroke="#767676"
        strokeWidth="1"
      />
    </svg>
  );
}

function Item({ swatch, label }: { swatch: ReactNode; label: string }) {
  return (
    <li className="flex items-center gap-2">
      {swatch}
      <span>{label}</span>
    </li>
  );
}

/** Open by default only when the map is wide enough to keep it from covering the routes. */
function wideScreen(): boolean {
  return typeof window.matchMedia === "function"
    ? window.matchMedia("(min-width: 64rem)").matches
    : true;
}

export function Legend({ layer, uncertain }: { layer: LayerId; uncertain: boolean }) {
  const [initiallyOpen] = useState(wideScreen);
  return (
    <details open={initiallyOpen} className={`${card} pointer-events-auto px-4 py-3 text-xs`}>
      <summary className="cursor-pointer text-sm select-none">Legenda</summary>
      <div className="mt-2 grid gap-x-6 gap-y-1.5 split:grid-cols-2">
        <ul className="space-y-1.5">
          {layer === "forecast" && (
            <>
              <Item
                swatch={<AreaSwatch color={rgba(COLORS.p10)} />}
                label="Woda P10: najwęższy zasięg"
              />
              <Item
                swatch={<AreaSwatch color={rgba(COLORS.p50)} />}
                label="Woda P50: prognoza bazowa"
              />
              <Item
                swatch={<AreaSwatch color={rgba(COLORS.p90)} hatched />}
                label="Woda P90: pasmo niepewności"
              />
              {uncertain && (
                <li className="font-medium text-caution">UNCERTAIN: cała prognoza kreskowana</li>
              )}
            </>
          )}
          {layer === "isok" && (
            <Item swatch={<AreaSwatch color={rgba(COLORS.isok)} />} label="ISOK Q1% (statyczne)" />
          )}
          {layer === "ems" && (
            <>
              <Item
                swatch={<AreaSwatch color={rgba(COLORS.ems)} />}
                label="EMSR756 woda (obserwacja)"
              />
              <Item swatch={<AreaSwatch color={rgba(COLORS.emsAoi)} />} label="obszar AOI" />
            </>
          )}
          {layer === "gfm" && (
            <Item swatch={<AreaSwatch color={rgba(COLORS.gfm)} />} label="GFM woda (SAR)" />
          )}
          <Item swatch={<BaseSwatch color={MAP.bridge} width={3.5} />} label="most" />
          <Item swatch={<BaseSwatch color={MAP.dyke} width={2.2} />} label="wał" />
        </ul>
        <ul className="space-y-1.5">
          <Item swatch={<LineSwatch style={ROUTE_STYLES.clear} />} label="Flood-aware A*: CLEAR" />
          <Item swatch={<LineSwatch style={ROUTE_STYLES.caution} />} label="CAUTION" />
          <Item swatch={<LineSwatch style={ROUTE_STYLES.blocked} cross />} label="BLOCKED" />
          <Item swatch={<LineSwatch style={ROUTE_STYLES.baseline} />} label="Naive A* (baseline)" />
        </ul>
      </div>
    </details>
  );
}
