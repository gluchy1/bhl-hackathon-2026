/**
 * Wire contracts of the Offline Flood Engine SDK.
 *
 * Everything that crosses a process boundary (RegionPack JSON, model, flood input, route request
 * and result) keeps the snake_case keys of the Python reference (`solution/engine/`), so the same
 * JSON round-trips between the reference engine, the golden vectors and any integrator backend.
 */

export type DType = "u8" | "u16" | "i16" | "i32" | "u32";
export type IntArray = Uint8Array | Uint16Array | Int16Array | Int32Array | Uint32Array;
export type LonLat = readonly [lon: number, lat: number];

export interface EncodedArray {
  dtype: DType;
  /** base64(zlib(little-endian bytes)) */
  data: string;
}

export interface Weights {
  bias: number;
  dh: number;
  q10: number;
  q1: number;
  q02: number;
  breach: number;
  slope: number;
  gfm: number;
}

/** Calibrated scalars + logistic weights, serialised into each RegionPack as `model`. */
export interface Model {
  k: number;
  tau_h: number;
  sigma0_cm: number;
  sigma_age_cm_h: number;
  sigma_rate: number;
  up_gain: number;
  max_age_h: number;
  use_terrain: boolean;
  use_connectivity: boolean;
  /** BLOCKED threshold on p_flood */
  p_block: number;
  /** CAUTION threshold on p_flood */
  p_warn: number;
  weights: Weights;
}

export interface FloodInput {
  /** Gauge stage in cm; `null` = no reading (UNCERTAIN). */
  stage_cm: number | null;
  rate_cm_h: number;
  data_age_h: number;
  horizon_h: number;
  levee_breach: boolean;
  upstream_delta_cm: number;
  upstream_lag_h: number;
  use_gfm: boolean;
}

export type FloodStatus = "OK" | "UNCERTAIN";

export interface Stage {
  h10_cm: number;
  h50_cm: number;
  h90_cm: number;
  /** water height above the river surface (m) */
  w10_m: number;
  w50_m: number;
  w90_m: number;
  status: FloodStatus;
  reasons: string[];
}

export interface GaugeMeta {
  station?: string;
  id?: string;
  river?: string;
  lon?: number;
  lat?: number;
  ref_cm: number;
  warning_cm: number;
  alarm_cm: number;
  max_calibrated_cm: number;
  live_example?: { stage_cm: number; measured: string };
  [key: string]: unknown;
}

export interface Scenario {
  label?: string;
  stage_cm: number | null;
  rate_cm_h: number;
  data_age_h: number;
  horizon_h: number;
  levee_breach: boolean;
}

export interface Preset {
  id: string;
  name: string;
  from: LonLat;
  to: LonLat;
  [key: string]: unknown;
}

export interface Poi {
  kind: string;
  name: string;
  lon: number;
  lat: number;
}

export interface PolylineDoc {
  off: EncodedArray;
  coords_e6: EncodedArray;
  count?: number;
}

/** Pack metadata: everything in the pack JSON except the encoded arrays. */
export interface PackMeta {
  schema: string;
  id: string;
  name: string;
  bbox: [west: number, south: number, east: number, north: number];
  cell_m: number;
  width: number;
  height: number;
  gauge: GaugeMeta;
  model?: Model;
  gfm_model?: Model;
  model_provenance?: string;
  scenarios?: Record<string, Scenario>;
  default_scenario?: string;
  presets?: Preset[];
  pois?: Poi[];
  sources?: string[];
  has_historical_ems?: boolean;
  fold?: number | null;
  built?: string;
  event?: unknown;
  egms?: unknown;
  stats?: unknown;
}

export interface PackDoc extends PackMeta {
  arrays: Record<string, EncodedArray>;
  graph: Record<string, EncodedArray>;
  vectors?: {
    roads?: { edge_coord_off: EncodedArray; edge_coords_e6: EncodedArray };
    rivers?: PolylineDoc;
    dykes?: PolylineDoc;
  };
}

export interface PackIndexEntry {
  id: string;
  name: string;
  bytes: number;
  has_historical_ems?: boolean;
}

export interface Graph {
  nNodes: number;
  nEdges: number;
  lon: Float64Array;
  lat: Float64Array;
  u: Uint32Array;
  v: Uint32Array;
  lengthM: Float64Array;
  speedKmh: Uint8Array;
  bridge: Uint8Array;
  oneway: Uint8Array;
  sampleOff: Uint32Array;
  samples: Uint32Array;
  /** CSR adjacency: node -> edge ids (edge order, as `build_adjacency`) */
  adjOff: Int32Array;
  adj: Int32Array;
}

export interface Polylines {
  /** offsets into `coords` in points (len = count + 1) */
  off: Uint32Array;
  /** interleaved lon_e6, lat_e6 */
  coordsE6: Int32Array;
}

export interface PackVectors {
  roads: Polylines | null;
  rivers: Polylines | null;
  dykes: Polylines | null;
}

export interface RegionPack {
  id: string;
  name: string;
  meta: PackMeta;
  arrays: Record<string, IntArray>;
  graph: Graph;
  vectors: PackVectors;
  width: number;
  height: number;
  cellM: number;
  bbox: [number, number, number, number];
  /** metres per degree of longitude at the pack's mid latitude */
  kx: number;
  /** metres per degree of latitude */
  ky: number;
}

export type Zone = 0 | 1 | 2;
export type RouteStatus = "OK" | "NO_SAFE_ROUTE";

export interface RouteRequest {
  start: LonLat;
  goal: LonLat;
  /** critical water depth for the vehicle profile (m) */
  d_crit_m?: number;
  penalty?: number;
  bridge_reserve_m?: number;
  flood_aware?: boolean;
}

export interface RouteResult {
  status: RouteStatus;
  flood_status: FloodStatus;
  start_node: number;
  goal_node: number;
  nodes: number[];
  edges: number[];
  /** zone of each edge at its arrival time: 0 CLEAR, 1 CAUTION, 2 BLOCKED */
  zones: Zone[];
  distance_m: number;
  time_s: number;
  cost: number;
  caution_m: number;
  /** metres on edges the flood-aware router would block (naive route only) */
  blocked_m: number;
  expanded: number;
  compute_ms: number;
}

export interface RouteComparison {
  naive: RouteResult;
  aware: RouteResult;
  extraDistanceM: number;
  extraTimeS: number;
  /** naive metres in CAUTION/BLOCKED minus flood-aware metres in CAUTION/BLOCKED */
  avoidedWetM: number;
  computeMs: number;
}

export interface FloodField {
  depthP10: Float64Array;
  depthP50: Float64Array;
  depthP90: Float64Array;
  probFlood: Float64Array;
  stage: Stage;
  status: FloodStatus;
  reasons: string[];
  computeMs: number;
}
