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
  cellOf,
  type FloodField,
  type LonLat,
  type RegionPack,
  type RouteComparison,
} from "@/sdk";
import {
  fitView,
  niceLength,
  packExtent,
  projectLines,
  toLonLat,
  toWorld,
  zoomAt,
  type View,
  type WorldLines,
} from "@/lib/geo";
import { num } from "@/lib/format";
import { paintLayer, type LayerId } from "@/lib/overlay";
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

interface RoutePaths {
  naive: Path2D | null;
  naiveBlocked: Path2D | null;
  naiveCaution: Path2D | null;
  aware: Path2D | null;
  awareCaution: Path2D | null;
}

const POI_COLORS: Record<string, string> = {
  hospital: "#f472b6",
  clinic: "#f9a8d4",
  fire_station: "#fb923c",
  police: "#93c5fd",
  school: "#fde68a",
  townhall: "#cbd5e1",
  fuel: "#a3a3a3",
};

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

function edgePath(
  pack: RegionPack,
  roads: WorldLines | null,
  edges: number[],
  keep?: (k: number) => boolean,
): Path2D | null {
  if (!edges.length) return null;
  const path = new Path2D();
  let any = false;
  edges.forEach((e, k) => {
    if (keep && !keep(k)) return;
    any = true;
    if (roads && roads.off[e + 1] - roads.off[e] >= 2) {
      addLine(path, roads, e);
    } else {
      const g = pack.graph;
      const [x1, y1] = toWorld(pack, g.lon[g.u[e]], g.lat[g.u[e]]);
      const [x2, y2] = toWorld(pack, g.lon[g.v[e]], g.lat[g.v[e]]);
      path.moveTo(x1, y1);
      path.lineTo(x2, y2);
    }
  });
  return any ? path : null;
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
  const overlayRef = useRef<{
    canvas: HTMLCanvasElement;
    ctx: CanvasRenderingContext2D;
    image: ImageData;
  } | null>(null);
  const viewRef = useRef<View | null>(null);
  const sizeRef = useRef({ w: 0, h: 0, dpr: 1 });
  const pathsRef = useRef<Paths | null>(null);
  const routePathsRef = useRef<RoutePaths | null>(null);
  const frameRef = useRef(0);
  const props = useRef({ pack, field, showPois, start, goal, pickMode, onPick });
  useLayoutEffect(() => {
    props.current = { pack, field, showPois, start, goal, pickMode, onPick };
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
    const { pack: pk, showPois: pois, start: s, goal: g } = props.current;
    const { w, h, dpr } = sizeRef.current;
    const k = view.scale;
    const ext = packExtent(pk);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = "#070a0e";
    ctx.fillRect(0, 0, w, h);

    // World space.
    ctx.setTransform(dpr * k, 0, 0, dpr * k, -view.x0 * k * dpr, -view.y0 * k * dpr);
    ctx.fillStyle = "#0e141b";
    ctx.fillRect(0, 0, ext.width, ext.height);
    const overlay = overlayRef.current;
    if (overlay) {
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(overlay.canvas, 0, 0, ext.width, ext.height);
    }
    const paths = pathsRef.current;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    if (paths) {
      ctx.strokeStyle = "rgba(56,189,248,0.75)";
      ctx.lineWidth = 1.6 / k;
      ctx.stroke(paths.rivers);
      ctx.strokeStyle = "rgba(161,98,7,0.95)";
      ctx.lineWidth = 2.2 / k;
      ctx.setLineDash([5 / k, 3 / k]);
      ctx.stroke(paths.dykes);
      ctx.setLineDash([]);
      ctx.strokeStyle = "rgba(148,163,184,0.55)";
      ctx.lineWidth = Math.max(0.8, Math.min(2, k * 8)) / k;
      ctx.stroke(paths.roads);
      ctx.strokeStyle = "rgba(216,180,254,0.95)";
      ctx.lineWidth = 3 / k;
      ctx.stroke(paths.bridges);
    }
    const rp = routePathsRef.current;
    if (rp) {
      if (rp.naiveCaution) {
        ctx.strokeStyle = "rgba(245,158,11,0.45)";
        ctx.lineWidth = 9 / k;
        ctx.stroke(rp.naiveCaution);
      }
      if (rp.naiveBlocked) {
        ctx.strokeStyle = "rgba(239,68,68,0.5)";
        ctx.lineWidth = 10 / k;
        ctx.stroke(rp.naiveBlocked);
      }
      if (rp.naive) {
        ctx.strokeStyle = "#f87171";
        ctx.lineWidth = 3 / k;
        ctx.setLineDash([9 / k, 6 / k]);
        ctx.stroke(rp.naive);
        ctx.setLineDash([]);
      }
      if (rp.awareCaution) {
        ctx.strokeStyle = "rgba(245,158,11,0.55)";
        ctx.lineWidth = 8 / k;
        ctx.stroke(rp.awareCaution);
      }
      if (rp.aware) {
        ctx.strokeStyle = "#020617";
        ctx.lineWidth = 6 / k;
        ctx.stroke(rp.aware);
        ctx.strokeStyle = "#4ade80";
        ctx.lineWidth = 3.5 / k;
        ctx.stroke(rp.aware);
      }
    }

    // Screen space.
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const scr = (lon: number, lat: number): [number, number] => {
      const [x, y] = toWorld(pk, lon, lat);
      return [(x - view.x0) * k, (y - view.y0) * k];
    };
    if (pois && pk.meta.pois && k > 0.03) {
      for (const p of pk.meta.pois) {
        const [x, y] = scr(p.lon, p.lat);
        if (x < -5 || y < -5 || x > w + 5 || y > h + 5) continue;
        ctx.fillStyle = POI_COLORS[p.kind] ?? "#e2e8f0";
        ctx.beginPath();
        ctx.arc(x, y, 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    const gauge = pk.meta.gauge;
    if (typeof gauge.lon === "number" && typeof gauge.lat === "number") {
      const [x, y] = scr(gauge.lon, gauge.lat);
      ctx.fillStyle = "#e2e8f0";
      ctx.strokeStyle = "#020617";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(x, y - 8);
      ctx.lineTo(x + 6, y + 4);
      ctx.lineTo(x - 6, y + 4);
      ctx.closePath();
      ctx.stroke();
      ctx.fill();
      ctx.font = "11px ui-sans-serif, system-ui, sans-serif";
      ctx.fillText(`wodowskaz ${gauge.station ?? ""}`, x + 9, y + 4);
    }
    const marker = (p: LonLat, label: string, color: string) => {
      const [x, y] = scr(p[0], p[1]);
      ctx.fillStyle = color;
      ctx.strokeStyle = "#020617";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(x, y, 8, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#020617";
      ctx.font = "bold 10px ui-sans-serif, system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, x, y + 0.5);
      ctx.textAlign = "start";
      ctx.textBaseline = "alphabetic";
    };
    if (s) marker(s, "S", "#e2e8f0");
    if (g) marker(g, "C", "#facc15");

    // Scale bar.
    const len = niceLength(110 / k);
    const px = len * k;
    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(14, h - 16);
    ctx.lineTo(14 + px, h - 16);
    ctx.moveTo(14, h - 21);
    ctx.lineTo(14, h - 11);
    ctx.moveTo(14 + px, h - 21);
    ctx.lineTo(14 + px, h - 11);
    ctx.stroke();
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
    const canvas = document.createElement("canvas");
    canvas.width = pack.width;
    canvas.height = pack.height;
    const ctx = canvas.getContext("2d");
    overlayRef.current = ctx
      ? { canvas, ctx, image: ctx.createImageData(pack.width, pack.height) }
      : null;
    viewRef.current = null;
    fit();
  }, [pack, geometry, fit]);

  // Forecast / reference overlay at grid resolution.
  useEffect(() => {
    const ov = overlayRef.current;
    if (!ov) return;
    paintLayer(ov.image.data, layer, pack, field);
    ov.ctx.putImageData(ov.image, 0, 0);
    requestDraw();
  }, [pack, field, layer, requestDraw]);

  // Route geometry.
  useEffect(() => {
    if (typeof Path2D === "undefined") return;
    const roads = geometry.roads;
    const n = comparison?.naive;
    const a = comparison?.aware;
    routePathsRef.current = {
      naive: n?.status === "OK" ? edgePath(pack, roads, n.edges) : null,
      naiveBlocked:
        n?.status === "OK" ? edgePath(pack, roads, n.edges, (k) => n.zones[k] === BLOCKED) : null,
      naiveCaution:
        n?.status === "OK" ? edgePath(pack, roads, n.edges, (k) => n.zones[k] === CAUTION) : null,
      aware: a?.status === "OK" ? edgePath(pack, roads, a.edges) : null,
      awareCaution:
        a?.status === "OK" ? edgePath(pack, roads, a.edges, (k) => a.zones[k] === CAUTION) : null,
    };
    requestDraw();
  }, [pack, geometry, comparison, requestDraw]);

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

  const drag = useRef<{ x: number; y: number; moved: number; id: number } | null>(null);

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
    <div ref={wrapRef} className="relative h-full min-h-0 w-full overflow-hidden bg-[#070a0e]">
      <canvas
        ref={canvasRef}
        aria-label="Mapa paczki regionu"
        className={`absolute inset-0 h-full w-full touch-none ${pickMode ? "cursor-crosshair" : "cursor-grab"}`}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          drag.current = { x: e.clientX, y: e.clientY, moved: 0, id: e.pointerId };
        }}
        onPointerMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          hover(e.clientX - r.left, e.clientY - r.top);
          const d = drag.current;
          const v = viewRef.current;
          if (!d || !v || d.id !== e.pointerId) return;
          const dx = e.clientX - d.x;
          const dy = e.clientY - d.y;
          d.moved += Math.abs(dx) + Math.abs(dy);
          d.x = e.clientX;
          d.y = e.clientY;
          viewRef.current = { ...v, x0: v.x0 - dx / v.scale, y0: v.y0 - dy / v.scale };
          requestDraw();
        }}
        onPointerUp={(e) => {
          const d = drag.current;
          drag.current = null;
          const v = viewRef.current;
          const mode = props.current.pickMode;
          if (!d || !v || d.moved > 5 || !mode) return;
          const r = e.currentTarget.getBoundingClientRect();
          const at = toLonLat(
            props.current.pack,
            v.x0 + (e.clientX - r.left) / v.scale,
            v.y0 + (e.clientY - r.top) / v.scale,
          );
          props.current.onPick(mode, at);
        }}
        onPointerCancel={() => (drag.current = null)}
      />
      <div className="pointer-events-none absolute inset-0">{children}</div>
      <div className="absolute top-3 right-3 flex flex-col gap-1">
        <MapButton icon={Plus} label="Przybliż" onClick={() => zoomBy(1.5)} />
        <MapButton icon={Minus} label="Oddal" onClick={() => zoomBy(1 / 1.5)} />
        <MapButton icon={Maximize2} label="Dopasuj do paczki" onClick={() => fit()} />
      </div>
      <div
        className="pointer-events-none absolute bottom-[26px] left-[14px] font-mono text-[11px] text-slate-300"
        ref={scaleRef}
      />
      <div
        ref={hoverRef}
        className="pointer-events-none absolute right-3 bottom-2 rounded bg-slate-950/80 px-2 py-0.5 font-mono text-[11px] text-slate-300 tabular-nums"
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
      className="rounded border border-slate-700 bg-slate-900/90 p-1.5 text-slate-200 hover:bg-slate-800"
    >
      <Icon className="size-4" aria-hidden />
    </button>
  );
}
