import { ArrowRight, Radio, Route as RouteIcon, ShieldCheck, WifiOff } from "lucide-react";
import type { AegisDispatchResult, DispatchRoute, RoadUpdate } from "@/api/generated/api.schemas";
import { Button } from "@/components/ui/button";
import { DispatchMapView } from "./dispatch-map";

export type Phase = 0 | 1 | 2 | 3 | 4;

const STEPS = [
  {
    button: "Przejdź do trybu offline",
    detail: "Obie kopie mapy są gotowe do ćwiczenia.",
    icon: WifiOff,
  },
  {
    button: "Pokaż ocenę zgłoszeń",
    detail: "Łączność odcięta w ćwiczeniu. Dyspozytor ma zgłoszenia i mapę w tej karcie.",
    icon: ShieldCheck,
  },
  {
    button: "Zastosuj potwierdzone blokady",
    detail: "Wstrzymane zgłoszenia czekają na weryfikację. Nie zmienią trasy.",
    icon: RouteIcon,
  },
  {
    button: "Przekaż pakiet na tablet",
    detail: "Tablet karetki wciąż ma wcześniejszą trasę. Przekaż mu blokady bez sieci.",
    icon: Radio,
  },
] as const;

export function AegisDispatchStage({
  result,
  route,
  updates,
  phase,
  onAdvance,
  onReset,
}: {
  result?: AegisDispatchResult | null;
  route: DispatchRoute | null;
  updates: RoadUpdate[];
  phase: Phase;
  onAdvance: () => void;
  onReset: () => void;
}) {
  const step = phase === 4 ? undefined : STEPS[phase];
  const Icon = step?.icon ?? ShieldCheck;

  return (
    <div className="flex flex-col gap-4">
      <header className="space-y-2">
        <p className="text-xs font-semibold tracking-widest text-amber-300 uppercase">
          Dyspozytornia · Warszawa / Powiśle
        </p>
        <h2 className="font-heading text-2xl font-semibold">Karetka na Powiślu</h2>
        <p className="text-sm text-slate-300">
          The Tides → dawny Szpital Solec. Ćwiczenie na dwóch korytarzach, nie nawigacja.
        </p>
      </header>

      {!result ? (
        <p className="rounded-xl border border-slate-700 bg-slate-950 p-4 text-sm">
          Kliknij "Załaduj ćwiczenie" w panelu bocznym. Załadujesz mapę, zgłoszenia i stan tabletu
          karetki.
        </p>
      ) : (
        <>
          <div className="space-y-3 rounded-xl border border-amber-800/80 bg-amber-950/30 p-3">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="font-semibold text-amber-200">
                {phase > 0 ? "Offline · ćwiczenie" : "Pakiet załadowany"}
              </span>
              <span className="text-slate-300">{phase} / 4</span>
            </div>
            <p className="text-sm" role="status">
              {step?.detail ?? "Tablet przyjął pakiet, rozstrzygnął konflikt i przeliczył trasę."}
            </p>
            {step ? (
              <Button className="w-full sm:w-auto" size="lg" onClick={onAdvance}>
                <Icon /> {step.button}
              </Button>
            ) : (
              <Button variant="outline" onClick={onReset}>
                Powtórz ćwiczenie
              </Button>
            )}
          </div>

          <div className="space-y-2">
            <p className="flex items-center gap-2 text-sm font-medium">
              <ArrowRight className="size-4 text-teal-300" />
              {phase === 4 ? "Widok tabletu karetki" : "Widok dyspozytorni"}
            </p>
            {!route && (
              <p
                className="rounded-lg border border-rose-400/50 px-3 py-2 text-sm text-rose-200"
                role="alert"
              >
                Brak przejazdu w granicach mapy ćwiczenia.
              </p>
            )}
            <DispatchMapView graph={result.map} route={route} updates={updates} />
          </div>

          {phase >= 2 && (
            <section aria-label="Ocena zgłoszeń" className="space-y-2">
              <h3 className="text-sm font-semibold">
                Ocena zgłoszeń · {result.reports_received} wpisów
              </h3>
              {result.clusters.map((cluster, index) => (
                <div
                  key={`${cluster.road_id}-${index}`}
                  className="rounded-lg border border-slate-700 p-3"
                >
                  <p
                    className={`text-xs font-semibold ${cluster.confirmed ? "text-rose-200" : "text-amber-200"}`}
                  >
                    {cluster.confirmed ? "Potwierdzona blokada" : "Wstrzymane · do weryfikacji"}
                  </p>
                  <p className="mt-1 text-sm font-medium">
                    {result.map.roads.find((road) => road.id === cluster.road_id)?.label}
                  </p>
                  <p className="mt-1 text-xs text-slate-300">
                    {cluster.report_count} zgłosz. · {cluster.unique_sources} źródeł ·{" "}
                    {cluster.duplicates} powtórz.
                  </p>
                  <p className="mt-1 text-xs text-slate-300">
                    {cluster.field_verified ? "Potwierdzenie patrolu. " : ""}
                    {cluster.burst_sources > 0
                      ? `Odjęte źródła z serii: ${cluster.burst_sources}. `
                      : ""}
                    Wynik {cluster.score}, próg 3.
                  </p>
                </div>
              ))}
            </section>
          )}
        </>
      )}
    </div>
  );
}
