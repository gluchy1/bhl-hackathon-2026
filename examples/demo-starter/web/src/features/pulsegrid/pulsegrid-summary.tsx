import type { PulseGridRequest, PulseGridResult } from "@/api/generated/api.schemas";
import {
  SummaryHeadline,
  SummaryRun,
  SummaryStats,
  SummaryVisual,
} from "@/components/demo-summary";
import { cn } from "@/lib/utils";
import { BEACON, hm } from "./format";
import { usePulseGridJob } from "./use-pulsegrid-job";

/** Empty body = the server's default 90 s blackout scenario. */
const DEFAULT_REQUEST: PulseGridRequest = {};

export function PulseGridSummary() {
  const run = usePulseGridJob(DEFAULT_REQUEST, true);
  return (
    <SummaryRun run={run}>{(result) => <PulseGridSummaryResult result={result} />}</SummaryRun>
  );
}

function PulseGridSummaryResult({ result }: { result: PulseGridResult }) {
  const before = BEACON[result.beacon_before];
  const after = BEACON[result.beacon_after];
  const bars = [
    { label: "No action", min: result.ttz_before_min },
    { label: "Shed plan", min: result.ttz_plan_min },
    { label: "Tablet merge", min: result.ttz_merged_min },
    { label: "Re-plan", min: result.ttz_replan_min },
  ];
  const max = Math.max(...bars.map((b) => b.min), result.target_min ?? 0, 1);
  const target = result.target_min;
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-2">
        <SummaryHeadline
          value={hm(result.ttz_replan_min)}
          label={`fuel left vs ETA ${hm(result.eta_min)}`}
        />
        <div className="flex items-center gap-1.5 text-[11px] font-semibold">
          <span className={cn("rounded px-1.5 py-0.5", before.tone)}>{before.label}</span>
          <span aria-hidden>→</span>
          <span className={cn("rounded px-1.5 py-0.5", after.tone)}>{after.label}</span>
        </div>
      </div>
      <SummaryStats
        stats={[
          {
            label: "Reports filtered",
            value: `${result.reports_filtered}/${result.reports_total}`,
          },
          { label: "Route", value: `${result.route.km} km` },
          { label: "Load", value: `${result.load_kw_before}→${result.load_kw_replan} kW` },
          { label: "Packets", value: `${result.total_packet_bytes} B` },
        ]}
      />
      <SummaryVisual label="Time-to-Zero at each step vs convoy target">
        <ul className="relative flex flex-col gap-1">
          {bars.map((bar) => (
            <li key={bar.label} className="flex items-center gap-2 text-[11px]">
              <span className="w-20 shrink-0 text-muted-foreground">{bar.label}</span>
              <span className="relative h-3 flex-1 rounded-sm bg-muted/40">
                <span
                  className={cn(
                    "absolute inset-y-0 left-0 rounded-sm",
                    target != null && bar.min >= target ? "bg-emerald-400" : "bg-rose-400",
                  )}
                  style={{ width: `${(bar.min / max) * 100}%` }}
                />
                {target != null && (
                  <span
                    className="absolute -inset-y-0.5 w-0.5 bg-white"
                    style={{ left: `${(target / max) * 100}%` }}
                  />
                )}
              </span>
              <span className="w-12 shrink-0 text-right tabular-nums">{hm(bar.min)}</span>
            </li>
          ))}
        </ul>
        <figcaption className="mt-1 text-[11px] text-muted-foreground">
          White line = convoy ETA + safety margin ({hm(target)})
        </figcaption>
      </SummaryVisual>
    </>
  );
}
