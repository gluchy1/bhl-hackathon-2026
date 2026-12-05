import { useNavigate, useSearch } from "@tanstack/react-router";
import { PlaneTakeoff } from "lucide-react";
import { useMemo } from "react";
import { DemoPage } from "@/components/demo-page";
import { RunAction } from "@/components/run-action";
import type { TarczaPassSearch } from "./search";
import { TarczaPassForm } from "./tarczapass-form";
import { TarczaPassResults } from "./tarczapass-results";
import { TarczaPassStage } from "./tarczapass-stage";
import { useTarczaPassJob } from "./use-tarczapass-job";

export function TarczaPassPage() {
  const search = useSearch({ from: "/tarczapass" });
  const navigate = useNavigate({ from: "/tarczapass" });

  const updateSearch = (patch: Partial<TarczaPassSearch>) => {
    void navigate({ search: (prev) => ({ ...prev, ...patch }), replace: true });
  };

  const request = useMemo(
    () => ({
      scenario: search.scenario,
      insulin_stock: search.insulinStock,
      offline_floor_limit_pln: search.floorLimit,
      evacuees_szkola: search.evacSzkola,
      evacuees_hala: search.evacHala,
      bloom_bytes: search.bloomBytes,
      bloom_hashes: search.bloomHashes,
    }),
    [
      search.scenario,
      search.insulinStock,
      search.floorLimit,
      search.evacSzkola,
      search.evacHala,
      search.bloomBytes,
      search.bloomHashes,
    ],
  );

  const run = useTarczaPassJob(request, search.run);
  const result = search.run ? run.job?.result : undefined;

  return (
    <DemoPage
      badge="Airplane mode · Ed25519 · CRDT"
      intro="One offline citizen pass: bank-signed vouchers pay for insulin and fuel with no network, and the same QR checks you into a shelter so family can find you without exposing PII."
      setup={<TarczaPassForm search={search} onChange={updateSearch} />}
      action={
        <RunAction
          run={run}
          started={search.run}
          onStart={() => updateSearch({ run: true })}
          icon={PlaneTakeoff}
          labels={{
            idle: "Cut the network & replay",
            running: "Replaying blackout…",
            done: "Blackout replayed",
          }}
        />
      }
      results={result ? <TarczaPassResults result={result} /> : undefined}
    >
      <TarczaPassStage result={result} />
    </DemoPage>
  );
}
