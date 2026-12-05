import { ExamplePicker } from "@/components/example-picker";
import { PanelSection } from "@/components/panel-section";
import { DISPATCH_PRESETS } from "./presets";
import type { DispatchSearch } from "./search";

export function AegisDispatchForm({
  search,
  onChange,
}: {
  search: DispatchSearch;
  onChange: (patch: Partial<DispatchSearch>) => void;
}) {
  return (
    <>
      <ExamplePicker
        examples={DISPATCH_PRESETS}
        isSelected={(preset) => search.scenario === preset.scenario}
        onSelect={(preset) =>
          onChange({ scenario: preset.scenario, burst: preset.burst, run: false })
        }
      />
      <PanelSection title="Napływ zgłoszeń">
        <label className="flex flex-col gap-2 text-sm" htmlFor="dispatch-burst">
          Zgłoszenia o rzekomej blokadzie objazdu: {search.burst}
          <input
            id="dispatch-burst"
            className="accent-amber-400"
            type="range"
            min={4}
            max={60}
            value={search.burst}
            onChange={(event) => onChange({ burst: event.currentTarget.valueAsNumber, run: false })}
          />
        </label>
      </PanelSection>
      <p className="text-xs text-muted-foreground">
        Rozpocznij z dostępem do serwera. Po załadowaniu ćwiczenia trasy i wymiana pakietu działają
        w tej karcie bez sieci.
      </p>
    </>
  );
}
