import { ExamplePicker } from "@/components/example-picker";
import { Field, Segmented } from "@/components/field";
import { PanelSection } from "@/components/panel-section";
import { Input } from "@/components/ui/input";
import { TARCZAPASS_PRESETS, type TarczaPassPreset } from "./presets";
import type { TarczaPassSearch } from "./search";

const SCENARIOS = [
  ["blackout_90s", "90 s story"],
  ["double_spend_burst", "Burst attack"],
] as const;

type NumericKey = Exclude<keyof TarczaPassSearch, "scenario" | "run">;

const NUMBER_FIELDS: readonly {
  key: NumericKey;
  label: string;
  min: number;
  max: number;
  hint: string;
}[] = [
  { key: "insulinStock", label: "Insulin stock", min: 0, max: 500, hint: "Vials before blackout" },
  { key: "floorLimit", label: "Offline limit", min: 50, max: 5000, hint: "zł per till offline" },
  { key: "evacSzkola", label: "Szkoła nr 4", min: 0, max: 5000, hint: "Evacuees checked in" },
  { key: "evacHala", label: "Hala OSiR", min: 0, max: 5000, hint: "Evacuees checked in" },
  { key: "bloomBytes", label: "Bloom size", min: 128, max: 4096, hint: "Bytes per shelter" },
  { key: "bloomHashes", label: "Bloom k", min: 1, max: 16, hint: "Hash functions" },
];

const PRESET_KEYS = ["scenario", ...NUMBER_FIELDS.map((f) => f.key)] as const;

export function TarczaPassForm({
  search,
  onChange,
}: {
  search: TarczaPassSearch;
  onChange: (patch: Partial<TarczaPassSearch>) => void;
}) {
  const selectPreset = ({ name: _n, caption: _c, ...values }: TarczaPassPreset) => {
    onChange({ ...values, run: false });
  };

  return (
    <>
      <ExamplePicker
        examples={TARCZAPASS_PRESETS}
        isSelected={(p) => PRESET_KEYS.every((key) => p[key] === search[key])}
        onSelect={selectPreset}
      />

      <PanelSection title="Scenario">
        <Field label="Story">
          <Segmented
            label="Scenario"
            value={search.scenario}
            options={SCENARIOS}
            onChange={(scenario) => onChange({ scenario, run: false })}
          />
        </Field>
        {NUMBER_FIELDS.map((f) => (
          <Field key={f.key} label={f.label} htmlFor={`tp-${f.key}`} hint={f.hint}>
            <Input
              id={`tp-${f.key}`}
              type="number"
              min={f.min}
              max={f.max}
              value={search[f.key]}
              onChange={(e) => {
                const parsed = Number.parseInt(e.target.value, 10);
                if (!Number.isNaN(parsed)) {
                  onChange({ [f.key]: Math.min(f.max, Math.max(f.min, parsed)), run: false });
                }
              }}
            />
          </Field>
        ))}
      </PanelSection>
    </>
  );
}
