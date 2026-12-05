import { useNavigate, useSearch } from "@tanstack/react-router";
import { Play } from "lucide-react";
import { useMemo } from "react";
import { DemoPage } from "@/components/demo-page";
import { RunAction } from "@/components/run-action";
import { SampleForm } from "./sample-form";
import { SampleResults } from "./sample-results";
import { SampleStage } from "./sample-stage";
import type { SampleSearch } from "./search";
import { useSampleJob } from "./use-sample-job";

export function SamplePage() {
  const search = useSearch({ from: "/sample" });
  const navigate = useNavigate({ from: "/sample" });

  const updateSearch = (patch: Partial<SampleSearch>) => {
    void navigate({
      search: (prev) => ({ ...prev, ...patch }),
      replace: true,
    });
  };

  const request = useMemo(
    () => ({
      text: search.text,
      mode: search.mode,
      min_word_length: search.minWordLength,
    }),
    [search.text, search.mode, search.minWordLength],
  );

  const invalid = search.text.trim().length < 3;
  const run = useSampleJob(request, search.run && !invalid);
  const result = search.run ? run.job?.result : undefined;

  return (
    <DemoPage
      badge="Offline · Local Cache"
      intro="Analyze text density and top terms via a background FastAPI job with disk caching."
      setup={<SampleForm search={search} onChange={updateSearch} />}
      action={
        <RunAction
          run={run}
          started={search.run}
          disabled={invalid}
          onStart={() => updateSearch({ run: true })}
          icon={Play}
          labels={{
            idle: "Run analysis",
            running: "Analyzing…",
            done: "Analysis complete",
          }}
        />
      }
      results={result ? <SampleResults result={result} /> : undefined}
    >
      <SampleStage result={result} />
    </DemoPage>
  );
}
