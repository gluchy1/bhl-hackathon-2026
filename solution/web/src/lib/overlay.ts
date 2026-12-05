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

export const COLORS = {
  p10: [30, 64, 175, 225] as Rgba, // dark blue: wet even in the optimistic quantile
  p50: [34, 211, 238, 165] as Rgba, // cyan: median forecast
  p90: [245, 158, 11, 85] as Rgba, // amber, semi-transparent: pessimistic envelope
  isok: [167, 139, 250, 120] as Rgba,
  ems: [236, 72, 153, 170] as Rgba,
  emsAoi: [148, 163, 184, 28] as Rgba,
  gfm: [56, 189, 248, 170] as Rgba,
} as const;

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
 * Returns the number of painted cells.
 */
export function paintLayer(
  px: Uint8ClampedArray,
  layer: LayerId,
  pack: RegionPack,
  field: FloodField | null,
): number {
  px.fill(0);
  const n = pack.width * pack.height;
  let painted = 0;
  if (layer === "forecast") {
    if (!field) return 0;
    const { depthP10: d10, depthP50: d50, depthP90: d90 } = field;
    for (let i = 0; i < n; i++) {
      if (d90[i] <= 0) continue;
      painted++;
      put(px, i, d10[i] > 0 ? COLORS.p10 : d50[i] > 0 ? COLORS.p50 : COLORS.p90);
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
