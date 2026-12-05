import { Fuel, GitMerge, HeartPulse, Lock, QrCode, RadioTower, Truck } from "lucide-react";
import type { ReactNode } from "react";
import type { PulseGridResult } from "@/api/generated/api.schemas";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { BEACON, REPLICA_LABEL, hm } from "./format";

export function PulseGridStage({ result }: { result?: PulseGridResult | null }) {
  if (!result) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-3 text-center text-muted-foreground">
        <HeartPulse className="size-10 text-rose-400" />
        <div className="max-w-md space-y-1">
          <p className="text-base font-medium text-foreground">Szpital Solec has lost grid power</p>
          <p className="text-sm">
            Click <span className="font-medium text-foreground">Run 90 s scenario</span> to compute
            fuel Time-to-Zero, filter field alerts, route the fuel convoy and sync both tablets
            offline.
          </p>
        </div>
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-4">
      <BeaconCard result={result} />
      <div className="grid gap-4 2xl:grid-cols-2">
        <MapCard result={result} />
        <LoadsCard result={result} />
      </div>
      <SyncCard result={result} />
    </div>
  );
}

function Section({
  icon,
  title,
  badge,
  description,
  children,
}: {
  icon: ReactNode;
  title: string;
  badge?: ReactNode;
  description?: ReactNode;
  children: ReactNode;
}) {
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between gap-2">
          <CardTitle className="flex items-center gap-2">
            {icon}
            {title}
          </CardTitle>
          {badge}
        </div>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">{children}</CardContent>
    </Card>
  );
}

/* 1. Survival beacon ------------------------------------------------------------------------- */

function BeaconCard({ result }: { result: PulseGridResult }) {
  const before = BEACON[result.beacon_before];
  const after = BEACON[result.beacon_after];
  const scale =
    Math.max(result.ttz_before_min, result.ttz_replan_min, result.target_min ?? 0, 60) * 1.08;
  const pct = (m: number) => `${Math.min(100, (m / scale) * 100)}%`;
  const bars = [
    { label: "No action", value: result.ttz_before_min, tone: "bg-red-500" },
    { label: "Plan + sync", value: result.ttz_replan_min, tone: "bg-emerald-500" },
  ];
  return (
    <Card
      className={cn(
        "border-2",
        result.beacon_after === "safe" ? "border-emerald-500/60" : "border-red-500/70",
      )}
    >
      <CardContent className="flex flex-col gap-4 py-1">
        <div className="flex flex-wrap items-end gap-x-8 gap-y-3">
          <div>
            <p className="text-xs tracking-wide text-muted-foreground uppercase">Time-to-Zero</p>
            <p className="font-mono text-4xl font-bold tabular-nums">
              <span className={before.text}>{hm(result.ttz_before_min)}</span>
              <span className="mx-2 text-2xl text-muted-foreground">→</span>
              <span className={after.text}>{hm(result.ttz_replan_min)}</span>
            </p>
          </div>
          <div>
            <p className="text-xs tracking-wide text-muted-foreground uppercase">Fuel convoy ETA</p>
            <p className="font-mono text-4xl font-bold tabular-nums">{hm(result.eta_min)}</p>
          </div>
          <div className="ml-auto flex items-center gap-2 text-sm font-bold">
            <span className={cn("rounded-md px-3 py-1.5", before.tone)}>{before.label}</span>
            <span aria-hidden>→</span>
            <span className={cn("rounded-md px-3 py-1.5", after.tone)}>{after.label}</span>
          </div>
        </div>
        <div className="grid grid-cols-[6rem_minmax(0,1fr)] gap-x-3 gap-y-2 pb-5">
          <div className="flex flex-col gap-2">
            {bars.map((b) => (
              <span key={b.label} className="flex h-5 items-center text-xs text-muted-foreground">
                {b.label}
              </span>
            ))}
          </div>
          <div className="relative flex flex-col gap-2">
            {bars.map((b) => (
              <div key={b.label} className="h-5 overflow-hidden rounded bg-muted">
                <div className={cn("h-full rounded", b.tone)} style={{ width: pct(b.value) }} />
              </div>
            ))}
            {result.eta_min != null && (
              <Marker left={pct(result.eta_min)} label={`ETA ${hm(result.eta_min)}`} solid />
            )}
            {result.target_min != null && (
              <Marker left={pct(result.target_min)} label={`+margin ${hm(result.target_min)}`} />
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function Marker({ left, label, solid }: { left: string; label: string; solid?: boolean }) {
  return (
    <div className="pointer-events-none absolute -top-1 -bottom-5" style={{ left }}>
      <div
        className={cn(
          "h-[calc(100%-1rem)] border-l-2",
          solid ? "border-sky-300" : "border-dashed border-sky-300/70",
        )}
      />
      <span className="absolute -translate-x-1/2 text-[11px] whitespace-nowrap text-sky-200">
        {label}
      </span>
    </div>
  );
}

/* 2. Map + alerts ----------------------------------------------------------------------------- */

const W = 620;
const H = 440;
const PAD = 28;

function MapCard({ result }: { result: PulseGridResult }) {
  const lats = result.nodes.map((n) => n.lat);
  const lons = result.nodes.map((n) => n.lon);
  const k = Math.cos(((Math.min(...lats) + Math.max(...lats)) / 2) * (Math.PI / 180));
  const spanX = (Math.max(...lons) - Math.min(...lons)) * k;
  const spanY = Math.max(...lats) - Math.min(...lats);
  const s = Math.min((W - 2 * PAD) / spanX, (H - 2 * PAD) / spanY);
  const x = (lon: number) => PAD + (lon - Math.min(...lons)) * k * s;
  const y = (lat: number) => PAD + (Math.max(...lats) - lat) * s;
  const node = (id: number) => result.nodes[id];
  const routeEnd = result.route.nodes;
  const special = new Set([routeEnd[0], routeEnd.at(-1)]);

  return (
    <Section
      icon={<Truck className="size-4 text-sky-300" />}
      title="Convoy route (offline A*)"
      badge={
        <Badge variant="secondary">
          {result.route.found
            ? `${result.route.km} km · ${result.route.drive_min} min`
            : "no route"}
        </Badge>
      }
      description="Red = verified block, amber dashed = rejected claim, blue = PulseGrid route, grey dashed = route if every ≥3-report alert were trusted."
    >
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="w-full rounded-lg bg-black/60"
        role="img"
        aria-label="Powiśle road graph with convoy route"
      >
        {result.edges.map((e) => {
          const a = node(e.a);
          const b = node(e.b);
          return (
            <g key={e.id}>
              <line
                x1={x(a.lon)}
                y1={y(a.lat)}
                x2={x(b.lon)}
                y2={y(b.lat)}
                stroke={
                  e.state === "blocked"
                    ? "#ef4444"
                    : e.state === "rejected_claim"
                      ? "#f59e0b"
                      : "#52525b"
                }
                strokeWidth={e.state === "open" ? 3 : 5}
                strokeDasharray={e.state === "rejected_claim" ? "8 6" : undefined}
              />
              {e.on_naive_route && !e.on_route && (
                <line
                  x1={x(a.lon)}
                  y1={y(a.lat)}
                  x2={x(b.lon)}
                  y2={y(b.lat)}
                  stroke="#a1a1aa"
                  strokeWidth={2}
                  strokeDasharray="3 5"
                />
              )}
              {e.on_route && (
                <line
                  x1={x(a.lon)}
                  y1={y(a.lat)}
                  x2={x(b.lon)}
                  y2={y(b.lat)}
                  stroke="#38bdf8"
                  strokeWidth={7}
                  strokeLinecap="round"
                  opacity={0.9}
                />
              )}
            </g>
          );
        })}
        {result.alerts
          .filter((a) => a.edge)
          .map((a) => (
            <circle
              key={a.id}
              cx={x(a.lon)}
              cy={y(a.lat)}
              r={9 + Math.min(a.reports, 12)}
              fill={a.verified ? "#ef4444" : "#f59e0b"}
              opacity={0.25}
            />
          ))}
        {result.nodes.map((n) => (
          <g key={n.id}>
            <circle
              cx={x(n.lon)}
              cy={y(n.lat)}
              r={special.has(n.id) ? 7 : 3.5}
              fill={special.has(n.id) ? "#fafafa" : "#a1a1aa"}
            />
            {special.has(n.id) && (
              <text
                x={x(n.lon) + 10}
                y={y(n.lat) + 4}
                fill="#fafafa"
                fontSize={14}
                fontWeight={600}
              >
                {n.label}
              </text>
            )}
          </g>
        ))}
      </svg>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-xs text-muted-foreground">
            <tr>
              <th className="py-1 pr-2 font-normal">Alert</th>
              <th className="py-1 pr-2 font-normal">Where</th>
              <th className="py-1 pr-2 font-normal">Reports</th>
              <th className="py-1 pr-2 font-normal">Score</th>
              <th className="py-1 font-normal">Verdict</th>
            </tr>
          </thead>
          <tbody>
            {result.alerts.map((a) => (
              <tr key={a.id} className="border-t border-border/60">
                <td className="py-1.5 pr-2 font-medium">{a.kind.replace("_", " ")}</td>
                <td className="py-1.5 pr-2">{a.edge ?? "off-road"}</td>
                <td className="py-1.5 pr-2 tabular-nums">
                  {a.reports} ({a.distinct_devices} dev)
                </td>
                <td className="py-1.5 pr-2 tabular-nums">{a.score.toFixed(2)}</td>
                <td className="py-1.5">
                  {a.verified ? (
                    <span className="font-semibold text-red-400">ROAD BLOCKED</span>
                  ) : (
                    <span className="font-semibold text-amber-300">
                      {a.burst ? "BOT BURST – ignored" : "unverified"}
                    </span>
                  )}
                </td>
              </tr>
            ))}
            {result.alerts.length === 0 && (
              <tr>
                <td colSpan={5} className="py-2 text-muted-foreground">
                  No field reports.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </Section>
  );
}

/* 3. Loads ------------------------------------------------------------------------------------ */

function LoadsCard({ result }: { result: PulseGridResult }) {
  return (
    <Section
      icon={<Fuel className="size-4 text-rose-400" />}
      title="Load shedding"
      badge={
        <Badge variant="secondary">
          {result.load_kw_before} → {result.load_kw_replan} kW
        </Badge>
      }
      description="Group 2 (OIOM, OR, emergency lighting) is locked on. Columns: solver plan → after tablets merge → after re-plan."
    >
      <ul className="flex flex-col gap-1.5">
        {result.loads.map((l) => (
          <li
            key={l.name}
            className={cn(
              "flex items-center gap-3 rounded-md border px-3 py-2",
              l.on_replan ? "border-border" : "border-dashed border-border/60 opacity-70",
            )}
          >
            <span className="flex min-w-0 flex-1 items-center gap-2">
              {l.group === 2 && <Lock className="size-3.5 shrink-0 text-emerald-400" />}
              <span className="truncate font-medium">{l.name}</span>
              <span className="shrink-0 text-xs text-muted-foreground">G{l.group}</span>
            </span>
            <span className="w-14 text-right text-sm tabular-nums">{l.kw} kW</span>
            <span className="flex gap-1">
              <OnOff on={l.on_plan} />
              <OnOff on={l.on_merged} />
              <OnOff on={l.on_replan} />
            </span>
          </li>
        ))}
      </ul>
    </Section>
  );
}

function OnOff({ on }: { on: boolean }) {
  return (
    <span
      className={cn(
        "w-9 rounded px-1 py-0.5 text-center text-[11px] font-bold",
        on ? "bg-emerald-500/20 text-emerald-300" : "bg-red-500/25 text-red-300",
      )}
    >
      {on ? "ON" : "OFF"}
    </span>
  );
}

/* 4. Sync ------------------------------------------------------------------------------------- */

function SyncCard({ result }: { result: PulseGridResult }) {
  return (
    <Section
      icon={<QrCode className="size-4 text-violet-300" />}
      title="Offline sync: QR courier packets"
      badge={
        <Badge variant="secondary">
          {result.total_packet_bytes} B vs {result.total_json_bytes} B JSON
        </Badge>
      }
      description="Each tablet's offline edits as one binary packet (Base45 = QR alphanumeric mode). Merged in every delivery order, plus a duplicate delivery."
    >
      <div className="grid gap-3 lg:grid-cols-3">
        {result.packets.map((p) => (
          <div key={p.replica} className="flex flex-col gap-2 rounded-lg border p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-1.5 font-medium">
                <RadioTower className="size-3.5 text-violet-300" />
                {REPLICA_LABEL[p.replica] ?? p.replica}
              </span>
              <span className="text-xs text-muted-foreground">{p.ops} ops</span>
            </div>
            <p className="font-mono text-2xl font-bold tabular-nums">
              {p.bytes} B{" "}
              <span className="text-sm font-normal text-muted-foreground">
                · JSON {p.json_bytes} B · QR v{p.qr_version}
              </span>
            </p>
            <code className="rounded bg-black/60 p-2 font-mono text-[11px] leading-relaxed break-all text-zinc-300">
              {p.hex}
            </code>
            <code className="rounded bg-black/60 p-2 font-mono text-[11px] leading-relaxed break-all text-violet-200">
              {p.base45}
            </code>
            <span className={cn("text-xs", p.roundtrip_ok ? "text-emerald-400" : "text-red-400")}>
              {p.roundtrip_ok ? "✓ decode + CRC round-trip" : "✗ round-trip failed"}
            </span>
          </div>
        ))}
      </div>

      <div className="grid gap-3 lg:grid-cols-2">
        <div className="flex flex-col gap-2">
          <h3 className="flex items-center gap-1.5 text-sm font-medium">
            <GitMerge className="size-3.5" /> Conflict audit
            <span
              className={cn(
                "ml-auto text-xs",
                result.converged ? "text-emerald-400" : "text-red-400",
              )}
            >
              {result.converged
                ? `converged in ${result.merge_orders_checked} orders · ${result.state_hash}`
                : "DIVERGED"}
            </span>
          </h3>
          <ul className="flex flex-col gap-1.5 text-sm">
            {result.conflicts.map((c, i) => (
              <li key={i} className="rounded-md border px-3 py-1.5">
                <span className="mr-2 rounded bg-muted px-1.5 py-0.5 font-mono text-[11px] uppercase">
                  {c.kind}
                </span>
                <span className="font-medium">{c.target}</span>
                <span className="text-muted-foreground"> — {c.detail}</span>
              </li>
            ))}
            {result.conflicts.length === 0 && (
              <li className="text-muted-foreground">No conflicts.</li>
            )}
          </ul>
        </div>
        <div className="flex flex-col gap-2">
          <h3 className="text-sm font-medium">
            Reserve fuel: {result.reserve_available_l} L available
          </h3>
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-muted-foreground">
              <tr>
                <th className="py-1 font-normal">Claim</th>
                <th className="py-1 text-right font-normal">Asked</th>
                <th className="py-1 text-right font-normal">PulseGrid</th>
                <th className="py-1 text-right font-normal">First-come</th>
              </tr>
            </thead>
            <tbody>
              {result.allocations.map((a) => (
                <tr key={`${a.replica}-${a.target}`} className="border-t border-border/60">
                  <td className="py-1.5">
                    {a.target} <span className="text-xs text-muted-foreground">G{a.group}</span>
                  </td>
                  <td className="py-1.5 text-right tabular-nums">{a.requested_l} L</td>
                  <td
                    className={cn(
                      "py-1.5 text-right font-semibold tabular-nums",
                      a.granted_l >= a.requested_l ? "text-emerald-400" : "text-amber-300",
                    )}
                  >
                    {a.granted_l} L
                  </td>
                  <td className="py-1.5 text-right text-muted-foreground tabular-nums">
                    {a.fifo_granted_l} L
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Section>
  );
}
