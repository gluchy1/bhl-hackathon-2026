import { CheckCircle2, CircleX, HelpCircle, ShieldCheck, WifiOff } from "lucide-react";
import type { ReactNode } from "react";
import type { ClearingRow, FamilyCheck, TarczaPassResult } from "@/api/generated/api.schemas";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

export function TarczaPassStage({ result }: { result?: TarczaPassResult | null }) {
  if (!result) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-3 text-center text-muted-foreground">
        <WifiOff className="size-10 text-lime-400" />
        <div className="max-w-md space-y-1">
          <p className="text-base font-semibold text-foreground">
            Blackout: no card terminals, no BLIK, no GSM
          </p>
          <p className="text-sm">
            Click{" "}
            <span className="font-semibold text-foreground">Cut the network &amp; replay</span> to
            pay for insulin with a signed offline voucher, catch a copied voucher on reconnect, and
            find Mama in a shelter without any personal data on the wire.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <Act
        n={1}
        title="Offline at the till"
        description="Tills verify the bank's Ed25519 signature with zero network."
      >
        <PosTimeline result={result} />
      </Act>
      <Act
        n={2}
        title="Reconnect clearing"
        description={`Each till sends one binary packet. CRDT merge converged in all ${result.merge_orders_checked} arrival orders.`}
      >
        <Clearing result={result} />
      </Act>
      <Act
        n={3}
        title="SafeRoster: family lookup"
        description={`Same pass checks into a shelter. Families query a ${result.rosters[0]?.filter_bytes ?? 0} B Bloom filter with their family code — no names stored.`}
      >
        <Family result={result} />
      </Act>
      <Act
        n={4}
        title="What travels in the QR"
        description="Signed voucher bytes, Base45 (RFC 9285) for QR alphanumeric mode."
      >
        <Vouchers result={result} />
      </Act>
    </div>
  );
}

function Act(props: { n: number; title: string; description: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <span className="flex size-6 items-center justify-center rounded-full bg-lime-400 text-xs font-bold text-black">
            {props.n}
          </span>
          {props.title}
        </CardTitle>
        <CardDescription>{props.description}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">{props.children}</CardContent>
    </Card>
  );
}

function PosTimeline({ result }: { result: TarczaPassResult }) {
  return (
    <ol className="flex flex-col gap-1.5">
      {result.pos_events.map((e, i) => {
        const ok = e.decision === "accepted";
        const Icon = ok ? CheckCircle2 : CircleX;
        return (
          <li
            key={i}
            className={cn(
              "grid grid-cols-[auto_1fr] gap-x-3 rounded-lg border p-2.5 text-sm sm:grid-cols-[3rem_auto_1fr]",
              ok ? "border-emerald-500/40 bg-emerald-500/10" : "border-red-500/50 bg-red-500/10",
            )}
          >
            <span className="hidden font-mono text-xs text-muted-foreground tabular-nums sm:block">
              {e.clock}
            </span>
            <Icon className={cn("size-5", ok ? "text-emerald-400" : "text-red-400")} />
            <div className="min-w-0">
              <div className="font-semibold">
                {e.actor} → {e.item}
              </div>
              <div className="text-xs text-muted-foreground">
                {e.device} · {e.shop} · voucher {e.voucher}
              </div>
              <div className={cn("text-xs font-medium", ok ? "text-emerald-300" : "text-red-300")}>
                {e.reason}
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}

const VERDICT_STYLE: Record<ClearingRow["verdict"], string> = {
  settled: "border-emerald-500/40 text-emerald-300",
  original: "border-sky-500/50 text-sky-300",
  duplicate: "border-red-500/60 text-red-300",
};

function Clearing({ result }: { result: TarczaPassResult }) {
  const maxJson = Math.max(...result.sync_packets.map((p) => p.json_bytes), 1);
  return (
    <>
      <div className="flex flex-col gap-2">
        <h3 className="text-xs font-medium text-muted-foreground">Sync packets (binary vs JSON)</h3>
        {result.sync_packets.map((p) => (
          <div key={p.source} className="flex flex-col gap-1 text-xs">
            <div className="flex justify-between gap-2">
              <span className="font-medium">{p.source}</span>
              <span className="tabular-nums">
                <span className="font-semibold text-lime-300">{p.binary_bytes} B</span>
                <span className="text-muted-foreground">
                  {" "}
                  vs {p.json_bytes} B JSON · {p.base45_chars} QR chars
                </span>
              </span>
            </div>
            <div className="relative h-2 rounded-full bg-muted">
              <div
                className="absolute inset-y-0 left-0 rounded-full bg-foreground/20"
                style={{ width: `${(p.json_bytes / maxJson) * 100}%` }}
              />
              <div
                className="absolute inset-y-0 left-0 rounded-full bg-lime-400"
                style={{ width: `${Math.max(2, (p.binary_bytes / maxJson) * 100)}%` }}
              />
            </div>
            <code className="truncate font-mono text-[11px] text-muted-foreground">
              {p.hex_preview} …
            </code>
          </div>
        ))}
      </div>

      <div className="flex flex-col gap-1.5">
        <h3 className="text-xs font-medium text-muted-foreground">Clearing audit</h3>
        {result.clearing.map((c, i) => (
          <div key={i} className="flex flex-wrap items-center gap-2 rounded-md border p-2 text-sm">
            <Badge variant="outline" className={cn("uppercase", VERDICT_STYLE[c.verdict])}>
              {c.verdict}
            </Badge>
            <span className="font-medium">{c.voucher}</span>
            <span className="text-muted-foreground">
              {c.device} · {c.clock} · {c.value_pln.toFixed(0)} zł
            </span>
            <span className="ml-auto text-xs font-semibold text-emerald-300">
              {c.merchant_paid ? "merchant paid" : "unpaid"}
            </span>
            <p className="w-full text-xs text-muted-foreground">{c.note}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-col gap-1.5">
        <h3 className="text-xs font-medium text-muted-foreground">Stock after merge</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs text-muted-foreground">
              <tr className="text-left">
                <th className="py-1 pr-2 font-normal">Item</th>
                <th className="py-1 pr-2 font-normal">Sold per till</th>
                <th className="py-1 pr-2 text-right font-normal">PN-Counter</th>
                <th className="py-1 text-right font-normal">Naive LWW</th>
              </tr>
            </thead>
            <tbody>
              {result.stock.map((s) => (
                <tr key={`${s.shop}-${s.item}`} className="border-t">
                  <td className="py-1.5 pr-2">
                    <div className="font-medium">{s.item}</div>
                    <div className="text-xs text-muted-foreground">{s.shop}</div>
                  </td>
                  <td className="py-1.5 pr-2 text-xs tabular-nums">
                    {Object.entries(s.sold_per_till)
                      .map(([till, n]) => `${till}: ${n}`)
                      .join(" · ")}
                  </td>
                  <td
                    className={cn(
                      "py-1.5 pr-2 text-right font-semibold tabular-nums",
                      s.oversold ? "text-red-400" : "text-lime-300",
                    )}
                  >
                    {s.crdt_remaining}
                    {s.oversold && " oversold"}
                  </td>
                  <td
                    className={cn(
                      "py-1.5 text-right tabular-nums",
                      s.lww_remaining !== s.crdt_remaining && "text-amber-300 line-through",
                    )}
                  >
                    {s.lww_remaining}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

function Family({ result }: { result: TarczaPassResult }) {
  return (
    <>
      <div className="grid gap-2 sm:grid-cols-3">
        {result.family_checks.map((f) => (
          <FamilyCard key={f.family_code} check={f} />
        ))}
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {result.rosters.map((r) => (
          <div key={r.shelter} className="rounded-lg border p-2.5 text-xs">
            <div className="mb-1 flex items-center justify-between">
              <span className="text-sm font-semibold">{r.shelter}</span>
              <Badge variant="secondary">{r.entrances.length} entrance(s), OR-merged</Badge>
            </div>
            <dl className="grid grid-cols-2 gap-x-3 gap-y-0.5 tabular-nums">
              <dt className="text-muted-foreground">Checked in</dt>
              <dd className="text-right">{r.checked_in}</dd>
              <dt className="text-muted-foreground">Estimated from bits</dt>
              <dd className="text-right">
                {r.estimated_count < 0 ? "saturated" : r.estimated_count}
              </dd>
              <dt className="text-muted-foreground">Filter fill</dt>
              <dd className="text-right">{r.fill_pct}%</dd>
              <dt className="text-muted-foreground">QR payload</dt>
              <dd className="text-right">
                {r.wire_bytes} B {r.wire_encoding} · {r.base45_chars} chars
              </dd>
              <dt className="text-muted-foreground">False positive</dt>
              <dd
                className={cn(
                  "text-right font-semibold",
                  r.measured_fpr_pct > 1 ? "text-red-400" : "text-lime-300",
                )}
              >
                {r.measured_fpr_pct}% (theory {r.theoretical_fpr_pct}%)
              </dd>
            </dl>
          </div>
        ))}
      </div>
    </>
  );
}

function FamilyCard({ check }: { check: FamilyCheck }) {
  const state =
    check.found_in.length === 1 ? "found" : check.found_in.length ? "ambiguous" : "missing";
  const Icon = state === "found" ? ShieldCheck : HelpCircle;
  return (
    <div
      className={cn(
        "flex flex-col gap-1 rounded-lg border-2 p-3",
        state === "found" && "border-lime-400 bg-lime-400/10",
        state === "ambiguous" && "border-amber-400 bg-amber-400/10",
        state === "missing" && "border-foreground/20",
      )}
    >
      <div className="flex items-center gap-2 text-xs text-muted-foreground">
        <Icon className={cn("size-4", state === "found" ? "text-lime-400" : "text-amber-300")} />
        {check.relative}
      </div>
      <p className="text-lg leading-tight font-bold">{check.message}</p>
      <code className="font-mono text-[11px] text-muted-foreground">code {check.family_code}</code>
    </div>
  );
}

function Vouchers({ result }: { result: TarczaPassResult }) {
  return (
    <div className="grid gap-2 sm:grid-cols-2">
      {result.vouchers.map((v) => (
        <div key={v.label} className="flex flex-col gap-1 rounded-lg border p-2.5 text-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="text-sm font-semibold">
              {v.label} · {v.holder}
            </span>
            <Badge variant="secondary">{v.qr_bytes} B</Badge>
          </div>
          <span className="text-muted-foreground">
            {v.category} · {v.value_pln.toFixed(0)} zł · serial {v.serial_hex}
          </span>
          <code className="font-mono text-[11px] break-all text-lime-200/90">{v.qr_base45}</code>
        </div>
      ))}
    </div>
  );
}
