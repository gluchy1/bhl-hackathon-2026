import {
  ArrowRight,
  Check,
  CloudRain,
  GitMerge,
  Hourglass,
  Lock,
  QrCode,
  TriangleAlert,
  WifiOff,
  X,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import type {
  AuditEntry,
  LifeClockResult,
  Payload,
  Scenario,
  SyncOutcome,
} from "@/api/generated/api.schemas";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { hm, STATUS_STYLE } from "./format";
import { ChartLegend, SurvivalChart, type ChartSeries } from "./survival-chart";

const STEPS = ["Beacon", "Flood alert", "Survival plan", "Tablet sync", "QR payload"] as const;

export function LifeClockStage({ result }: { result?: LifeClockResult | null }) {
  const [step, setStep] = useState(0);
  if (!result) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-3 text-center text-muted-foreground">
        <Hourglass className="size-9 text-amber-400/80" />
        <div className="max-w-sm space-y-1">
          <p className="text-sm font-medium text-foreground">Hospital blackout, 90 seconds</p>
          <p className="text-xs">
            Click <span className="font-medium text-foreground">Run 90 s scenario</span>: the
            beacon, flood alert, survival plan, two-tablet fuel sync and QR payload appear here.
          </p>
        </div>
      </div>
    );
  }

  const last = STEPS.length - 1;
  return (
    <div className="flex flex-col gap-4">
      <nav aria-label="Story steps" className="flex flex-wrap gap-1.5">
        {STEPS.map((label, i) => (
          <button
            key={label}
            type="button"
            aria-current={i === step ? "step" : undefined}
            onClick={() => setStep(i)}
            className={cn(
              "flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none",
              i === step
                ? "border-amber-400/70 bg-amber-400/15 text-foreground"
                : "border-border text-muted-foreground hover:text-foreground",
            )}
          >
            <span className="tabular-nums">{i + 1}</span>
            {label}
          </button>
        ))}
      </nav>

      {step === 0 && <BeaconStep result={result} />}
      {step === 1 && <AlertStep result={result} />}
      {step === 2 && <PlanStep result={result} />}
      {step === 3 && <SyncStep sync={result.sync} />}
      {step === 4 && <PayloadStep payload={result.payload} />}

      {step < last && (
        <Button size="lg" className="self-end" onClick={() => setStep(step + 1)}>
          Next: {STEPS[step + 1]} <ArrowRight />
        </Button>
      )}
    </div>
  );
}

function Beacon({ scenario, title }: { scenario: Scenario; title: string }) {
  const style = STATUS_STYLE[scenario.status];
  const gap = scenario.gap_min;
  return (
    <div role="status" className={cn("flex flex-col gap-3 rounded-xl border-2 p-4", style.box)}>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
            {title}: Time-to-Zero (OIOM)
          </p>
          <p className={cn("text-5xl leading-none font-semibold tabular-nums", style.text)}>
            {hm(scenario.ttz_min)}
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
            Convoy ETA
          </p>
          <p className="text-3xl leading-none font-semibold tabular-nums">{hm(scenario.eta_min)}</p>
        </div>
      </div>
      <div className="flex items-center gap-2 text-sm">
        <Badge className={cn("border", style.box, style.text)}>{style.label}</Badge>
        <span className="font-medium">
          {gap < 0
            ? `Blackout ${hm(-gap)} BEFORE the convoy arrives`
            : `Covered, ${hm(gap)} to spare`}
        </span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden>
        <div
          className={cn("h-full rounded-full", gap < 0 ? "bg-red-400" : "bg-emerald-400")}
          style={{ width: `${Math.min(100, (scenario.ttz_min / scenario.eta_min) * 100)}%` }}
        />
      </div>
      <p className="text-xs text-muted-foreground tabular-nums">
        {scenario.load_kw} kW load · {scenario.burn_lph} L/h · diesel gone after{" "}
        {hm(scenario.fuel_out_min)}, UPS carries Group 2 only
      </p>
    </div>
  );
}

function ChartCard({
  title,
  series,
  etas,
}: {
  title: string;
  series: ChartSeries[];
  etas: { min: number; label: string; muted?: boolean }[];
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-2">
        <SurvivalChart series={series} etas={etas} />
        <ChartLegend series={series} />
      </CardContent>
    </Card>
  );
}

function BeaconStep({ result }: { result: LifeClockResult }) {
  const b = result.baseline;
  return (
    <>
      <Beacon scenario={b} title="Now" />
      <ChartCard
        title="Fuel vs convoy"
        series={[
          { scenario: b, label: "All loads on", tone: b.status === "ok" ? "emerald" : "red" },
        ]}
        etas={[{ min: b.eta_min, label: "Convoy" }]}
      />
    </>
  );
}

function AlertStep({ result }: { result: LifeClockResult }) {
  const { alert, degraded } = result;
  return (
    <>
      <div
        className={cn(
          "flex items-start gap-3 rounded-xl border-2 p-4",
          alert.accepted ? "border-amber-400/60 bg-amber-400/10" : "border-border bg-muted/30",
        )}
      >
        {alert.accepted ? (
          <CloudRain className="mt-0.5 size-6 shrink-0 text-amber-300" />
        ) : (
          <TriangleAlert className="mt-0.5 size-6 shrink-0 text-muted-foreground" />
        )}
        <div className="flex flex-col gap-1">
          <p className="text-base font-semibold">
            {alert.accepted ? "Verified road alert" : "Alert not verified"}
          </p>
          <p className="text-sm">{alert.text}</p>
          <p className="text-sm tabular-nums">
            Convoy ETA{" "}
            <span className="text-muted-foreground line-through">{hm(alert.eta_before_min)}</span>
            {alert.accepted && (
              <>
                {" "}
                → <span className="font-semibold">{hm(alert.eta_after_min)}</span>
              </>
            )}{" "}
            · {alert.sources}/{alert.required_sources} reports
          </p>
        </div>
      </div>
      <Beacon scenario={degraded} title="After alert" />
      <ChartCard
        title="Fuel vs delayed convoy"
        series={[
          {
            scenario: degraded,
            label: "All loads on",
            tone: degraded.status === "ok" ? "emerald" : "red",
          },
        ]}
        etas={[
          ...(alert.accepted ? [{ min: alert.eta_before_min, label: "Was", muted: true }] : []),
          { min: alert.eta_after_min, label: "Convoy" },
        ]}
      />
    </>
  );
}

function PlanStep({ result }: { result: LifeClockResult }) {
  const { plan, degraded, optimized, loads, alert } = result;
  return (
    <>
      <div className="grid gap-3 md:grid-cols-2">
        <Beacon scenario={degraded} title="Before" />
        <Beacon scenario={optimized} title="Survival plan" />
      </div>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Badge variant="secondary">{plan.subsets_searched} plans searched</Badge>
        <span className="font-medium tabular-nums">
          +{hm(plan.extension_min)} · {plan.shed.length} loads shed ·{" "}
          {plan.utility_retained_pct.toFixed(0)}% utility kept
        </span>
        {!plan.feasible && (
          <Badge className="border border-red-500/60 bg-red-500/10 text-red-300">
            ETA out of reach even with everything shed
          </Badge>
        )}
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Load-shedding plan</CardTitle>
          <CardDescription>
            Group 2 (OIOM, operating rooms) is locked. The rest is shed cheapest-utility-first only
            as far as needed.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="flex flex-col gap-1.5">
            {loads.map((load) => (
              <li
                key={load.key}
                className={cn(
                  "flex items-center gap-3 rounded-lg border px-3 py-2 text-sm",
                  load.tier === "group2"
                    ? "border-emerald-500/40 bg-emerald-500/10"
                    : load.shed
                      ? "border-red-500/40 bg-red-500/10"
                      : "border-border",
                )}
              >
                {load.tier === "group2" ? (
                  <Lock className="size-4 shrink-0 text-emerald-400" />
                ) : load.shed ? (
                  <X className="size-4 shrink-0 text-red-400" />
                ) : (
                  <Check className="size-4 shrink-0 text-muted-foreground" />
                )}
                <span
                  className={cn("min-w-0 flex-1 truncate", load.shed && "line-through opacity-80")}
                >
                  {load.name}
                </span>
                <span className="w-16 text-right tabular-nums">{load.kw} kW</span>
                <span className="w-24 text-right text-xs font-semibold tracking-wide uppercase">
                  {load.tier === "group2" ? (
                    <span className="text-emerald-400">Protected</span>
                  ) : load.shed ? (
                    <span className="text-red-400">Shed</span>
                  ) : (
                    <span className="text-muted-foreground">Kept</span>
                  )}
                </span>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
      <ChartCard
        title="Fuel: before vs plan"
        series={[
          { scenario: degraded, label: "All loads on", tone: "red" },
          {
            scenario: optimized,
            label: "Survival plan",
            tone: optimized.status === "ok" ? "emerald" : "amber",
          },
        ]}
        etas={[{ min: alert.eta_after_min, label: "Convoy" }]}
      />
    </>
  );
}

const CLASS_LABEL: Record<number, string> = { 0: "Group 2", 1: "Life support", 2: "General" };

function AuditRow({ a }: { a: AuditEntry }) {
  const full = a.granted_l === a.requested_l;
  const lwwFull = a.lww_granted_l === a.requested_l;
  return (
    <tr className="border-t">
      <td className="py-2 pr-3">
        <div className="font-medium">{a.label}</div>
        <div className="text-xs text-muted-foreground">
          {CLASS_LABEL[a.priority_class] ?? "General"} · {a.replica} @ {a.stamp_s}s
        </div>
      </td>
      <td className="px-2 text-right tabular-nums">{a.requested_l} L</td>
      <td
        className={cn(
          "px-2 text-right font-semibold tabular-nums",
          full ? "text-emerald-400" : "text-amber-300",
        )}
      >
        {a.granted_l} L
      </td>
      <td
        className={cn(
          "px-2 text-right tabular-nums",
          lwwFull ? "text-muted-foreground" : "text-red-400",
        )}
      >
        {a.lww_granted_l} L
      </td>
      <td className="py-2 pl-3 text-xs">{a.verdict}</td>
    </tr>
  );
}

function Tablet({ title, replica, sync }: { title: string; replica: string; sync: SyncOutcome }) {
  const ops = sync.ops.filter((o) => o.replica === replica);
  return (
    <div className="flex flex-1 flex-col gap-2 rounded-xl border-2 border-dashed p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold">{title}</span>
        <Badge variant="secondary" className="gap-1">
          <WifiOff className="size-3" /> offline
        </Badge>
      </div>
      <ul className="flex flex-col gap-1 text-sm">
        {ops.map((o) => (
          <li key={`${o.t_s}-${o.op}`} className="flex justify-between gap-2 tabular-nums">
            <span>
              <span className="text-muted-foreground">{o.t_s}s</span> {o.detail}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function SyncStep({ sync }: { sync: SyncOutcome }) {
  const oiom = sync.audit.find((a) => a.consumer === "oiom");
  const lwwShort = oiom ? oiom.requested_l - oiom.lww_granted_l : 0;
  return (
    <>
      <div className="flex flex-col items-stretch gap-2 md:flex-row md:items-center">
        <Tablet title="Maszynownia tablet" replica="maszynownia" sync={sync} />
        <div className="flex flex-col items-center gap-1 text-xs text-muted-foreground">
          <GitMerge className="size-6 text-amber-400" />
          <span>reconnect</span>
        </div>
        <Tablet title="OIOM tablet" replica="oiom" sync={sync} />
      </div>

      <div
        role="status"
        className={cn(
          "flex flex-col gap-1 rounded-xl border-2 p-4",
          sync.oiom_protected
            ? "border-emerald-500/50 bg-emerald-500/10"
            : "border-red-500/60 bg-red-500/10",
        )}
      >
        <p className="text-lg font-semibold">
          {sync.oiom_protected ? "OIOM fuel protected" : "OIOM could not be served in full"}
        </p>
        <p className="text-sm tabular-nums">
          {sync.requested_total_l} L requested vs {sync.ledger_l} L in the pool ({sync.pool_l} L
          minus offline dispensing). Merge is order independent:{" "}
          {sync.order_independent ? "yes" : "NO"}.
        </p>
        {!sync.lww_oiom_protected && lwwShort > 0 && (
          <p className="text-sm text-red-300">
            A plain last-write-wins sync would have left OIOM {lwwShort} L short.
          </p>
        )}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Conflict audit diff</CardTitle>
          <CardDescription>
            Priority-aware resolver vs naive last-writer-wins on the merged state.
          </CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full min-w-[34rem] text-sm">
            <thead className="text-xs text-muted-foreground">
              <tr>
                <th className="pb-1 text-left font-normal">Consumer</th>
                <th className="px-2 pb-1 text-right font-normal">Asked</th>
                <th className="px-2 pb-1 text-right font-normal">LifeClock</th>
                <th className="px-2 pb-1 text-right font-normal">Naive LWW</th>
                <th className="pb-1 pl-3 text-left font-normal">Verdict</th>
              </tr>
            </thead>
            <tbody>
              {sync.audit.map((a) => (
                <AuditRow key={a.consumer} a={a} />
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </>
  );
}

const REGIONS = [
  { name: "Header", tone: "bg-sky-400/20 text-sky-200" },
  { name: "Fuel claims", tone: "bg-amber-400/20 text-amber-200" },
  { name: "PN-counter ledger", tone: "bg-emerald-400/20 text-emerald-200" },
  { name: "CRC-16", tone: "bg-foreground/10 text-muted-foreground" },
] as const;

function regionOf(bytes: number[]): number[] {
  const claims = bytes[8] ?? 0;
  const claimsEnd = 9 + 8 * claims;
  const replicas = bytes[claimsEnd] ?? 0;
  const ledgerEnd = claimsEnd + 1 + 5 * replicas;
  return bytes.map((_, i) => (i < 8 ? 0 : i < claimsEnd ? 1 : i < ledgerEnd ? 2 : 3));
}

function PayloadStep({ payload }: { payload: Payload }) {
  const bytes = payload.hex.split(" ");
  const regions = regionOf(bytes.map((b) => Number.parseInt(b, 16)));
  return (
    <>
      <div className="grid gap-3 md:grid-cols-3">
        <Metric label="Sync payload" value={`${payload.size_bytes} B`} tone="text-amber-400" />
        <Metric label="Same facts as JSON" value={`${payload.json_equivalent_bytes} B`} />
        <Metric
          label="Smaller by"
          value={`${payload.reduction_pct.toFixed(1)}%`}
          tone="text-emerald-400"
        />
      </div>
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-2">
            <CardTitle className="flex items-center gap-2">
              <QrCode className="size-5" /> QR courier payload
            </CardTitle>
            <Badge variant="secondary">
              {payload.qr_version
                ? `QR v${payload.qr_version} · ${payload.qr_modules}×${payload.qr_modules}`
                : "> QR v10"}
            </Badge>
          </div>
          <CardDescription>
            {payload.encoding}. Decoded and re-merged identically:{" "}
            {payload.roundtrip_ok ? "yes" : "NO"}.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <div className="grid grid-cols-[repeat(auto-fill,minmax(2.5rem,1fr))] gap-1 font-mono text-sm">
            {bytes.map((b, i) => (
              <span
                key={`${i}-${b}`}
                className={cn("rounded px-1.5 py-1 text-center", REGIONS[regions[i] ?? 3].tone)}
              >
                {b}
              </span>
            ))}
          </div>
          <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
            {REGIONS.map((r) => (
              <li key={r.name} className="flex items-center gap-1.5">
                <span className={cn("inline-block size-3 rounded", r.tone)} /> {r.name}
              </li>
            ))}
          </ul>
          <div>
            <p className="mb-1 text-xs text-muted-foreground">Base45 text for the QR code</p>
            <p className="rounded-lg border bg-muted/40 p-2.5 font-mono text-sm break-all">
              {payload.base45}
            </p>
          </div>
        </CardContent>
      </Card>
    </>
  );
}

function Metric({ label, value, tone }: { label: string; value: ReactNode; tone?: string }) {
  return (
    <div className="flex flex-col gap-1 rounded-xl border p-4">
      <span className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
        {label}
      </span>
      <span className={cn("text-4xl leading-none font-semibold tabular-nums", tone)}>{value}</span>
    </div>
  );
}
