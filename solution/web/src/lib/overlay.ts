import {
  EMS_AOI,
  EMS_FLOOD,
  GFM_EXCLUSION,
  GFM_FLOOD,
  ISOK_Q1,
  type FloodField,
  type RegionPack,
} from "@/sdk";

export type LayerId = "forecast" | "isok" | "ems" | "gfm" | "egms";

export interface LayerDef {
  id: LayerId;
  label: string;
  available: boolean;
  hint: string;
}

type Rgba = readonly [number, number, number, number];

// Map colours mirror the @theme tokens in index.css (canvas cannot read Tailwind utilities).
export const COLORS = {
  p10: [8, 81, 156, 220] as Rgba, // water-p10 #08519c: wet even in the narrowest extent
  p50: [66, 146, 198, 205] as Rgba, // water-p50 #4292c6: median forecast
  p90: [158, 202, 225, 255] as Rgba, // water-p90 #9ecae1: uncertainty band, drawn hatched
  isok: [106, 81, 163, 120] as Rgba, // #6a51a3
  ems: [197, 27, 125, 165] as Rgba, // #c51b7d
  emsAoi: [0, 0, 0, 18] as Rgba,
  gfm: [33, 113, 181, 165] as Rgba, // #2171b5
} as const;

export function rgba(c: Rgba): string {
  return `rgba(${c[0]}, ${c[1]}, ${c[2]}, ${(c[3] / 255).toFixed(3)})`;
}

/** Base map: light and quiet, so water, routes and statuses carry the colour. */
export const MAP = {
  outside: "#e6e6df",
  land: "#fbfbf8",
  road: "rgba(0, 0, 0, 0.26)",
  river: "#2171b5",
  dyke: "#756bb1",
  bridge: "#3f007d",
  casing: "#ffffff",
  ink: "#000000",
} as const;

export interface LineStyle {
  color: string;
  /** stroke width in screen px */
  width: number;
  /** dash pattern in screen px; empty = solid */
  dash: readonly number[];
  cap: "butt" | "round";
}

/** Route lines (frontend-design.md#mapa-i-statusy); every route gets a white casing. */
export const ROUTE_STYLES = {
  clear: { color: "#000000", width: 4, dash: [], cap: "round" },
  caution: { color: "#8a5700", width: 4, dash: [12, 6], cap: "butt" },
  blocked: { color: "#a31b1b", width: 4, dash: [4, 4], cap: "butt" },
  baseline: { color: "#595959", width: 3.5, dash: [0.1, 7], cap: "round" },
} as const satisfies Record<string, LineStyle>;

/** White halo added on each side of a route line, in screen px. */
export const CASING_PX = 2.5;

export function layerDefs(pack: RegionPack | null): LayerDef[] {
  const has = (name: string) => pack !== null && pack.arrays[name] !== undefined;
  return [
    {
      id: "forecast",
      label: "Prognoza SDK",
      available: pack !== null,
      hint: "Głębokość P10 / P50 / P90 z predictFloodField()",
    },
    {
      id: "isok",
      label: "ISOK Q1%",
      available: has("isok"),
      hint: "Statyczna mapa zagrożenia ISOK (Q1%, bit 2)",
    },
    {
      id: "ems",
      label: "Satelita EMSR756",
      available: has("ems"),
      hint: "Obserwacja Copernicus EMS 15.09.2024 (tylko podgląd; silnik nie czyta tej warstwy)",
    },
    {
      id: "gfm",
      label: "Sentinel-1 GFM",
      available: has("gfm"),
      hint: "Copernicus GFM: woda widziana przez SAR (bit 1)",
    },
    { id: "egms", label: "EGMS", available: false, hint: "brak otwartych danych dla PL" },
  ];
}

function put(px: Uint8ClampedArray, i: number, c: Rgba): void {
  const o = i * 4;
  px[o] = c[0];
  px[o + 1] = c[1];
  px[o + 2] = c[2];
  px[o + 3] = c[3];
}

/**
 * Paint one overlay layer into RGBA pixels at grid resolution (row 0 = north, like the pack).
 * With `band`, forecast cells wet only in P90 go there instead (the map draws that buffer
 * hatched). Returns the number of painted cells.
 */
export function paintLayer(
  px: Uint8ClampedArray,
  layer: LayerId,
  pack: RegionPack,
  field: FloodField | null,
  band?: Uint8ClampedArray,
): number {
  px.fill(0);
  band?.fill(0);
  const n = pack.width * pack.height;
  let painted = 0;
  if (layer === "forecast") {
    if (!field) return 0;
    const { depthP10: d10, depthP50: d50, depthP90: d90 } = field;
    for (let i = 0; i < n; i++) {
      if (d90[i] <= 0) continue;
      painted++;
      if (d10[i] > 0) put(px, i, COLORS.p10);
      else if (d50[i] > 0) put(px, i, COLORS.p50);
      else put(band ?? px, i, COLORS.p90);
    }
    return painted;
  }
  if (layer === "isok") {
    const isok = pack.arrays.isok;
    if (!isok) return 0;
    for (let i = 0; i < n; i++) {
      if (isok[i] & ISOK_Q1) {
        put(px, i, COLORS.isok);
        painted++;
      }
    }
    return painted;
  }
  if (layer === "ems") {
    // Display-only truth layer (the SDK's predictor never reads it).
    const ems = pack.arrays.ems;
    if (!ems) return 0;
    for (let i = 0; i < n; i++) {
      const b = ems[i];
      if (b & EMS_FLOOD) {
        put(px, i, COLORS.ems);
        painted++;
      } else if (b & EMS_AOI) {
        put(px, i, COLORS.emsAoi);
      }
    }
    return painted;
  }
  if (layer === "gfm") {
    const gfm = pack.arrays.gfm;
    if (!gfm) return 0;
    for (let i = 0; i < n; i++) {
      const b = gfm[i];
      if (b & GFM_FLOOD && !(b & GFM_EXCLUSION)) {
        put(px, i, COLORS.gfm);
        painted++;
      }
    }
    return painted;
  }
  return 0;
}
