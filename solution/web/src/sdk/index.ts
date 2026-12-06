/**
 * Offline Flood Engine SDK — public API.
 *
 *     const engine = await FloodEngine.load("nysa-2024");          // RegionPack, offline-cached
 *     const field = engine.predict({ stage_cm: 420, rate_cm_h: 5 }); // P10/P50/P90 depth + p_flood
 *     const cmp = engine.compare(input, { start, goal, d_crit_m: 0.3 }); // naive vs flood-aware A*
 *
 * Framework-free; runs in any browser, WebView or worker (needs DecompressionStream).
 */

import {
  allocFieldBuffers,
  floodInput,
  predictFloodField,
  stageAt,
  summarizeField,
  terrainOf,
  type FieldBuffers,
  type FloodInputLike,
  type Terrain,
} from "./flood";
import { loadRegionPack, type PackSource } from "./pack";
import { compareWithNaiveAStar, routeFloodAwareAStar } from "./router";
import type {
  FloodField,
  Model,
  RegionPack,
  RouteComparison,
  RouteRequest,
  RouteResult,
  Stage,
} from "./types";

export * from "./types";
export {
  DEFAULT_INPUT,
  DEFAULT_MODEL,
  DH_CLIP,
  Terrain,
  Z90,
  Z_CLIP,
  allocFieldBuffers,
  cellState,
  floodInput,
  gaugeOf,
  modelFromJson,
  predictFloodField,
  sigmoid,
  stageAt,
  summarizeField,
  terrainOf,
} from "./flood";
export type { FieldBuffers, FieldSummary, FloodInputLike, Gauge, StaticTerms } from "./flood";
export {
  EMS_AOI,
  EMS_FLOOD,
  GFM_EXCLUSION,
  GFM_FLOOD,
  GFM_NODATA,
  GFM_REFWATER,
  ISOK_BREACH,
  ISOK_DAM,
  ISOK_Q02,
  ISOK_Q1,
  ISOK_Q10,
  NODATA_U16,
  PACK_BASE,
  SCHEMA,
  TERRAIN_OFFSET_CM,
  base64ToBytes,
  buildAdjacency,
  cellOf,
  decodeArray,
  inflate,
  listPacks,
  loadRegionPack,
  packKx,
  parsePack,
} from "./pack";
export type { LoadedPack, PackSource } from "./pack";
export {
  BLOCKED,
  CAUTION,
  CLEAR,
  EARTH_R,
  EdgeJudge,
  PROFILES,
  ZONE_NAMES,
  compareWithNaiveAStar,
  haversine,
  routeFloodAwareAStar,
  routeRequest,
  snap,
} from "./router";
export type { FullRouteRequest, ProfileId } from "./router";

/** Convenience wrapper: one pack, its Terrain and model, reusable field buffers. */
export class FloodEngine {
  readonly pack: RegionPack;
  readonly bytes: number;
  readonly source: PackSource;
  readonly terrain: Terrain;
  model: Model;
  private buffers: FieldBuffers;

  constructor(pack: RegionPack, bytes = 0, source: PackSource = "network") {
    this.pack = pack;
    this.bytes = bytes;
    this.source = source;
    this.terrain = terrainOf(pack);
    this.model = this.terrain.model;
    this.buffers = allocFieldBuffers(this.terrain.n);
  }

  static async load(id: string, base?: string): Promise<FloodEngine> {
    const { pack, bytes, source } = await loadRegionPack(id, base);
    const engine = new FloodEngine(pack, bytes, source);
    engine.warmUp();
    return engine;
  }

  /** Resolve the jointly-calibrated GFM model when `use_gfm` is active and available. */
  private activeModel(inp: { use_gfm?: boolean }): Model {
    if (inp.use_gfm && this.model === this.terrain.model && this.terrain.gfmModel) {
      return this.terrain.gfmModel;
    }
    return this.model;
  }

  /**
   * Precompute the static logit/spill terms for every breach × GFM combination and JIT-warm the
   * field kernel, so the first interactive update stays inside the frame budget. Returns ms spent.
   */
  warmUp(): number {
    const t0 = performance.now();
    for (const levee_breach of [false, true]) {
      for (const use_gfm of this.terrain.hasGfm ? [false, true] : [false]) {
        const m = this.activeModel({ use_gfm });
        this.terrain.staticTerms(m, floodInput({ levee_breach, use_gfm }));
      }
    }
    this.predict({ stage_cm: this.terrain.gauge.ref_cm });
    return performance.now() - t0;
  }

  /** Stage quantiles at `t_h` hours after the decision time (defaults to the input horizon). */
  stage(input: FloodInputLike, t_h?: number): Stage {
    const inp = floodInput(input);
    return stageAt(inp, this.activeModel(inp), this.terrain.gauge, t_h ?? inp.horizon_h);
  }

  /**
   * Full-field forecast. The returned arrays are the engine's reusable buffers and are overwritten
   * by the next call; pass `{ copy: true }` to keep them.
   */
  predict(input: FloodInputLike, opts: { copy?: boolean } = {}): FloodField {
    const inp = floodInput(input);
    const f = predictFloodField(this.terrain, inp, this.activeModel(inp), this.buffers);
    if (!opts.copy) return f;
    return {
      ...f,
      depthP10: f.depthP10.slice(),
      depthP50: f.depthP50.slice(),
      depthP90: f.depthP90.slice(),
      probFlood: f.probFlood.slice(),
    };
  }

  summarize(field: FloodField) {
    return summarizeField(field);
  }

  route(input: FloodInputLike, request: RouteRequest): RouteResult {
    const inp = floodInput(input);
    return routeFloodAwareAStar(this.pack, this.terrain, this.activeModel(inp), inp, request);
  }

  compare(input: FloodInputLike, request: RouteRequest): RouteComparison {
    const inp = floodInput(input);
    return compareWithNaiveAStar(this.pack, this.terrain, this.activeModel(inp), inp, request);
  }
}
