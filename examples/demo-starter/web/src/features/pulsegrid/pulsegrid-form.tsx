import { ExamplePicker } from "@/components/example-picker";
import { Field, Segmented } from "@/components/field";
import { PanelSection } from "@/components/panel-section";
import { Input } from "@/components/ui/input";
import { PULSEGRID_PRESETS, type PulseGridPreset } from "./presets";
import type { PulseGridSearch } from "./search";

const SCENARIOS = [
  ["blackout_90s", "Story"],
  ["spam_wave", "Spam"],
  ["citizen_only_flood", "Citizen"],
  ["quiet_night", "Quiet"],
] as const;

type NumericKey = "fuelL" | "dispatchDelayMin" | "safetyMarginMin" | "trustThreshold";

const NUMBERS: readonly {
  key: NumericKey;
  label: string;
  hint: string;
  min: number;
  max: number;
  step: number;
}[] = [
  { key: "fuelL", label: "Diesel (L)", hint: "Main tank right now", min: 0, max: 50000, step: 10 },
  {
    key: "dispatchDelayMin",
    label: "Convoy delay",
    hint: "Minutes before the tanker leaves the depot",
    min: 0,
    max: 2880,
    step: 15,
  },
  {
    key: "safetyMarginMin",
    label: "Margin (min)",
    hint: "Fuel must outlast the ETA by this much",
    min: 0,
    max: 600,
    step: 15,
  },
  {
    key: "trustThreshold",
    label: "Trust ≥",
    hint: "Score needed to block a road (citizen 0.25, police 0.9, sensor 1.0)",
    min: 0.1,
    max: 10,
    step: 0.05,
  },
];

export function PulseGridForm({
  search,
  onChange,
}: {
  search: PulseGridSearch;
  onChange: (patch: Partial<PulseGridSearch>) => void;
}) {
  const selectPreset = (p: PulseGridPreset) =>
    onChange({
      scenario: p.scenario,
      fuelL: p.fuelL,
      dispatchDelayMin: p.dispatchDelayMin,
      safetyMarginMin: p.safetyMarginMin,
      trustThreshold: p.trustThreshold,
      run: false,
    });

  return (
    <>
      <ExamplePicker
        examples={PULSEGRID_PRESETS}
        isSelected={(p) =>
          p.scenario === search.scenario &&
          p.fuelL === search.fuelL &&
          p.dispatchDelayMin === search.dispatchDelayMin &&
          p.safetyMarginMin === search.safetyMarginMin &&
          p.trustThreshold === search.trustThreshold
        }
        onSelect={selectPreset}
      />

      <PanelSection title="Scenario">
        <Field label="Field reports">
          <Segmented
            label="Field report scenario"
            value={search.scenario}
            options={SCENARIOS}
            onChange={(scenario) => onChange({ scenario, run: false })}
          />
        </Field>
        {NUMBERS.map((n) => (
          <Field key={n.key} label={n.label} htmlFor={`pg-${n.key}`} hint={n.hint}>
            <Input
              id={`pg-${n.key}`}
              type="number"
              inputMode="decimal"
              min={n.min}
              max={n.max}
              step={n.step}
              value={search[n.key]}
              onChange={(e) => {
                const parsed = Number.parseFloat(e.target.value);
                if (!Number.isNaN(parsed)) {
                  onChange({ [n.key]: Math.min(n.max, Math.max(n.min, parsed)), run: false });
                }
              }}
            />
          </Field>
        ))}
      </PanelSection>
    </>
  );
}
