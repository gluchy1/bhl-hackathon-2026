/**
 * RegionPack decoding and offline loading (port of `solution/engine/pack.py`).
 *
 * Grid: `width × height` cells of `cell_m` metres, row-major, row 0 = north. Typed arrays are
 * base64(zlib(little-endian bytes)); the browser inflates them with the native DecompressionStream.
 */

import type {
  DType,
  EncodedArray,
  Graph,
  IntArray,
  PackDoc,
  PackIndexEntry,
  PackVectors,
  Polylines,
  RegionPack,
} from "./types";

export const SCHEMA = "flood-region-pack/1";
export const TERRAIN_OFFSET_CM = 2000;
export const NODATA_U16 = 65535;
export const MAX_INFLATE_BYTES = 64 * 1024 * 1024;

// ISOK bits (cumulative: Q10 ⊂ Q1 ⊂ Q0.2)
export const ISOK_Q10 = 1;
export const ISOK_Q1 = 2;
export const ISOK_Q02 = 4;
export const ISOK_BREACH = 8;
export const ISOK_DAM = 16;
// GFM bits
export const GFM_FLOOD = 1;
export const GFM_EXCLUSION = 2;
export const GFM_REFWATER = 4;
export const GFM_NODATA = 8;
// EMS truth bits (display only; the engine never reads truth layers)
export const EMS_FLOOD = 1;
export const EMS_AOI = 2;

const KY = 110_540.0;
const DEG = Math.PI / 180.0; // same constant as CPython's math.radians

const BYTES: Record<DType, number> = { u8: 1, u16: 2, i16: 2, i32: 4, u32: 4 };
const LITTLE_ENDIAN = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;

export function base64ToBytes(b64: string): Uint8Array<ArrayBuffer> {
  const native = (Uint8Array as unknown as { fromBase64?: (s: string) => Uint8Array<ArrayBuffer> })
    .fromBase64;
  if (typeof native === "function") return native(b64);
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

/** zlib inflate (RFC 1950, as Python `zlib.compress`) via the native DecompressionStream. */
export async function inflate(bytes: Uint8Array<ArrayBuffer>): Promise<Uint8Array<ArrayBuffer>> {
  const ds = new DecompressionStream("deflate");
  const writer = ds.writable.getWriter();
  const reader = ds.readable.getReader();
  const writePromise = (async () => {
    try {
      await writer.write(bytes);
      await writer.close();
    } catch {
      // Errors surface through the readable side or are handled below.
    }
  })();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_INFLATE_BYTES) {
        await reader.cancel();
        throw new Error(`compressed array exceeds ${MAX_INFLATE_BYTES} byte limit`);
      }
      chunks.push(value);
    }
    await writePromise;
  } catch (err) {
    await reader.cancel().catch(() => undefined);
    await writePromise;
    throw err;
  }
  if (chunks.length === 1 && chunks[0].byteOffset === 0) {
    return new Uint8Array(chunks[0].buffer as ArrayBuffer, 0, total);
  }
  const out = new Uint8Array(total);
  let off = 0;
  for (const c of chunks) {
    out.set(c, off);
    off += c.byteLength;
  }
  return out;
}

function view(dtype: DType, raw: Uint8Array<ArrayBuffer>): IntArray {
  const width = BYTES[dtype];
  if (raw.byteLength % width !== 0) throw new Error(`array length not a multiple of ${width}`);
  const n = raw.byteLength / width;
  if (dtype === "u8") return raw;
  if (LITTLE_ENDIAN) {
    // Copy into a fresh, aligned buffer (the inflated chunk may not start at an aligned offset).
    const buf = raw.byteOffset % width === 0 ? raw.buffer : raw.slice().buffer;
    const off = raw.byteOffset % width === 0 ? raw.byteOffset : 0;
    switch (dtype) {
      case "u16":
        return new Uint16Array(buf, off, n);
      case "i16":
        return new Int16Array(buf, off, n);
      case "i32":
        return new Int32Array(buf, off, n);
      case "u32":
        return new Uint32Array(buf, off, n);
    }
  }
  const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  switch (dtype) {
    case "u16":
      return Uint16Array.from({ length: n }, (_, i) => dv.getUint16(i * 2, true));
    case "i16":
      return Int16Array.from({ length: n }, (_, i) => dv.getInt16(i * 2, true));
    case "i32":
      return Int32Array.from({ length: n }, (_, i) => dv.getInt32(i * 4, true));
    case "u32":
      return Uint32Array.from({ length: n }, (_, i) => dv.getUint32(i * 4, true));
  }
}

export async function decodeArray(obj: EncodedArray): Promise<IntArray> {
  if (!(obj.dtype in BYTES)) throw new Error(`unsupported dtype ${obj.dtype}`);
  return view(obj.dtype, await inflate(base64ToBytes(obj.data)));
}

/** Outgoing CSR adjacency exactly like `build_adjacency`: u always, v when not one-way. */
export function buildAdjacency(
  nNodes: number,
  u: ArrayLike<number>,
  v: ArrayLike<number>,
  oneway?: ArrayLike<number>,
): { adjOff: Int32Array; adj: Int32Array } {
  const adjOff = new Int32Array(nNodes + 1);
  for (let e = 0; e < u.length; e++) {
    adjOff[u[e] + 1]++;
    if (!oneway || !oneway[e]) adjOff[v[e] + 1]++;
  }
  for (let i = 0; i < nNodes; i++) adjOff[i + 1] += adjOff[i];
  const cursor = adjOff.slice(0, nNodes);
  const adj = new Int32Array(adjOff[nNodes]);
  for (let e = 0; e < u.length; e++) {
    adj[cursor[u[e]]++] = e;
    if (!oneway || !oneway[e]) adj[cursor[v[e]]++] = e;
  }
  return { adjOff, adj };
}

function asType<T extends IntArray>(arr: IntArray, ctor: new (a: ArrayLike<number>) => T): T {
  return arr instanceof ctor ? arr : new ctor(arr);
}

async function decodePolylines(
  off: EncodedArray | undefined,
  coords: EncodedArray | undefined,
): Promise<Polylines | null> {
  if (!off || !coords) return null;
  const [o, c] = await Promise.all([decodeArray(off), decodeArray(coords)]);
  return { off: asType(o, Uint32Array), coordsE6: asType(c, Int32Array) };
}

export function packKx(bbox: readonly number[]): number {
  const [, s, , n] = bbox;
  return 111_320.0 * Math.cos(((s + n) / 2) * DEG);
}

export async function parsePack(doc: PackDoc): Promise<RegionPack> {
  if (doc.schema !== SCHEMA) throw new Error(`unsupported pack schema ${String(doc.schema)}`);
  const arrayNames = Object.keys(doc.arrays);
  const graphNames = Object.keys(doc.graph);
  const [arrs, garrs, vectors] = await Promise.all([
    Promise.all(arrayNames.map((name) => decodeArray(doc.arrays[name]))),
    Promise.all(graphNames.map((name) => decodeArray(doc.graph[name]))),
    decodeVectors(doc),
  ]);
  const arrays: Record<string, IntArray> = {};
  arrayNames.forEach((name, i) => (arrays[name] = arrs[i]));
  const ga: Record<string, IntArray> = {};
  graphNames.forEach((name, i) => (ga[name] = garrs[i]));

  const width = Number(doc.width);
  const height = Number(doc.height);
  if (!(width > 0 && height > 0 && Number.isInteger(width) && Number.isInteger(height))) {
    throw new Error(`invalid grid dimensions ${String(doc.width)}x${String(doc.height)}`);
  }
  const nCells = width * height;
  for (const reqName of ["rem", "spill", "isok", "slope", "water"]) {
    if (!arrays[reqName] || arrays[reqName].length !== nCells) {
      throw new Error(`array ${reqName} missing or length != ${nCells}`);
    }
  }
  const nNodes = ga.lon_e6.length;
  if (ga.lat_e6.length !== nNodes) throw new Error("graph lon_e6 / lat_e6 length mismatch");
  const lon = new Float64Array(nNodes);
  const lat = new Float64Array(nNodes);
  for (let i = 0; i < nNodes; i++) {
    lon[i] = ga.lon_e6[i] / 1e6;
    lat[i] = ga.lat_e6[i] / 1e6;
  }
  const u = asType(ga.u, Uint32Array);
  const v = asType(ga.v, Uint32Array);
  const nEdges = u.length;
  const speedKmh = asType(ga.speed_kmh, Uint8Array);
  const bridge = asType(ga.bridge, Uint8Array);
  const oneway = ga.oneway ? asType(ga.oneway, Uint8Array) : new Uint8Array(nEdges);
  const sampleOff = asType(ga.sample_off, Uint32Array);
  const samples = asType(ga.samples, Uint32Array);
  if (
    v.length !== nEdges ||
    ga.length_dm.length !== nEdges ||
    speedKmh.length !== nEdges ||
    bridge.length !== nEdges ||
    oneway.length !== nEdges
  ) {
    throw new Error("graph edge array length mismatch");
  }
  if (
    sampleOff.length !== nEdges + 1 ||
    sampleOff[0] !== 0 ||
    sampleOff[nEdges] !== samples.length
  ) {
    throw new Error("graph sample_off CSR bounds mismatch");
  }
  const lengthM = new Float64Array(nEdges);
  for (let e = 0; e < nEdges; e++) {
    if (u[e] >= nNodes || v[e] >= nNodes) throw new Error("graph edge endpoint out of bounds");
    if (ga.length_dm[e] <= 0 || speedKmh[e] <= 0) {
      throw new Error("graph edges must have positive length and speed");
    }
    if (sampleOff[e] > sampleOff[e + 1]) throw new Error("graph sample_off must be non-decreasing");
    lengthM[e] = ga.length_dm[e] / 10.0;
  }
  for (let k = 0; k < samples.length; k++) {
    if (samples[k] >= nCells) throw new Error("graph sample cell index out of bounds");
  }
  const { adjOff, adj } = buildAdjacency(nNodes, u, v, oneway);
  const graph: Graph = {
    nNodes,
    nEdges,
    lon,
    lat,
    u,
    v,
    lengthM,
    speedKmh,
    bridge,
    oneway,
    sampleOff,
    samples,
    adjOff,
    adj,
  };
  const { arrays: _a, graph: _g, vectors: _v, ...meta } = doc;
  return {
    id: doc.id,
    name: doc.name,
    meta,
    arrays,
    graph,
    vectors,
    width: Number(doc.width),
    height: Number(doc.height),
    cellM: Number(doc.cell_m),
    bbox: [...doc.bbox],
    kx: packKx(doc.bbox),
    ky: KY,
  };
}

async function decodeVectors(doc: PackDoc): Promise<PackVectors> {
  const vec = doc.vectors ?? {};
  const [roads, rivers, dykes] = await Promise.all([
    decodePolylines(vec.roads?.edge_coord_off, vec.roads?.edge_coords_e6),
    decodePolylines(vec.rivers?.off, vec.rivers?.coords_e6),
    decodePolylines(vec.dykes?.off, vec.dykes?.coords_e6),
  ]);
  return { roads, rivers, dykes };
}

/** Grid cell index of a lon/lat (or null when outside the pack). */
export function cellOf(pack: RegionPack, lon: number, lat: number): number | null {
  const [w, , , n] = pack.bbox;
  const col = Math.floor(((lon - w) * pack.kx) / pack.cellM);
  const row = Math.floor(((n - lat) * pack.ky) / pack.cellM);
  if (col >= 0 && col < pack.width && row >= 0 && row < pack.height) return row * pack.width + col;
  return null;
}

// ---------------------------------------------------------------- offline loading

export type PackSource = "network" | "cache";

export interface LoadedPack {
  pack: RegionPack;
  bytes: number;
  source: PackSource;
}

const DB_NAME = "flood-engine-packs";
const STORE = "packs";

let dbPromise: Promise<IDBDatabase | null> | null = null;

function openDb(): Promise<IDBDatabase | null> {
  if (typeof indexedDB === "undefined") return Promise.resolve(null);
  if (dbPromise) return dbPromise;
  dbPromise = new Promise((resolve) => {
    try {
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => {
        if (!req.result.objectStoreNames.contains(STORE)) req.result.createObjectStore(STORE);
      };
      req.onsuccess = () => {
        const db = req.result;
        db.onversionchange = () => {
          db.close();
          dbPromise = null;
        };
        db.onclose = () => {
          dbPromise = null;
        };
        resolve(db);
      };
      req.onerror = () => {
        dbPromise = null;
        resolve(null);
      };
    } catch {
      dbPromise = null;
      resolve(null);
    }
  });
  return dbPromise;
}

interface CachedText {
  text: string;
  bytes: number;
  saved: string;
}

async function idbGet(key: string): Promise<CachedText | null> {
  const db = await openDb();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const req = db.transaction(STORE, "readonly").objectStore(STORE).get(key);
      req.onsuccess = () => resolve((req.result as CachedText | undefined) ?? null);
      req.onerror = () => resolve(null);
    } catch {
      dbPromise = null;
      resolve(null);
    }
  });
}

async function idbPut(key: string, value: CachedText): Promise<void> {
  const db = await openDb();
  if (!db) return;
  await new Promise<void>((resolve) => {
    try {
      const tx = db.transaction(STORE, "readwrite");
      tx.objectStore(STORE).put(value, key);
      tx.oncomplete = () => resolve();
      tx.onerror = () => resolve();
      tx.onabort = () => resolve();
    } catch {
      dbPromise = null;
      resolve();
    }
  });
}

/** First bytes of a Git LFS pointer file (a signature, not a request). */
const LFS_POINTER_PREFIX = "version https://git-lfs"; // ledger-ignore

/** Fetch a static file (served offline by the Service Worker), falling back to IndexedDB. */
async function fetchText(
  url: string,
  key: string,
): Promise<{ text: string; bytes: number; source: PackSource }> {
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
    const buf = await res.arrayBuffer();
    const text = new TextDecoder().decode(buf);
    if (text.startsWith(LFS_POINTER_PREFIX)) {
      throw new Error(`${url} is a Git LFS pointer; run \`git lfs pull\``);
    }
    void idbPut(key, { text, bytes: buf.byteLength, saved: new Date().toISOString() });
    return { text, bytes: buf.byteLength, source: "network" };
  } catch (err) {
    const cached = await idbGet(key);
    if (cached) return { text: cached.text, bytes: cached.bytes, source: "cache" };
    throw err;
  }
}

/** Packs live next to the app: `<base>/packs`, so hosting under a subpath (e.g. GitHub Pages) works. */
const APP_BASE = (import.meta as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? "/";
export const PACK_BASE = `${APP_BASE.replace(/\/$/, "")}/packs`;

export async function listPacks(base = PACK_BASE): Promise<PackIndexEntry[]> {
  const { text } = await fetchText(`${base}/index.json`, "index");
  return (JSON.parse(text) as { packs: PackIndexEntry[] }).packs;
}

export async function loadRegionPack(id: string, base = PACK_BASE): Promise<LoadedPack> {
  const { text, bytes, source } = await fetchText(`${base}/${id}.json`, `pack:${id}`);
  const doc = JSON.parse(text) as PackDoc;
  return { pack: await parsePack(doc), bytes, source };
}
