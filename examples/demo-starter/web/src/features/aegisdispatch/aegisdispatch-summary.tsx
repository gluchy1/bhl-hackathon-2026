import type { AegisDispatchRequest, AegisDispatchResult } from "@/api/generated/api.schemas";
import {
  SummaryHeadline,
  SummaryRun,
  SummaryStats,
  SummaryVisual,
} from "@/components/demo-summary";
import { DispatchMapView } from "./dispatch-map";
import { useAegisDispatchJob } from "./use-aegisdispatch-job";

/** Empty body = the server's default flood exercise. */
const DEFAULT_REQUEST: AegisDispatchRequest = {};

const duration = (seconds: number) => `${Math.floor(seconds / 60)} min ${seconds % 60} s`;

export function AegisDispatchSummary() {
  const run = useAegisDispatchJob(DEFAULT_REQUEST, true);
  return (
    <SummaryRun run={run}>{(result) => <AegisDispatchSummaryResult result={result} />}</SummaryRun>
  );
}

function AegisDispatchSummaryResult({ result }: { result: AegisDispatchResult }) {
  const route = result.dispatch_route;
  const confirmed = result.clusters.filter((c) => c.confirmed).length;
  const ignored = result.clusters.length - confirmed;
  return (
    <>
      <SummaryHeadline
        value={route ? duration(route.seconds) : "Brak trasy"}
        label={`objazd do szpitala (przed blokadą: ${duration(result.initial_route.seconds)})`}
      />
      <SummaryStats
        stats={[
          { label: "Zgłoszenia", value: result.reports_received },
          { label: "Blokady potwierdzone", value: confirmed },
          { label: "Odrzucone klastry", value: ignored },
          { label: "Pakiet QR", value: `${result.courier.binary_bytes} B` },
        ]}
      />
      <SummaryVisual label="Mapa objazdu">
        <DispatchMapView graph={result.map} route={route} updates={result.dispatch_updates} />
      </SummaryVisual>
    </>
  );
}
