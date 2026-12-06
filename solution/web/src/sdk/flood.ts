/**
 * Layers 2–3: stage forecast with uncertainty and the calibrated flood field.
 *
 * 1:1 port of `solution/engine/flood.py`; formulas AND operation order match the Python reference
 * so results agree to the last few ulps (golden vectors: depths < 1e-4 m, p < 1e-6).
 */

import {
  GFM_EXCLUSION,
  GFM_FLOOD,
  ISOK_BREACH,
  ISOK_Q02,
  ISOK_Q1,
  ISOK_Q10,
  NODATA_U16,
  TERRAIN_OFFSET_CM,
} from "./pack";
import type {
  FloodField,
  FloodInput,
  GaugeMeta,
  IntArray,
  Model,
  RegionPack,
  Stage,
} from "./types";

export const Z90 = 1.2816;
export const DH_CLIP = 3.0;
export const Z_CLIP = 40.0;

export const DEFAULT_MODEL: Model = {
  k: 1.0,
  tau_h: 12.0,
  sigma0_cm: 15.0,
  sigma_age_cm_h: 2.0,
  sigma_rate: 0.5,
  up_gain: 0.5,
  max_age_h: 6.0,
  use_terrain: true,
  use_connectivity: true,
  p_block: 0.6,
  p_warn: 0.3,
  weights: { bias: -4.0, dh: 2.0, q10: 0, q1: 0, q02: 0, breach: 0, slope: 0, gfm: 0 },
};

export const DEFAULT_INPUT: FloodInput = {
  stage_cm: null,
  rate_cm_h: 0.0,
  data_age_h: 0.0,
  horizon_h: 0.0,
  levee_breach: false,
  upstream_delta_cm: 0.0,
  upstream_lag_h: 0.0,
  use_gfm: false,
};

export type FloodInputLike = Partial<FloodInput>;

export function floodInput(p: FloodInputLike = {}): FloodInput {
  return {
    stage_cm: p.stage_cm ?? null,
    rate_cm_h: p.rate_cm_h ?? 0.0,
    data_age_h: p.data_age_h ?? 0.0,
    horizon_h: p.horizon_h ?? 0.0,
    levee_breach: p.levee_breach ?? false,
    upstream_delta_cm: p.upstream_delta_cm ?? 0.0,
    upstream_lag_h: p.upstream_lag_h ?? 0.0,
    use_gfm: p.use_gfm ?? false,
  };
}

export function modelFromJson(obj: Partial<Model> | undefined): Model {
  return {
    ...DEFAULT_MODEL,
    ...obj,
    weights: { ...DEFAULT_MODEL.weights, ...obj?.weights },
  };
}

export interface Gauge {
  ref_cm: number;
  warning_cm: number;
  alarm_cm: number;
  max_calibrated_cm: number;
}

export function gaugeOf(meta: { gauge: GaugeMeta }): Gauge {
  const g = meta.gauge;
  return {
    ref_cm: Number(g.ref_cm),
    warning_cm: Number(g.warning_cm),
    alarm_cm: Number(g.alarm_cm),
    max_calibrated_cm: Number(g.max_calibrated_cm),
  };
}

/** Forecast stage quantiles `t_h` hours after the decision time. */
export function stageAt(inp: FloodInput, model: Model, gauge: Gauge, t_h: number): Stage {
  const reasons: string[] = [];
  if (inp.stage_cm === null) {
    const top = (model.k * (gauge.max_calibrated_cm - gauge.ref_cm)) / 100.0;
    return {
      h10_cm: gauge.ref_cm,
      h50_cm: gauge.ref_cm,
      h90_cm: gauge.max_calibrated_cm,
      w10_m: 0.0,
      w50_m: 0.0,
      w90_m: Math.max(0.0, top),
      status: "UNCERTAIN",
      reasons: ["no gauge reading"],
    };
  }
  const s = Math.max(0.0, inp.data_age_h + t_h);
  let h50 = inp.stage_cm + inp.rate_cm_h * model.tau_h * (1.0 - Math.exp(-s / model.tau_h));
  if (inp.upstream_delta_cm !== 0.0) {
    const late = Math.max(0.0, s - inp.upstream_lag_h);
    h50 = h50 + model.up_gain * inp.upstream_delta_cm * (1.0 - Math.exp(-late / model.tau_h));
  }
  const sigma =
    model.sigma0_cm + model.sigma_age_cm_h * s + model.sigma_rate * Math.abs(inp.rate_cm_h) * s;
  const h10 = h50 - Z90 * sigma;
  const h90 = h50 + Z90 * sigma;
  if (inp.data_age_h > model.max_age_h) reasons.push("stale gauge reading");
  if (h90 > gauge.max_calibrated_cm) reasons.push("beyond calibrated range");
  const w10 = Math.max(0.0, (model.k * (h10 - gauge.ref_cm)) / 100.0);
  const w50 = Math.max(0.0, (model.k * (h50 - gauge.ref_cm)) / 100.0);
  const w90 = Math.max(0.0, (model.k * (h90 - gauge.ref_cm)) / 100.0);
  return {
    h10_cm: h10,
    h50_cm: h50,
    h90_cm: h90,
    w10_m: w10,
    w50_m: w50,
    w90_m: w90,
    status: reasons.length ? "UNCERTAIN" : "OK",
    reasons,
  };
}

/** Everything in the logit and the spill level that does not depend on the water height. */
export interface StaticTerms {
  spillEff: Float64Array;
  zStatic: Float64Array;
}

function terrainMetres(raw: IntArray): Float64Array {
  const out = new Float64Array(raw.length);
  for (let i = 0; i < raw.length; i++) {
    const v = raw[i];
    out[i] = v === NODATA_U16 ? Infinity : (v - TERRAIN_OFFSET_CM) / 100.0;
  }
  return out;
}

/** Static per-cell arrays derived once from a pack (the predictor's only view of the pack). */
export class Terrain {
  readonly n: number;
  readonly rem: Float64Array;
  readonly spill: Float64Array;
  readonly isok: IntArray;
  readonly slopeDeg: Float64Array;
  readonly gfm: IntArray;
  readonly hasGfm: boolean;
  readonly gauge: Gauge;
  readonly model: Model;
  readonly gfmModel: Model | null;
  private readonly cache = new Map<string, StaticTerms>();

  constructor(pack: RegionPack) {
    const a = pack.arrays;
    this.rem = terrainMetres(a.rem);
    this.spill = terrainMetres(a.spill);
    this.n = this.rem.length;
    this.isok = a.isok;
    this.slopeDeg = new Float64Array(this.n);
    for (let i = 0; i < this.n; i++) this.slopeDeg[i] = a.slope[i] / 4.0;
    this.hasGfm = a.gfm !== undefined;
    this.gfm = a.gfm ?? new Uint8Array(this.n);
    this.gauge = gaugeOf(pack.meta);
    this.model = modelFromJson(pack.meta.model);
    this.gfmModel = pack.meta.gfm_model ? modelFromJson(pack.meta.gfm_model) : null;
  }

  /** `spill_effective` + `logit_static`, cached per (model weights, breach, gfm). */
  staticTerms(model: Model, inp: FloodInput): StaticTerms {
    const key = `${model.use_connectivity}|${inp.levee_breach}|${inp.use_gfm}|${JSON.stringify(model.weights)}`;
    let st = this.cache.get(key);
    if (st) return st;
    const { n, isok, rem, gfm, slopeDeg } = this;
    const w = model.weights;
    const base = model.use_connectivity ? this.spill : rem;
    const spillEff = inp.levee_breach ? new Float64Array(n) : base;
    const zStatic = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      const b = isok[i];
      let z =
        w.bias +
        w.q10 * (b & ISOK_Q10 ? 1 : 0) +
        w.q1 * (b & ISOK_Q1 ? 1 : 0) +
        w.q02 * (b & ISOK_Q02 ? 1 : 0) +
        w.slope * (slopeDeg[i] / 10.0);
      if (inp.levee_breach) {
        const inBreach = b & ISOK_BREACH ? 1 : 0;
        z = z + w.breach * inBreach;
        spillEff[i] = inBreach ? rem[i] : base[i];
      }
      if (inp.use_gfm) {
        const g = gfm[i];
        z = z + w.gfm * (g & GFM_FLOOD && !(g & GFM_EXCLUSION) ? 1 : 0);
      }
      zStatic[i] = z;
    }
    st = { spillEff, zStatic };
    if (this.cache.size > 16) this.cache.clear();
    this.cache.set(key, st);
    return st;
  }
}

const terrains = new WeakMap<RegionPack, Terrain>();

/** The Terrain of a pack, built once and reused. */
export function terrainOf(pack: RegionPack): Terrain {
  let t = terrains.get(pack);
  if (!t) {
    t = new Terrain(pack);
    terrains.set(pack, t);
  }
  return t;
}

export function sigmoid(z: number): number {
  return 1.0 / (1.0 + Math.exp(-Math.min(Z_CLIP, Math.max(-Z_CLIP, z))));
}

export interface FieldBuffers {
  depthP10: Float64Array;
  depthP50: Float64Array;
  depthP90: Float64Array;
  probFlood: Float64Array;
}

export function allocFieldBuffers(n: number): FieldBuffers {
  return {
    depthP10: new Float64Array(n),
    depthP50: new Float64Array(n),
    depthP90: new Float64Array(n),
    probFlood: new Float64Array(n),
  };
}

/**
 * Full-field P10/P50/P90 depth (m) and p_flood at `input.horizon_h`.
 * Pass `out` (from `allocFieldBuffers`) to reuse memory between slider updates.
 */
export function predictFloodField(
  source: RegionPack | Terrain,
  input: FloodInputLike,
  model?: Model,
  out?: FieldBuffers,
): FloodField {
  const t0 = performance.now();
  const terrain = source instanceof Terrain ? source : terrainOf(source);
  const inp = floodInput(input);
  const m = model ?? (inp.use_gfm && terrain.gfmModel ? terrain.gfmModel : terrain.model);
  const st = stageAt(inp, m, terrain.gauge, inp.horizon_h);
  const { spillEff, zStatic } = terrain.staticTerms(m, inp);
  const n = terrain.n;
  const buf = out && out.depthP10.length === n ? out : allocFieldBuffers(n);
  const { depthP10, depthP50, depthP90, probFlood } = buf;
  const rem = terrain.rem;
  const { w10_m: w10, w50_m: w50, w90_m: w90 } = st;
  const dh = m.weights.dh;
  if (m.use_terrain) {
    // At or below reference river stage (w_m <= 0), flood depth is strictly 0 even if a
    // channel or legacy pack cell has negative REM and spill == 0.
    const pos10 = w10 > 0.0;
    const pos50 = w50 > 0.0;
    const pos90 = w90 > 0.0;
    for (let i = 0; i < n; i++) {
      const sp = spillEff[i];
      const r = rem[i];
      const d10 = pos10 && w10 >= sp ? w10 - r : 0.0;
      const d50 = pos50 && w50 >= sp ? w50 - r : 0.0;
      const d90 = pos90 && w90 >= sp ? w90 - r : 0.0;
      depthP10[i] = d10 > 0.0 ? d10 : 0.0;
      depthP50[i] = d50 > 0.0 ? d50 : 0.0;
      depthP90[i] = d90 > 0.0 ? d90 : 0.0;
      const x = w50 - sp;
      const z = zStatic[i] + dh * (x < -DH_CLIP ? -DH_CLIP : x > DH_CLIP ? DH_CLIP : x);
      probFlood[i] = 1.0 / (1.0 + Math.exp(-(z < -Z_CLIP ? -Z_CLIP : z > Z_CLIP ? Z_CLIP : z)));
    }
  } else {
    depthP10.fill(0);
    depthP50.fill(0);
    depthP90.fill(0);
    for (let i = 0; i < n; i++) probFlood[i] = sigmoid(zStatic[i]);
  }
  return {
    ...buf,
    stage: st,
    status: st.status,
    reasons: st.reasons,
    computeMs: performance.now() - t0,
  };
}

/** Scalar version of `predictFloodField` for one cell: [depth10, depth50, depth90, p]. */
export function cellState(
  terrain: Terrain,
  model: Model,
  inp: FloodInput,
  st: Stage,
  cell: number,
): [number, number, number, number] {
  const rem = terrain.rem[cell];
  let spill = model.use_connectivity ? terrain.spill[cell] : rem;
  const isok = terrain.isok[cell];
  if (inp.levee_breach && isok & ISOK_BREACH) spill = rem;
  const w = model.weights;
  let z = w.bias;
  if (isok & ISOK_Q10) z += w.q10;
  if (isok & ISOK_Q1) z += w.q1;
  if (isok & ISOK_Q02) z += w.q02;
  z += w.slope * (terrain.slopeDeg[cell] / 10.0);
  if (inp.levee_breach && isok & ISOK_BREACH) z += w.breach;
  if (inp.use_gfm) {
    const g = terrain.gfm[cell];
    if (g & GFM_FLOOD && !(g & GFM_EXCLUSION)) z += w.gfm;
  }
  let d: [number, number, number] = [0.0, 0.0, 0.0];
  if (model.use_terrain) {
    z += w.dh * Math.min(DH_CLIP, Math.max(-DH_CLIP, st.w50_m - spill));
    d = [st.w10_m, st.w50_m, st.w90_m].map((wm) =>
      wm > 0.0 && wm >= spill ? Math.max(0.0, wm - rem) : 0.0,
    ) as [number, number, number];
  }
  return [d[0], d[1], d[2], sigmoid(z)];
}

export interface FieldSummary {
  stage: Stage;
  status: Stage["status"];
  reasons: string[];
  cells: number;
  wetP10: number;
  wetP50: number;
  wetP90: number;
  maxDepthP50M: number;
  computeMs: number;
}

/** Small JSON-able summary of a field (no per-cell arrays). */
export function summarizeField(f: FloodField): FieldSummary {
  let wet10 = 0;
  let wet50 = 0;
  let wet90 = 0;
  let max50 = 0;
  const n = f.depthP50.length;
  for (let i = 0; i < n; i++) {
    if (f.depthP10[i] > 0) wet10++;
    const d = f.depthP50[i];
    if (d > 0) {
      wet50++;
      if (d > max50) max50 = d;
    }
    if (f.depthP90[i] > 0) wet90++;
  }
  return {
    stage: f.stage,
    status: f.status,
    reasons: f.reasons,
    cells: n,
    wetP10: wet10,
    wetP50: wet50,
    wetP90: wet90,
    maxDepthP50M: max50,
    computeMs: f.computeMs,
  };
}
