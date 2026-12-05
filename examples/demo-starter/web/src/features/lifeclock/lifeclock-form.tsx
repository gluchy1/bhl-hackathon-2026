import { ExamplePicker } from "@/components/example-picker";
import { Field } from "@/components/field";
import { PanelSection } from "@/components/panel-section";
import { Input } from "@/components/ui/input";
import { hm } from "./format";
import { LIFECLOCK_PRESETS, type LifeClockPreset } from "./presets";
import type { LifeClockSearch } from "./search";

type NumericKey = Exclude<keyof LifeClockSearch, "run">;

function NumberField({
  id,
  label,
  hint,
  field,
  search,
  min,
  max,
  onChange,
}: {
  id: string;
  label: string;
  hint?: string;
  field: NumericKey;
  search: LifeClockSearch;
  min: number;
  max: number;
  onChange: (patch: Partial<LifeClockSearch>) => void;
}) {
  return (
    <Field label={label} htmlFor={id} hint={hint}>
      <Input
        id={id}
        type="number"
        inputMode="numeric"
        min={min}
        max={max}
        value={search[field]}
        onChange={(e) => {
          const parsed = Number(e.target.value);
          if (e.target.value !== "" && Number.isFinite(parsed)) {
            onChange({ [field]: Math.min(max, Math.max(min, parsed)), run: false });
          }
        }}
      />
    </Field>
  );
}

export function LifeClockForm({
  search,
  onChange,
}: {
  search: LifeClockSearch;
  onChange: (patch: Partial<LifeClockSearch>) => void;
}) {
  const select = (preset: LifeClockPreset) => onChange({ ...preset.values, run: false });
  const common = { search, onChange };
  return (
    <>
      <ExamplePicker
        examples={LIFECLOCK_PRESETS}
        isSelected={(p) =>
          (Object.keys(p.values) as NumericKey[]).every((k) => p.values[k] === search[k])
        }
        onSelect={select}
      />

      <PanelSection title="Facility power">
        <NumberField
          id="lc-fuel"
          label="Diesel (L)"
          field="fuelL"
          min={20}
          max={20000}
          {...common}
        />
        <NumberField
          id="lc-batt"
          label="UPS (kWh)"
          hint="Carries Group 2 only (OIOM / OR)"
          field="batteryKwh"
          min={1}
          max={2000}
          {...common}
        />
      </PanelSection>

      <PanelSection title="Convoy & road alert">
        <NumberField
          id="lc-eta"
          label="Convoy ETA (min)"
          hint={hm(search.convoyEtaMin)}
          field="convoyEtaMin"
          min={30}
          max={4320}
          {...common}
        />
        <NumberField
          id="lc-delay"
          label="Alert delay (min)"
          hint={`+${hm(search.alertDelayMin)} if verified`}
          field="alertDelayMin"
          min={0}
          max={2880}
          {...common}
        />
        <NumberField
          id="lc-src"
          label="Reports"
          hint="2+ independent reports verify the alert"
          field="alertSources"
          min={0}
          max={10}
          {...common}
        />
        <NumberField
          id="lc-margin"
          label="Margin (min)"
          hint="Buffer beyond ETA the plan must keep"
          field="safetyMarginMin"
          min={0}
          max={1440}
          {...common}
        />
      </PanelSection>

      <PanelSection title="Offline fuel reservations">
        <NumberField id="lc-pool" label="Pool (L)" field="poolL" min={0} max={60000} {...common} />
        <NumberField
          id="lc-oiom"
          label="OIOM asks (L)"
          field="oiomReserveL"
          min={0}
          max={60000}
          {...common}
        />
        <NumberField
          id="lc-mach"
          label="Maszynownia (L)"
          field="machineReserveL"
          min={0}
          max={60000}
          {...common}
        />
        <NumberField
          id="lc-skew"
          label="Written +s"
          hint="Seconds after OIOM: the later write wins naive LWW"
          field="machineWrittenAfterS"
          min={0}
          max={600}
          {...common}
        />
      </PanelSection>
    </>
  );
}
