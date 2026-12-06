/**
 * Layer 4: 3-zone, time-aware A* with vehicle profiles (1:1 port of `solution/engine/router.py`).
 *
 * Each edge (u, v) is judged at the arrival time at u (decision horizon + travel so far):
 * - BLOCKED (2): requires a positive P50 river rise (`stage_cm !== null && w50_m > 0`) and either
 *   `depth_p50 >= d_crit` or `p_flood >= p_block` while water reaches the edge at P90.
 * - CAUTION (1): depth_p90 >= d_crit, or p_flood >= p_warn; travel time x `penalty`.
 * - CLEAR (0): plain travel time. CLEAR means "no signal in our data", never "safe".
 *
 * Bridges ignore cells under the deck until P50 water height exceeds `bridge_reserve_m` (BLOCKED),
 * and enter CAUTION when `w90_m > bridge_reserve_m` or stage status is UNCERTAIN.
 * Heuristic: haversine / v_max (admissible with haversine edge lengths and `penalty >= 1.0`).
 * On time-varying flood waves, single-label A* with permanent node closure acts as a fast greedy
 * time-dependent heuristic rather than an exact multi-label shortest-path solver. Ties break on
 * node index, so Python and TypeScript return identical paths.
 */

import { DH_CLIP, Z_CLIP, floodInput, stageAt, type FloodInputLike, type Terrain } from "./flood";
import { MinHeap } from "./heap";
import type {
  FloodInput,
  LonLat,
  Model,
  RegionPack,
  RouteComparison,
  RouteRequest,
  RouteResult,
  Stage,
  Zone,
} from "./types";

export const CLEAR = 0;
export const CAUTION = 1;
export const BLOCKED = 2;
export const ZONE_NAMES = ["CLEAR", "CAUTION", "BLOCKED"] as const;
export const EARTH_R = 6_371_008.8;
export const PROFILES = { car: 0.15, van: 0.3, truck: 0.45 } as const;
export type ProfileId = keyof typeof PROFILES;

const DEG = Math.PI / 180.0; // CPython math.radians multiplies by pi/180

export interface FullRouteRequest {
  start: LonLat;
  goal: LonLat;
  d_crit_m: number;
  penalty: number;
  bridge_reserve_m: number;
  flood_aware: boolean;
}

export function routeRequest(r: RouteRequest): FullRouteRequest {
  const d_crit_m = r.d_crit_m ?? 0.15;
  const penalty = r.penalty ?? 4.0;
  if (!Number.isFinite(d_crit_m) || d_crit_m <= 0.0) {
    throw new RangeError(`d_crit_m must be > 0, got ${String(d_crit_m)}`);
  }
  if (!Number.isFinite(penalty) || penalty < 1.0) {
    throw new RangeError(`penalty must be >= 1.0, got ${String(penalty)}`);
  }
  return {
    start: r.start,
    goal: r.goal,
    d_crit_m,
    penalty,
    bridge_reserve_m: r.bridge_reserve_m ?? 5.0,
    flood_aware: r.flood_aware ?? true,
  };
}

export function haversine(lon1: number, lat1: number, lon2: number, lat2: number): number {
  const p1 = lat1 * DEG;
  const p2 = lat2 * DEG;
  const dp = p2 - p1;
  const dl = (lon2 - lon1) * DEG;
  const sp = Math.sin(dp / 2);
  const sl = Math.sin(dl / 2);
  const a = sp * sp + Math.cos(p1) * Math.cos(p2) * (sl * sl);
  return 2.0 * EARTH_R * Math.asin(Math.sqrt(Math.min(1.0, a)));
}

/** Nearest graph node with at least one edge (equirectangular metres, ties → lowest index). */
export function snap(pack: RegionPack, lon: number, lat: number): number {
  const g = pack.graph;
  const { kx, ky } = pack;
  let best = -1;
  let bestD = Infinity;
  for (let i = 0; i < g.nNodes; i++) {
    if (g.adjOff[i + 1] === g.adjOff[i]) continue;
    const dx = (g.lon[i] - lon) * kx;
    const dy = (g.lat[i] - lat) * ky;
    const d = dx * dx + dy * dy;
    if (d < bestD) {
      best = i;
      bestD = d;
    }
  }
  return best;
}

interface Bucket {
  stage: Stage;
  zones: Int8Array;
}

/** Evaluates edge zones at a given time; caches the stage (and zones) per quarter-hour bucket. */
export class EdgeJudge {
  private readonly buckets = new Map<number, Bucket>();
  private readonly pack: RegionPack;
  private readonly terrain: Terrain;
  private readonly model: Model;
  private readonly inp: FloodInput;
  private readonly req: FullRouteRequest;
  private readonly spillEff: Float64Array;
  private readonly zStatic: Float64Array;

  constructor(
    pack: RegionPack,
    terrain: Terrain,
    model: Model,
    inp: FloodInput,
    req: FullRouteRequest,
  ) {
    this.pack = pack;
    this.terrain = terrain;
    this.model = model;
    this.inp = inp;
    this.req = req;
    const st = terrain.staticTerms(model, inp);
    this.spillEff = st.spillEff;
    this.zStatic = st.zStatic;
  }

  private bucket(t_h: number): Bucket {
    // Quarter-hour buckets relative to `inp.horizon_h` keep departure aligned with
    // `predictFloodField` for any horizon while remaining piecewise constant and port-identical.
    const b = Math.floor(Math.max(0.0, t_h - this.inp.horizon_h) * 4.0);
    let entry = this.buckets.get(b);
    if (!entry) {
      const stage = stageAt(this.inp, this.model, this.terrain.gauge, this.inp.horizon_h + b / 4.0);
      entry = { stage, zones: new Int8Array(this.pack.graph.nEdges).fill(-1) };
      this.buckets.set(b, entry);
    }
    return entry;
  }

  stage(t_h: number): Stage {
    return this.bucket(t_h).stage;
  }

  /** Zone of edge e at time t_h. */
  edge(e: number, t_h: number): Zone {
    const b = this.bucket(t_h);
    let z = b.zones[e];
    if (z < 0) {
      z = this.evaluate(e, b.stage)[0];
      b.zones[e] = z;
    }
    return z as Zone;
  }

  /** (zone, depth50, depth90, p) of edge e under stage st (same maths as `cell_state`). */
  evaluate(e: number, st: Stage): [Zone, number, number, number] {
    const g = this.pack.graph;
    const req = this.req;
    // Without a gauge reading or at/below reference river level (w50_m <= 0), never hard-block;
    // plausible exposure stays CAUTION / CLEAR (with UNCERTAIN status when applicable).
    const canBlock = this.inp.stage_cm !== null && st.w50_m > 0.0;
    if (g.bridge[e]) {
      if (canBlock && st.w50_m > req.bridge_reserve_m) return [BLOCKED, 0.0, 0.0, 1.0];
      if (st.w90_m > req.bridge_reserve_m || st.status === "UNCERTAIN")
        return [CAUTION, 0.0, 0.0, 0.0];
      return [CLEAR, 0.0, 0.0, 0.0];
    }
    const startK = g.sampleOff[e];
    const endK = g.sampleOff[e + 1];
    if (startK === endK) return [CAUTION, 0.0, 0.0, 0.0];
    const { rem } = this.terrain;
    const { spillEff, zStatic, model } = this;
    const useTerrain = model.use_terrain;
    const dh = model.weights.dh;
    const { w50_m: w50, w90_m: w90 } = st;
    const pos50 = w50 > 0.0;
    const pos90 = w90 > 0.0;
    let d50 = 0.0;
    let d90 = 0.0;
    let p = 0.0;
    for (let k = startK; k < endK; k++) {
      const c = g.samples[k];
      let z = zStatic[c];
      let c50 = 0.0;
      let c90 = 0.0;
      if (useTerrain) {
        const sp = spillEff[c];
        z += dh * Math.min(DH_CLIP, Math.max(-DH_CLIP, w50 - sp));
        c50 = pos50 && w50 >= sp ? Math.max(0.0, w50 - rem[c]) : 0.0;
        c90 = pos90 && w90 >= sp ? Math.max(0.0, w90 - rem[c]) : 0.0;
      }
      const cp = 1.0 / (1.0 + Math.exp(-Math.min(Z_CLIP, Math.max(-Z_CLIP, z))));
      if (c50 > d50) d50 = c50;
      if (c90 > d90) d90 = c90;
      if (cp > p) p = cp;
    }
    if (canBlock && (d50 >= req.d_crit_m || (p >= model.p_block && d90 > 0.0)))
      return [BLOCKED, d50, d90, p];
    if (d90 >= req.d_crit_m || p >= model.p_warn) return [CAUTION, d50, d90, p];
    return [CLEAR, d50, d90, p];
  }
}

function emptyResult(flood_status: Stage["status"], start: number, goal: number): RouteResult {
  return {
    status: "NO_SAFE_ROUTE",
    flood_status,
    start_node: start,
    goal_node: goal,
    nodes: [],
    edges: [],
    zones: [],
    distance_m: 0.0,
    time_s: 0.0,
    cost: 0.0,
    caution_m: 0.0,
    blocked_m: 0.0,
    expanded: 0,
    compute_ms: 0.0,
  };
}

function runAStar(
  pack: RegionPack,
  judge: EdgeJudge,
  inp: FloodInput,
  req: FullRouteRequest,
): RouteResult {
  const t0 = performance.now();
  const g = pack.graph;
  const start = snap(pack, req.start[0], req.start[1]);
  const goal = snap(pack, req.goal[0], req.goal[1]);
  const res = emptyResult(judge.stage(inp.horizon_h).status, start, goal);
  if (start < 0 || goal < 0) {
    res.compute_ms = performance.now() - t0;
    return res;
  }
  let vmax = 0;
  for (let e = 0; e < g.nEdges; e++) if (g.speedKmh[e] > vmax) vmax = g.speedKmh[e];
  const v_max = vmax / 3.6;
  const glon = g.lon[goal];
  const glat = g.lat[goal];
  const h = (n: number) => haversine(g.lon[n], g.lat[n], glon, glat) / v_max;

  const N = g.nNodes;
  const best = new Float64Array(N).fill(Infinity);
  const arrival = new Float64Array(N);
  const prevNode = new Int32Array(N).fill(-1);
  const prevEdge = new Int32Array(N).fill(-1);
  const closed = new Uint8Array(N);
  best[start] = 0.0;
  arrival[start] = 0.0;
  const heap = new MinHeap(256);
  heap.push(h(start), start);
  const { adjOff, adj, u, v, lengthM, speedKmh } = g;
  while (heap.size > 0) {
    const n = heap.pop();
    if (closed[n]) continue;
    closed[n] = 1;
    res.expanded += 1;
    if (n === goal) break;
    const t_h = inp.horizon_h + arrival[n] / 3600.0;
    if (req.flood_aware && judge.stage(t_h).status === "UNCERTAIN") {
      res.flood_status = "UNCERTAIN";
    }
    for (let k = adjOff[n]; k < adjOff[n + 1]; k++) {
      const e = adj[k];
      const m = u[e] === n ? v[e] : u[e];
      if (closed[m]) continue;
      const travel = lengthM[e] / (speedKmh[e] / 3.6);
      let zone: Zone = CLEAR;
      if (req.flood_aware) {
        zone = judge.edge(e, t_h);
        if (zone === BLOCKED) continue;
      }
      const cost = best[n] + (zone === CAUTION ? travel * req.penalty : travel);
      if (cost < best[m]) {
        best[m] = cost;
        arrival[m] = arrival[n] + travel;
        prevNode[m] = n;
        prevEdge[m] = e;
        heap.push(cost + h(m), m);
      }
    }
  }
  if (closed[goal]) {
    const nodes = [goal];
    const edges: number[] = [];
    let cur = goal;
    while (cur !== start) {
      edges.push(prevEdge[cur]);
      cur = prevNode[cur];
      nodes.push(cur);
    }
    nodes.reverse();
    edges.reverse();
    res.status = "OK";
    res.nodes = nodes;
    res.edges = edges;
    res.cost = best[goal];
    // Annotate every edge with its zone at the actual arrival time (also for the naive route),
    // and propagate worst flood_status across departure, every traversed edge, and goal arrival.
    res.flood_status = judge.stage(inp.horizon_h).status;
    let t_s = 0.0;
    for (const e of edges) {
      const travel = lengthM[e] / (speedKmh[e] / 3.6);
      const t_edge = inp.horizon_h + t_s / 3600.0;
      if (judge.stage(t_edge).status === "UNCERTAIN") res.flood_status = "UNCERTAIN";
      const zone = judge.edge(e, t_edge);
      res.zones.push(zone);
      res.distance_m += lengthM[e];
      if (zone === CAUTION) res.caution_m += lengthM[e];
      else if (zone === BLOCKED) res.blocked_m += lengthM[e];
      t_s += travel;
    }
    if (judge.stage(inp.horizon_h + t_s / 3600.0).status === "UNCERTAIN") {
      res.flood_status = "UNCERTAIN";
    }
    res.time_s = t_s;
  }
  res.compute_ms = performance.now() - t0;
  return res;
}

/** Flood-aware (or, with `flood_aware: false`, naive) time-aware A* between two lon/lat points. */
export function routeFloodAwareAStar(
  pack: RegionPack,
  terrain: Terrain,
  model: Model,
  input: FloodInputLike,
  request: RouteRequest,
): RouteResult {
  const inp = floodInput(input);
  const req = routeRequest(request);
  return runAStar(pack, new EdgeJudge(pack, terrain, model, inp, req), inp, req);
}

/** Naive shortest-time A* and flood-aware A* on the same request, plus the deltas. */
export function compareWithNaiveAStar(
  pack: RegionPack,
  terrain: Terrain,
  model: Model,
  input: FloodInputLike,
  request: RouteRequest,
): RouteComparison {
  const t0 = performance.now();
  const inp = floodInput(input);
  const req = routeRequest(request);
  // One judge for both runs: zones depend only on (edge, time bucket, d_crit, bridge reserve).
  const judge = new EdgeJudge(pack, terrain, model, inp, req);
  const naive = runAStar(pack, judge, inp, { ...req, flood_aware: false });
  const aware = runAStar(pack, judge, inp, { ...req, flood_aware: true });
  const ok = naive.status === "OK" && aware.status === "OK";
  return {
    naive,
    aware,
    extraDistanceM: ok ? aware.distance_m - naive.distance_m : 0.0,
    extraTimeS: ok ? aware.time_s - naive.time_s : 0.0,
    avoidedWetM: naive.caution_m + naive.blocked_m - (aware.caution_m + aware.blocked_m),
    computeMs: performance.now() - t0,
  };
}
