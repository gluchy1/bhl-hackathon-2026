import type { LonLat, Polylines, RegionPack } from "@/sdk";

/**
 * Pack-local equirectangular "world" metres: x east from the west edge, y south from the north
 * edge — the same frame as the grid (cell = floor(x / cell_m), floor(y / cell_m)).
 */
export function toWorld(pack: RegionPack, lon: number, lat: number): [number, number] {
  const [w, , , n] = pack.bbox;
  return [(lon - w) * pack.kx, (n - lat) * pack.ky];
}

export function toLonLat(pack: RegionPack, x: number, y: number): LonLat {
  const [w, , , n] = pack.bbox;
  return [w + x / pack.kx, n - y / pack.ky];
}

export interface WorldLines {
  /** offsets in points (len = count + 1) */
  off: Uint32Array;
  /** interleaved world x, y */
  xy: Float32Array;
}

export function projectLines(pack: RegionPack, lines: Polylines | null): WorldLines | null {
  if (!lines) return null;
  const [w, , , n] = pack.bbox;
  const pts = lines.coordsE6.length / 2;
  const xy = new Float32Array(pts * 2);
  for (let i = 0; i < pts; i++) {
    xy[2 * i] = (lines.coordsE6[2 * i] / 1e6 - w) * pack.kx;
    xy[2 * i + 1] = (n - lines.coordsE6[2 * i + 1] / 1e6) * pack.ky;
  }
  return { off: lines.off, xy };
}

export interface Extent {
  width: number;
  height: number;
}

export function packExtent(pack: RegionPack): Extent {
  return { width: pack.width * pack.cellM, height: pack.height * pack.cellM };
}

/** Screen transform: screen = (world - origin) * scale. */
export interface View {
  x0: number;
  y0: number;
  scale: number;
}

export function fitView(extent: Extent, w: number, h: number, pad = 16): View {
  const scale = Math.min((w - 2 * pad) / extent.width, (h - 2 * pad) / extent.height);
  const s = scale > 0 && Number.isFinite(scale) ? scale : 1;
  return {
    scale: s,
    x0: extent.width / 2 - w / 2 / s,
    y0: extent.height / 2 - h / 2 / s,
  };
}

/** Zoom by `factor` keeping the world point under screen (sx, sy) fixed. */
export function zoomAt(
  v: View,
  factor: number,
  sx: number,
  sy: number,
  min = 0.002,
  max = 2,
): View {
  const scale = Math.min(max, Math.max(min, v.scale * factor));
  const wx = v.x0 + sx / v.scale;
  const wy = v.y0 + sy / v.scale;
  return { scale, x0: wx - sx / scale, y0: wy - sy / scale };
}

export interface ScreenPoint {
  x: number;
  y: number;
}

/**
 * Two-finger pinch: zoom by the change in finger distance around the old midpoint,
 * then pan so the world point under the old midpoint sits under the new one.
 */
export function pinchView(
  v: View,
  prev: readonly [ScreenPoint, ScreenPoint],
  next: readonly [ScreenPoint, ScreenPoint],
): View {
  const d0 = Math.hypot(prev[1].x - prev[0].x, prev[1].y - prev[0].y);
  const d1 = Math.hypot(next[1].x - next[0].x, next[1].y - next[0].y);
  const m0x = (prev[0].x + prev[1].x) / 2;
  const m0y = (prev[0].y + prev[1].y) / 2;
  const m1x = (next[0].x + next[1].x) / 2;
  const m1y = (next[0].y + next[1].y) / 2;
  const z = zoomAt(v, d0 > 0 && d1 > 0 ? d1 / d0 : 1, m0x, m0y);
  return { ...z, x0: z.x0 - (m1x - m0x) / z.scale, y0: z.y0 - (m1y - m0y) / z.scale };
}

/** A "nice" scale-bar length (m) close to `target` metres. */
export function niceLength(target: number): number {
  const p = 10 ** Math.floor(Math.log10(Math.max(target, 1e-9)));
  const f = target / p;
  return (f >= 5 ? 5 : f >= 2 ? 2 : 1) * p;
}
