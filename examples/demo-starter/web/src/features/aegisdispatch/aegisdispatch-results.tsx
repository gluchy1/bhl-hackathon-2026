import type { AegisDispatchResult, DispatchRoute, RoadUpdate } from "@/api/generated/api.schemas";
import { Footnote, PanelSection } from "@/components/panel-section";
import { Headline, Stat, StatList } from "@/components/stat";
import type { Phase } from "./aegisdispatch-stage";

function duration(seconds: number) {
  return `${Math.floor(seconds / 60)} min ${seconds % 60} s`;
}

export function AegisDispatchResults({
  result,
  route,
  phase,
  updates,
}: {
  result: AegisDispatchResult;
  route: DispatchRoute | null;
  phase: Phase;
  updates: RoadUpdate[];
}) {
  const roads = new Map(result.map.roads.map((road) => [road.id, road.label]));
  const packet = result.courier;
  return (
    <>
      <PanelSection>
        <Headline
          value={route ? duration(route.seconds) : "Brak trasy"}
          label={route ? "szacowany przejazd" : "w granicach mapy ćwiczenia"}
          detail={
            phase >= 3
              ? `Przed blokadą: ${duration(result.initial_route.seconds)}.`
              : "Trasa przed naniesieniem blokad."
          }
        />
        {route && (
          <p className="text-xs leading-relaxed text-slate-300">
            {route.road_ids.map((id) => roads.get(id)).join(" → ")}
          </p>
        )}
      </PanelSection>
      {phase >= 3 && (
        <PanelSection title="QR Courier · dane bez obrazu QR">
          <StatList>
            <Stat label="Pakiet binarny" value={`${packet.binary_bytes} B`} />
            <Stat label="JSON tych samych wpisów" value={`${packet.json_bytes} B`} />
          </StatList>
          <div className="space-y-2 rounded-lg border border-slate-700 bg-slate-950 p-3 text-xs">
            <div className="space-y-1">
              <p className="text-slate-300">Bajty (hex)</p>
              <code className="break-all text-teal-200">{packet.hex}</code>
            </div>
            <div className="space-y-1">
              <p className="text-slate-300">Base64URL · {packet.base64url.length} znaków</p>
              <code className="break-all text-teal-200">{packet.base64url}</code>
            </div>
          </div>
        </PanelSection>
      )}
      {phase === 4 && (
        <PanelSection title="Konflikt na tablecie">
          {result.receiver_updates.map((local) => {
            const winner = updates.find((update) => update.road_id === local.road_id);
            if (!winner) return null;
            return (
              <div key={local.road_id} className="space-y-1 text-xs">
                <p className="text-sm font-semibold">{roads.get(local.road_id)}</p>
                <p>Tablet: otwarte, wersja {local.clock}.</p>
                <p className="text-rose-200">Po scaleniu: zamknięte, wersja {winner.clock}.</p>
                <p className="text-slate-300">
                  Potwierdzenie patrolu wygrywa z nowszym, niepotwierdzonym wpisem.
                </p>
              </div>
            );
          })}
        </PanelSection>
      )}
      <Footnote method="A* po uproszczonej sieci OSM. Czas wynika z długości odcinków przy 30 km/h, bez ruchu i świateł.">
        Zgłoszenia są częścią ćwiczenia. Pakiet nie jest podpisany; nie używaj go do dyspozycji
        karetek.
      </Footnote>
    </>
  );
}
