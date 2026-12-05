import type { TarczaPassRequest, TarczaPassResult } from "@/api/generated/api.schemas";
import {
  SummaryHeadline,
  SummaryRun,
  SummaryStats,
  SummaryVisual,
} from "@/components/demo-summary";
import { cn } from "@/lib/utils";
import { useTarczaPassJob } from "./use-tarczapass-job";

/** Empty body = the server's default 90 s blackout scenario. */
const DEFAULT_REQUEST: TarczaPassRequest = {};

export function TarczaPassSummary() {
  const run = useTarczaPassJob(DEFAULT_REQUEST, true);
  return (
    <SummaryRun run={run}>{(result) => <TarczaPassSummaryResult result={result} />}</SummaryRun>
  );
}

function TarczaPassSummaryResult({ result }: { result: TarczaPassResult }) {
  const accepted = result.pos_events.filter((e) => e.decision === "accepted").length;
  const savings = 100 - (result.total_sync_bytes / Math.max(result.total_json_bytes, 1)) * 100;
  return (
    <>
      <SummaryHeadline
        value={`${result.merchants_unpaid} unpaid`}
        label={`merchants after reconnect (naive sync: ${result.baseline_merchants_unpaid})`}
      />
      <SummaryStats
        stats={[
          { label: "Offline sales", value: `${accepted}/${result.pos_events.length}` },
          { label: "Double spends caught", value: result.double_spends_caught },
          { label: "Forgeries blocked", value: result.forgeries_blocked },
          { label: "Sync vs JSON", value: `−${savings.toFixed(0)}%` },
        ]}
      />
      <SummaryVisual label="Offline POS decisions">
        <ol className="flex flex-wrap gap-1">
          {result.pos_events.map((e, i) => (
            <li
              key={i}
              title={`${e.clock} ${e.shop}: ${e.item} — ${e.decision}`}
              className={cn(
                "h-5 min-w-5 flex-1 rounded-sm",
                e.decision === "accepted" ? "bg-lime-400/80" : "bg-red-500/80",
              )}
            />
          ))}
        </ol>
        <figcaption className="mt-1 text-[11px] text-muted-foreground">
          Each tile = one offline till decision (green accepted, red rejected)
        </figcaption>
      </SummaryVisual>
    </>
  );
}
