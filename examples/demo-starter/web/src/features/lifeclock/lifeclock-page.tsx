import { useNavigate, useSearch } from "@tanstack/react-router";
import { Play } from "lucide-react";
import { useMemo } from "react";
import { DemoPage } from "@/components/demo-page";
import { RunAction } from "@/components/run-action";
import { LifeClockForm } from "./lifeclock-form";
import { LifeClockResults } from "./lifeclock-results";
import { LifeClockStage } from "./lifeclock-stage";
import type { LifeClockSearch } from "./search";
import { useLifeClockJob } from "./use-lifeclock-job";

export function LifeClockPage() {
  const search = useSearch({ from: "/lifeclock" });
  const navigate = useNavigate({ from: "/lifeclock" });

  const updateSearch = (patch: Partial<LifeClockSearch>) => {
    void navigate({ search: (prev) => ({ ...prev, ...patch }), replace: true });
  };

  const request = useMemo(
    () => ({
      fuel_l: search.fuelL,
      battery_kwh: search.batteryKwh,
      convoy_eta_min: search.convoyEtaMin,
      alert_delay_min: search.alertDelayMin,
      alert_sources: search.alertSources,
      safety_margin_min: search.safetyMarginMin,
      pool_l: search.poolL,
      oiom_reserve_l: search.oiomReserveL,
      machine_reserve_l: search.machineReserveL,
      machine_written_after_s: search.machineWrittenAfterS,
    }),
    [search],
  );

  const run = useLifeClockJob(request, search.run);
  const result = search.run ? run.job?.result : undefined;

  return (
    <DemoPage
      badge="Offline · CRDT · QR"
      intro="Hospital survival twin: Time-to-Zero beacon, verified convoy delay, load-shedding plan and two-tablet fuel sync."
      setup={<LifeClockForm search={search} onChange={updateSearch} />}
      action={
        <RunAction
          run={run}
          started={search.run}
          onStart={() => updateSearch({ run: true })}
          icon={Play}
          labels={{ idle: "Run 90 s scenario", running: "Simulating…", done: "Scenario complete" }}
        />
      }
      results={result ? <LifeClockResults result={result} /> : undefined}
    >
      <LifeClockStage result={result} />
    </DemoPage>
  );
}
