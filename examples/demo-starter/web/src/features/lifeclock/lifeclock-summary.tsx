import type { LifeClockRequest, LifeClockResult } from "@/api/generated/api.schemas";
import {
  SummaryHeadline,
  SummaryRun,
  SummaryStats,
  SummaryVisual,
} from "@/components/demo-summary";
import { hm } from "./format";
import { SurvivalChart } from "./survival-chart";
import { useLifeClockJob } from "./use-lifeclock-job";

/** Empty body = the server's default 90 s scenario. */
const DEFAULT_REQUEST: LifeClockRequest = {};

export function LifeClockSummary() {
  const run = useLifeClockJob(DEFAULT_REQUEST, true);
  return (
    <SummaryRun run={run}>{(result) => <LifeClockSummaryResult result={result} />}</SummaryRun>
  );
}

function LifeClockSummaryResult({ result }: { result: LifeClockResult }) {
  const { baseline, optimized, plan, alert, payload } = result;
  return (
    <>
      <SummaryHeadline
        value={hm(optimized.ttz_min)}
        label="OIOM Time-to-Zero after load shedding"
      />
      <SummaryStats
        stats={[
          { label: "Before plan", value: hm(baseline.ttz_min) },
          { label: "Convoy ETA", value: hm(alert.eta_after_min) },
          { label: "Extension", value: `+${hm(plan.extension_min)}` },
          { label: "QR payload", value: `${payload.size_bytes} B` },
        ]}
      />
      <SummaryVisual label="Fuel over time, before and after the plan">
        <SurvivalChart
          series={[
            { scenario: baseline, label: "No action", tone: "red" },
            { scenario: optimized, label: "Shedding plan", tone: "emerald" },
          ]}
          etas={[{ min: alert.eta_after_min, label: "Convoy" }]}
        />
      </SummaryVisual>
    </>
  );
}
