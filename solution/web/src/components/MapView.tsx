import { Maximize2, Minus, Plus } from "lucide-react";
import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  type ComponentType,
  type ReactNode,
} from "react";
import {
  BLOCKED,
  CAUTION,
  CLEAR,
  cellOf,
  type FloodField,
  type LonLat,
  type RegionPack,
  type RouteComparison,
  type RouteResult,
  type Zone,
} from "@/sdk";
import {
  fitView,
  niceLength,
  packExtent,
  pinchView,
  projectLines,
  toLonLat,
  toWorld,
  zoomAt,
  type ScreenPoint,
  type View,
  type WorldLines,
} from "@/lib/geo";
import { num } from "@/lib/format";
import {
  CASING_PX,
  MAP,
  ROUTE_STYLES,
  paintLayer,
  type LayerId,
  type LineStyle,
} from "@/lib/overlay";
import type { PickMode } from "./ControlPanel";

interface Props {
  pack: RegionPack;
  field: FloodField | null;
  layer: LayerId;
  showPois: boolean;
  comparison: RouteComparison | null;
  start: LonLat | null;
  goal: LonLat | null;
  pickMode: PickMode;
  onPick: (mode: Exclude<PickMode, null>, at: LonLat) => void;
  children?: ReactNode;
}

interface Geometry {
  roads: WorldLines | null;
  rivers: WorldLines | null;
  dykes: WorldLines | null;
}

interface Paths {
  roads: Path2D;
  bridges: Path2D;
  rivers: Path2D;
  dykes: Path2D;
}

/** Continuous runs of route edges in world coordinates (interleaved x, y), plus their path. */
interface Stroke {
  path: Path2D;
  lines: number[][];
}

interface RouteStrokes {
  naive: Stroke | null;
  naiveCaution: Stroke | null;
  naiveBlocked: Stroke | null;
  aware: Stroke | null;
  awareClear: Stroke | null;
  awareCaution: Stroke | null;
  awareBlocked: Stroke | null;
}

interface Grid {
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  image: ImageData;
}

const FONT = `"Manrope Variable", ui-sans-serif, system-ui, sans-serif`;

const POI_COLORS: Record<string, string> = {
  hospital: "#c51b7d",
  clinic: "#de77ae",
  fire_station: "#d94801",
  police: "#2171b5",
  school: "#a6761d",
  townhall: "#525252",
  fuel: "#737373",
};

/** Screen-px spacing of the ✕ marks along BLOCKED runs. */
const CROSS_SPACING = 56;

function addLine(path: Path2D, lines: WorldLines, i: number): void {
  const a = lines.off[i];
  const b = lines.off[i + 1];
  if (b - a < 2) return;
  path.moveTo(lines.xy[2 * a], lines.xy[2 * a + 1]);
  for (let k = a + 1; k < b; k++) path.lineTo(lines.xy[2 * k], lines.xy[2 * k + 1]);
}

function linesPath(lines: WorldLines | null, filter?: (i: number) => boolean): Path2D {
  const path = new Path2D();
  if (!lines) return path;
  const count = lines.off.length - 1;
  for (let i = 0; i < count; i++) if (!filter || filter(i)) addLine(path, lines, i);
  return path;
}

function edgeCoords(pack: RegionPack, roads: WorldLines | null, e: number): ArrayLike<number> {
  if (roads && roads.off[e + 1] - roads.off[e] >= 2) {
    return roads.xy.subarray(2 * roads.off[e], 2 * roads.off[e + 1]);
  }
  const g = pack.graph;
  return [
    ...toWorld(pack, g.lon[g.u[e]], g.lat[g.u[e]]),
    ...toWorld(pack, g.lon[g.v[e]], g.lat[g.v[e]]),
  ];
}

/**
 * Consecutive route edges whose zone passes `keep`, joined into continuous polylines (each edge
 * oriented from its start node) so dash patterns run along the route instead of restarting per edge.
 */
function routeStroke(
  pack: RegionPack,
  roads: WorldLines | null,
  r: RouteResult | undefined,
  keep: (z: Zone) => boolean = () => true,
): Stroke | null {
  if (!r || r.status !== "OK" || !r.edges.length) return null;
  const g = pack.graph;
  const lines: number[][] = [];
  let cur: number[] | null = null;
  r.edges.forEach((e, k) => {
    if (!keep(r.zones[k])) {
      cur = null;
      return;
    }
    const xy = edgeCoords(pack, roads, e);
    const m = xy.length / 2;
    const from = r.nodes[k];
    let reverse = false;
    if (from !== undefined) {
      const [sx, sy] = toWorld(pack, g.lon[from], g.lat[from]);
      const dFirst = (xy[0] - sx) ** 2 + (xy[1] - sy) ** 2;
      const dLast = (xy[2 * m - 2] - sx) ** 2 + (xy[2 * m - 1] - sy) ** 2;
      reverse = dLast < dFirst;
    }
    if (!cur) {
      cur = [];
      lines.push(cur);
    }
    for (let i = 0; i < m; i++) {
      const j = reverse ? m - 1 - i : i;
      if (i === 0 && cur.length) continue; // shared node with the previous edge
      cur.push(xy[2 * j], xy[2 * j + 1]);
    }
  });
  if (!lines.length) return null;
  const path = new Path2D();
  for (const line of lines) {
    path.moveTo(line[0], line[1]);
    for (let i = 2; i < line.length; i += 2) path.lineTo(line[i], line[i + 1]);
  }
  return { path, lines };
}

/** Diagonal hatch tile (opaque stripes on transparent), used as a mask. */
function hatchPattern(
  ctx: CanvasRenderingContext2D,
  dpr: number,
  period: number,
  width: number,
): CanvasPattern | null {
  const size = Math.max(2, Math.round(period * dpr));
  const tile = document.createElement("canvas");
  tile.width = size;
  tile.height = size;
  const t = tile.getContext("2d");
  if (!t) return null;
  t.strokeStyle = "#000";
  t.lineWidth = width * dpr;
  t.beginPath();
  for (const o of [-size, 0, size]) {
    t.moveTo(o, size);
    t.lineTo(o + size, 0);
  }
  t.stroke();
  return ctx.createPattern(tile, "repeat");
}

export function MapView({
  pack,
  field,
  layer,
  showPois,
  comparison,
  start,
  goal,
  pickMode,
  onPick,
  children,
}: Props) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const hoverRef = useRef<HTMLDivElement>(null);
  const scaleRef = useRef<HTMLDivElement>(null);
  const overlayRef = useRef<{ solid: Grid; band: Grid } | null>(null);
  const scratchRef = useRef<{
    canvas: HTMLCanvasElement;
    ctx: CanvasRenderingContext2D;
    band: CanvasPattern | null;
    dense: CanvasPattern | null;
  } | null>(null);
  const viewRef = useRef<View | null>(null);
  const sizeRef = useRef({ w: 0, h: 0, dpr: 1 });
  const pathsRef = useRef<Paths | null>(null);
  const routeRef = useRef<RouteStrokes | null>(null);
  const frameRef = useRef(0);
  const props = useRef({ pack, field, layer, showPois, start, goal, pickMode, onPick });
  useLayoutEffect(() => {
    props.current = { pack, field, layer, showPois, start, goal, pickMode, onPick };
  });

  const geometry = useMemo<Geometry>(
    () => ({
      roads: projectLines(pack, pack.vectors.roads),
      rivers: projectLines(pack, pack.vectors.rivers),
      dykes: projectLines(pack, pack.vectors.dykes),
    }),
    [pack],
  );

  const draw = useCallback(() => {
    frameRef.current = 0;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    const view = viewRef.current;
    if (!canvas || !ctx || !view) return;
    const { pack: pk, field: f, layer: ly, showPois: pois, start: s, goal: g } = props.current;
    const { w, h, dpr } = sizeRef.current;
    const k = view.scale;
    const ext = packExtent(pk);
    const world = (c: CanvasRenderingContext2D) =>
      c.setTransform(dpr * k, 0, 0, dpr * k, -view.x0 * k * dpr, -view.y0 * k * dpr);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = MAP.outside;
    ctx.fillRect(0, 0, w, h);

    // World space: land, water (P90 band and UNCERTAIN forecasts hatched), base vectors.
    world(ctx);
    ctx.fillStyle = MAP.land;
    ctx.fillRect(0, 0, ext.width, ext.height);
    const overlay = overlayRef.current;
    if (overlay) {
      let scratch = scratchRef.current;
      if (
        !scratch ||
        scratch.canvas.width !== canvas.width ||
        scratch.canvas.height !== canvas.height
      ) {
        const c = document.createElement("canvas");
        c.width = canvas.width;
        c.height = canvas.height;
        const cx = c.getContext("2d");
        scratch = cx
          ? {
              canvas: c,
              ctx: cx,
              band: hatchPattern(cx, dpr, 7, 2.6),
              dense: hatchPattern(cx, dpr, 5, 2.6),
            }
          : null;
        scratchRef.current = scratch;
      }
      const hatched = (src: HTMLCanvasElement, pattern: CanvasPattern | null) => {
        if (!scratch || !pattern) {
          ctx.drawImage(src, 0, 0, ext.width, ext.height);
          return;
        }
        const sc = scratch.ctx;
        const { width: W, height: H } = scratch.canvas;
        sc.globalCompositeOperation = "source-over";
        sc.setTransform(1, 0, 0, 1, 0, 0);
        sc.clearRect(0, 0, W, H);
        sc.imageSmoothingEnabled = false;
        world(sc);
        sc.drawImage(src, 0, 0, ext.width, ext.height);
        sc.setTransform(1, 0, 0, 1, 0, 0);
        sc.globalCompositeOperation = "destination-in";
        sc.fillStyle = pattern;
        sc.fillRect(0, 0, W, H);
        sc.globalCompositeOperation = "source-over";
        ctx.save();
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.drawImage(scratch.canvas, 0, 0);
        ctx.restore();
      };
      ctx.imageSmoothingEnabled = false;
      if (ly === "forecast" && f?.status === "UNCERTAIN") {
        hatched(overlay.solid.canvas, scratch?.dense ?? null);
      } else {
        ctx.drawImage(overlay.solid.canvas, 0, 0, ext.width, ext.height);
      }
      if (ly === "forecast") hatched(overlay.band.canvas, scratch?.band ?? null);
    }
    const paths = pathsRef.current;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.setLineDash([]);
    if (paths) {
      ctx.strokeStyle = MAP.river;
      ctx.lineWidth = 1.6 / k;
      ctx.stroke(paths.rivers);
      ctx.strokeStyle = MAP.dyke;
      ctx.lineWidth = 2.2 / k;
      ctx.stroke(paths.dykes);
      ctx.strokeStyle = MAP.road;
      ctx.lineWidth = Math.max(0.8, Math.min(2, k * 8)) / k;
      ctx.stroke(paths.roads);
      ctx.strokeStyle = MAP.bridge;
      ctx.lineWidth = 3.5 / k;
      ctx.stroke(paths.bridges);
    }

    // Routes: white casing, then the zone style (CLEAR solid black, CAUTION long dashes,
    // BLOCKED short dashes + ✕, baseline dotted grey).
    const casing = (st: Stroke | null, style: LineStyle) => {
      if (!st) return;
      ctx.setLineDash([]);
      ctx.lineCap = "round";
      ctx.strokeStyle = MAP.casing;
      ctx.lineWidth = (style.width + 2 * CASING_PX) / k;
      ctx.stroke(st.path);
    };
    const line = (st: Stroke | null, style: LineStyle) => {
      if (!st) return;
      ctx.lineCap = style.cap;
      ctx.setLineDash(style.dash.map((d) => d / k));
      ctx.strokeStyle = style.color;
      ctx.lineWidth = style.width / k;
      ctx.stroke(st.path);
      ctx.setLineDash([]);
      ctx.lineCap = "round";
    };
    const rt = routeRef.current;
    if (rt) {
      casing(rt.naive, ROUTE_STYLES.baseline);
      line(rt.naive, ROUTE_STYLES.baseline);
      casing(rt.naiveCaution, ROUTE_STYLES.caution);
      line(rt.naiveCaution, ROUTE_STYLES.caution);
      casing(rt.naiveBlocked, ROUTE_STYLES.blocked);
      line(rt.naiveBlocked, ROUTE_STYLES.blocked);
      casing(rt.aware, ROUTE_STYLES.clear);
      line(rt.awareClear, ROUTE_STYLES.clear);
      line(rt.awareCaution, ROUTE_STYLES.caution);
      line(rt.awareBlocked, ROUTE_STYLES.blocked);
    }

    // Screen space.
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const scr = (lon: number, lat: number): [number, number] => {
      const [x, y] = toWorld(pk, lon, lat);
      return [(x - view.x0) * k, (y - view.y0) * k];
    };
    const cross = (x: number, y: number) => {
      if (x < -8 || y < -8 || x > w + 8 || y > h + 8) return;
      ctx.fillStyle = MAP.casing;
      ctx.beginPath();
      ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = ROUTE_STYLES.blocked.color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x - 3.5, y - 3.5);
      ctx.lineTo(x + 3.5, y + 3.5);
      ctx.moveTo(x + 3.5, y - 3.5);
      ctx.lineTo(x - 3.5, y + 3.5);
      ctx.stroke();
    };
    for (const st of [rt?.naiveBlocked, rt?.awareBlocked]) {
      for (const wl of st?.lines ?? []) {
        const pts: [number, number][] = [];
        for (let i = 0; i < wl.length; i += 2) {
          pts.push([(wl[i] - view.x0) * k, (wl[i + 1] - view.y0) * k]);
        }
        let total = 0;
        for (let i = 1; i < pts.length; i++) {
          total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
        }
        const count = Math.max(1, Math.floor(total / CROSS_SPACING));
        const step = total / count;
        let target = step / 2;
        let walked = 0;
        for (let i = 1; i < pts.length && target <= total; i++) {
          const [x0, y0] = pts[i - 1];
          const [x1, y1] = pts[i];
          const seg = Math.hypot(x1 - x0, y1 - y0);
          while (seg > 0 && target <= walked + seg) {
            const t = (target - walked) / seg;
            cross(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t);
            target += step;
          }
          walked += seg;
        }
        if (pts.length === 1 || total === 0) cross(pts[0][0], pts[0][1]);
      }
    }
    if (pois && pk.meta.pois) {
      ctx.strokeStyle = MAP.casing;
      ctx.lineWidth = 1;
      for (const p of pk.meta.pois) {
        const [x, y] = scr(p.lon, p.lat);
        if (x < -5 || y < -5 || x > w + 5 || y > h + 5) continue;
        ctx.fillStyle = POI_COLORS[p.kind] ?? MAP.ink;
        ctx.beginPath();
        ctx.arc(x, y, 3, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }
    }
    const label = (text: string, x: number, y: number) => {
      ctx.lineJoin = "round";
      ctx.strokeStyle = MAP.casing;
      ctx.lineWidth = 3.5;
      ctx.strokeText(text, x, y);
      ctx.fillStyle = MAP.ink;
      ctx.fillText(text, x, y);
    };
    const gauge = pk.meta.gauge;
    if (typeof gauge.lon === "number" && typeof gauge.lat === "number") {
      const [x, y] = scr(gauge.lon, gauge.lat);
      ctx.fillStyle = MAP.ink;
      ctx.strokeStyle = MAP.casing;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x, y - 8);
      ctx.lineTo(x + 6, y + 4);
      ctx.lineTo(x - 6, y + 4);
      ctx.closePath();
      ctx.stroke();
      ctx.fill();
      ctx.font = `600 12px ${FONT}`;
      label(`wodowskaz ${gauge.station ?? ""}`, x + 10, y + 4);
    }
    const marker = (p: LonLat, text: string, fill: string, ink: string) => {
      const [x, y] = scr(p[0], p[1]);
      ctx.fillStyle = fill;
      ctx.strokeStyle = ink;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(x, y, 9, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = ink;
      ctx.font = `700 11px ${FONT}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, x, y + 0.5);
      ctx.textAlign = "start";
      ctx.textBaseline = "alphabetic";
    };
    if (s) marker(s, "S", MAP.casing, MAP.ink);
    if (g) marker(g, "C", MAP.ink, MAP.casing);

    // Scale bar.
    const len = niceLength(110 / k);
    const px = len * k;
    const bar = () => {
      ctx.beginPath();
      ctx.moveTo(14, h - 16);
      ctx.lineTo(14 + px, h - 16);
      ctx.moveTo(14, h - 21);
      ctx.lineTo(14, h - 11);
      ctx.moveTo(14 + px, h - 21);
      ctx.lineTo(14 + px, h - 11);
      ctx.stroke();
    };
    ctx.lineCap = "round";
    ctx.strokeStyle = MAP.casing;
    ctx.lineWidth = 4;
    bar();
    ctx.strokeStyle = MAP.ink;
    ctx.lineWidth = 2;
    bar();
    if (scaleRef.current)
      scaleRef.current.textContent = len >= 1000 ? `${num(len / 1000, 0)} km` : `${num(len, 0)} m`;
  }, []);

  const requestDraw = useCallback(() => {
    if (!frameRef.current) frameRef.current = requestAnimationFrame(draw);
  }, [draw]);

  const fit = useCallback(() => {
    const { w, h } = sizeRef.current;
    if (w > 0 && h > 0) viewRef.current = fitView(packExtent(props.current.pack), w, h);
    requestDraw();
  }, [requestDraw]);

  // Static vector paths + overlay buffer per pack; fit the view.
  useEffect(() => {
    if (typeof Path2D !== "undefined") {
      const bridge = pack.graph.bridge;
      pathsRef.current = {
        roads: linesPath(geometry.roads, (i) => !bridge[i]),
        bridges: linesPath(geometry.roads, (i) => bridge[i] === 1),
        rivers: linesPath(geometry.rivers),
        dykes: linesPath(geometry.dykes),
      };
    }
    const grid = (): Grid | null => {
      const canvas = document.createElement("canvas");
      canvas.width = pack.width;
      canvas.height = pack.height;
      const ctx = canvas.getContext("2d");
      return ctx ? { canvas, ctx, image: ctx.createImageData(pack.width, pack.height) } : null;
    };
    const solid = grid();
    const band = grid();
    overlayRef.current = solid && band ? { solid, band } : null;
    viewRef.current = null;
    fit();
  }, [pack, geometry, fit]);

  // Forecast / reference overlay at grid resolution.
  useEffect(() => {
    const ov = overlayRef.current;
    if (!ov) return;
    paintLayer(ov.solid.image.data, layer, pack, field, ov.band.image.data);
    ov.solid.ctx.putImageData(ov.solid.image, 0, 0);
    ov.band.ctx.putImageData(ov.band.image, 0, 0);
    requestDraw();
  }, [pack, field, layer, requestDraw]);

  // Route geometry.
  useEffect(() => {
    if (typeof Path2D === "undefined") return;
    const roads = geometry.roads;
    const n = comparison?.naive;
    const a = comparison?.aware;
    routeRef.current = {
      naive: routeStroke(pack, roads, n),
      naiveCaution: routeStroke(pack, roads, n, (z) => z === CAUTION),
      naiveBlocked: routeStroke(pack, roads, n, (z) => z === BLOCKED),
      aware: routeStroke(pack, roads, a),
      awareClear: routeStroke(pack, roads, a, (z) => z === CLEAR),
      awareCaution: routeStroke(pack, roads, a, (z) => z === CAUTION),
      awareBlocked: routeStroke(pack, roads, a, (z) => z === BLOCKED),
    };
    requestDraw();
  }, [pack, geometry, comparison, requestDraw]);

  // Canvas text uses Manrope; repaint once the bundled font is ready.
  useEffect(() => {
    if (!("fonts" in document)) return;
    let live = true;
    void document.fonts.ready.then(() => live && requestDraw());
    return () => {
      live = false;
    };
  }, [requestDraw]);

  useEffect(() => requestDraw(), [start, goal, showPois, requestDraw]);

  // Size + DPR.
  useEffect(() => {
    const wrap = wrapRef.current;
    const canvas = canvasRef.current;
    if (!wrap || !canvas) return;
    const resize = () => {
      const r = wrap.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      sizeRef.current = { w: r.width, h: r.height, dpr };
      canvas.width = Math.max(1, Math.round(r.width * dpr));
      canvas.height = Math.max(1, Math.round(r.height * dpr));
      if (!viewRef.current) fit();
      else requestDraw();
    };
    resize();
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(resize);
    ro.observe(wrap);
    return () => ro.disconnect();
  }, [fit, requestDraw]);

  // Wheel zoom (non-passive so the page does not scroll).
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const v = viewRef.current;
      if (!v) return;
      const r = canvas.getBoundingClientRect();
      viewRef.current = zoomAt(
        v,
        Math.exp(-e.deltaY * 0.0015),
        e.clientX - r.left,
        e.clientY - r.top,
      );
      requestDraw();
    };
    canvas.addEventListener("wheel", onWheel, { passive: false });
    return () => canvas.removeEventListener("wheel", onWheel);
  }, [requestDraw]);

  useEffect(
    () => () => {
      cancelAnimationFrame(frameRef.current);
      frameRef.current = 0;
    },
    [],
  );

  // Active pointers (mouse or fingers) in client px; two fingers pinch-zoom, one pans or picks.
  const pointers = useRef(new Map<number, ScreenPoint>());
  const gesture = useRef({ moved: 0, multi: false });

  const hover = (sx: number, sy: number) => {
    const v = viewRef.current;
    const el = hoverRef.current;
    if (!v || !el) return;
    const { pack: pk, field: f } = props.current;
    const [lon, lat] = toLonLat(pk, v.x0 + sx / v.scale, v.y0 + sy / v.scale);
    const cell = cellOf(pk, lon, lat);
    let text = `${lat.toFixed(5)}°N ${lon.toFixed(5)}°E`;
    if (cell !== null && f) {
      text += ` • P50 ${num(f.depthP50[cell], 2)} m • P90 ${num(f.depthP90[cell], 2)} m • p ${num(f.probFlood[cell], 2)}`;
    }
    el.textContent = text;
  };

  const zoomBy = (factor: number) => {
    const v = viewRef.current;
    if (!v) return;
    const { w, h } = sizeRef.current;
    viewRef.current = zoomAt(v, factor, w / 2, h / 2);
    requestDraw();
  };

  return (
    <div
      ref={wrapRef}
      className="relative h-full min-h-0 w-full overflow-hidden"
      style={{ background: MAP.outside }}
    >
      <canvas
        ref={canvasRef}
        aria-label="Mapa paczki regionu"
        className={`absolute inset-0 h-full w-full touch-none ${pickMode ? "cursor-crosshair" : "cursor-grab"}`}
        onPointerDown={(e) => {
          if (e.button !== 0) return;
          e.currentTarget.setPointerCapture(e.pointerId);
          const pts = pointers.current;
          if (pts.size === 0) gesture.current = { moved: 0, multi: false };
          pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
          if (pts.size > 1) gesture.current.multi = true;
        }}
        onPointerMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          hover(e.clientX - r.left, e.clientY - r.top);
          const pts = pointers.current;
          const last = pts.get(e.pointerId);
          const v = viewRef.current;
          if (!last || !v) return;
          const next = { x: e.clientX, y: e.clientY };
          gesture.current.moved += Math.abs(next.x - last.x) + Math.abs(next.y - last.y);
          const [a, b] = [...pts.keys()];
          if (a !== undefined && b !== undefined) {
            // Pinch: only the first two fingers steer; extra fingers are tracked but ignored.
            const pa = pts.get(a);
            const pb = pts.get(b);
            pts.set(e.pointerId, next);
            const na = pts.get(a);
            const nb = pts.get(b);
            if (e.pointerId !== a && e.pointerId !== b) return;
            if (!pa || !pb || !na || !nb) return;
            const local = (p: ScreenPoint) => ({ x: p.x - r.left, y: p.y - r.top });
            viewRef.current = pinchView(v, [local(pa), local(pb)], [local(na), local(nb)]);
          } else {
            pts.set(e.pointerId, next);
            viewRef.current = {
              ...v,
              x0: v.x0 - (next.x - last.x) / v.scale,
              y0: v.y0 - (next.y - last.y) / v.scale,
            };
          }
          requestDraw();
        }}
        onPointerUp={(e) => {
          const pts = pointers.current;
          if (!pts.delete(e.pointerId)) return;
          // A tap picks only if it was a single, still finger or click from start to end.
          const g = gesture.current;
          if (pts.size > 0 || g.multi) return;
          const v = viewRef.current;
          const mode = props.current.pickMode;
          if (!v || g.moved > 5 || !mode) return;
          const r = e.currentTarget.getBoundingClientRect();
          const at = toLonLat(
            props.current.pack,
            v.x0 + (e.clientX - r.left) / v.scale,
            v.y0 + (e.clientY - r.top) / v.scale,
          );
          props.current.onPick(mode, at);
        }}
        onPointerLeave={() => {
          if (hoverRef.current) hoverRef.current.textContent = "";
        }}
        onPointerCancel={(e) => {
          if (pointers.current.delete(e.pointerId)) gesture.current.multi = true;
        }}
      />
      <div className="pointer-events-none absolute inset-0">{children}</div>
      <div className="absolute top-3 right-3 flex flex-col gap-2">
        <MapButton icon={Plus} label="Przybliż" onClick={() => zoomBy(1.5)} />
        <MapButton icon={Minus} label="Oddal" onClick={() => zoomBy(1 / 1.5)} />
        <MapButton icon={Maximize2} label="Dopasuj do paczki" onClick={() => fit()} />
      </div>
      <div
        className="pointer-events-none absolute bottom-[25px] left-[12px] rounded-sm bg-surface px-1 text-xs text-ink tabular-nums empty:hidden"
        ref={scaleRef}
      />
      <div
        ref={hoverRef}
        className="pointer-events-none absolute right-3 bottom-3 rounded-control border border-line bg-surface px-3 py-1 text-xs text-ink tabular-nums empty:hidden"
      />
    </div>
  );
}

function MapButton({
  icon: Icon,
  label,
  onClick,
}: {
  icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={onClick}
      className="grid size-10 place-items-center rounded-control border border-control-border bg-surface text-ink transition-colors duration-150 hover:bg-page"
    >
      <Icon className="size-4" aria-hidden />
    </button>
  );
}
