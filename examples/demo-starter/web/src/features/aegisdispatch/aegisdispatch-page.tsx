import { useNavigate, useSearch } from "@tanstack/react-router";
import { Download } from "lucide-react";
import { useEffect, useState } from "react";
import type { AegisDispatchResult } from "@/api/generated/api.schemas";
import { DemoPage } from "@/components/demo-page";
import { RunAction } from "@/components/run-action";
import { AegisDispatchForm } from "./aegisdispatch-form";
import { AegisDispatchResults } from "./aegisdispatch-results";
import { AegisDispatchStage, type Phase } from "./aegisdispatch-stage";
import { decodeCourier, findRoute, mergeUpdates } from "./offline";
import type { DispatchSearch } from "./search";
import { useAegisDispatchJob } from "./use-aegisdispatch-job";

type Session = { result: AegisDispatchResult; phase: Phase };
const NEXT: Record<Phase, Phase> = { 0: 1, 1: 2, 2: 3, 3: 4, 4: 4 };

function readSession(key: string): Session | null {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return null;
    const session = JSON.parse(raw) as Session;
    return session?.result?.map && Object.hasOwn(NEXT, session.phase) ? session : null;
  } catch {
    return null;
  }
}

export function AegisDispatchPage() {
  const search = useSearch({ from: "/aegisdispatch" });
  const navigate = useNavigate({ from: "/aegisdispatch" });
  const key = `bhl:aegisdispatch:v1:${search.scenario}:${search.burst}`;

  function onChange(patch: Partial<DispatchSearch>) {
    void navigate({ search: (previous) => ({ ...previous, ...patch }), replace: true });
  }

  return <DispatchRun key={key} storageKey={key} search={search} onChange={onChange} />;
}

function DispatchRun({
  storageKey,
  search,
  onChange,
}: {
  storageKey: string;
  search: DispatchSearch;
  onChange: (patch: Partial<DispatchSearch>) => void;
}) {
  const [session, setSession] = useState(() => readSession(storageKey));
  const run = useAegisDispatchJob(
    { scenario: search.scenario, burst_reports: search.burst },
    search.run && !session,
  );
  const result = search.run ? (session?.result ?? run.job?.result) : null;
  const phase = session?.phase ?? 0;
  useEffect(() => {
    if (!result) return;
    try {
      localStorage.setItem(storageKey, JSON.stringify({ result, phase }));
    } catch {
      // Storage can be disabled. Held state still works until the tab closes.
    }
  }, [storageKey, result, phase]);

  const updates =
    !result || phase < 3
      ? []
      : phase === 3
        ? result.dispatch_updates
        : mergeUpdates(
            result.receiver_updates,
            decodeCourier(result.courier.base64url, result.map.roads),
          );
  const route = result ? findRoute(result.map, updates) : null;

  return (
    <DemoPage
      badge="Powiśle · ćwiczenie"
      intro="Oceń zgłoszenia i przekaż blokadę karetce w trakcie awarii łączności."
      setup={<AegisDispatchForm search={search} onChange={onChange} />}
      action={
        result ? (
          <p className="text-sm text-slate-300">Ćwiczenie gotowe w tej karcie.</p>
        ) : (
          <RunAction
            run={run}
            started={search.run}
            onStart={() => onChange({ run: true })}
            icon={Download}
            labels={{
              idle: "Załaduj ćwiczenie",
              running: "Ładuję ćwiczenie…",
              done: "Ćwiczenie gotowe",
            }}
          />
        )
      }
      results={
        result ? (
          <AegisDispatchResults result={result} route={route} phase={phase} updates={updates} />
        ) : undefined
      }
    >
      <AegisDispatchStage
        result={result}
        route={route}
        updates={updates}
        phase={phase}
        onAdvance={() => {
          if (result) setSession({ result, phase: NEXT[phase] });
        }}
        onReset={() => {
          if (result) setSession({ result, phase: 0 });
        }}
      />
    </DemoPage>
  );
}
