import { useNavigate, useSearch } from "@tanstack/react-router";
import { HeartPulse } from "lucide-react";
import { useMemo } from "react";
import { DemoPage } from "@/components/demo-page";
import { RunAction } from "@/components/run-action";
import { PulseGridForm } from "./pulsegrid-form";
import { PulseGridResults } from "./pulsegrid-results";
import { PulseGridStage } from "./pulsegrid-stage";
import type { PulseGridSearch } from "./search";
import { usePulseGridJob } from "./use-pulsegrid-job";

export function PulseGridPage() {
  const search = useSearch({ from: "/pulsegrid" });
  const navigate = useNavigate({ from: "/pulsegrid" });

  const updateSearch = (patch: Partial<PulseGridSearch>) => {
    void navigate({ search: (prev) => ({ ...prev, ...patch }), replace: true });
  };

  const request = useMemo(
    () => ({
      scenario: search.scenario,
      fuel_l: search.fuelL,
      dispatch_delay_min: search.dispatchDelayMin,
      safety_margin_min: search.safetyMarginMin,
      trust_threshold: search.trustThreshold,
    }),
    [
      search.scenario,
      search.fuelL,
      search.dispatchDelayMin,
      search.safetyMarginMin,
      search.trustThreshold,
    ],
  );

  const run = usePulseGridJob(request, search.run);
  const result = search.run ? run.job?.result : undefined;

  return (
    <DemoPage
      badge="Offline · CRDT · QR"
      intro="Hospital survival beacon + trust-filtered alerts + offline convoy routing, synced between tablets in QR-sized binary packets."
      setup={<PulseGridForm search={search} onChange={updateSearch} />}
      action={
        <RunAction
          run={run}
          started={search.run}
          onStart={() => updateSearch({ run: true })}
          icon={HeartPulse}
          labels={{
            idle: "Run 90 s scenario",
            running: "Planning…",
            done: "Plan synced",
          }}
        />
      }
      results={result ? <PulseGridResults result={result} /> : undefined}
    >
      <PulseGridStage result={result} />
    </DemoPage>
  );
}
