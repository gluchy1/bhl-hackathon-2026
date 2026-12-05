import { ExamplePicker } from "@/components/example-picker";
import { Field, Segmented } from "@/components/field";
import { PanelSection } from "@/components/panel-section";
import { Input } from "@/components/ui/input";
import { SAMPLE_PRESETS, type SamplePreset } from "./presets";
import type { SampleSearch } from "./search";

const MODES = [
  ["quick", "Quick"],
  ["detailed", "Detailed"],
] as const;

export function SampleForm({
  search,
  onChange,
}: {
  search: SampleSearch;
  onChange: (patch: Partial<SampleSearch>) => void;
}) {
  const selectPreset = (preset: SamplePreset) => {
    onChange({
      text: preset.text,
      mode: preset.mode,
      minWordLength: preset.minWordLength,
      run: false,
    });
  };

  const textError =
    search.text.trim().length < 3 ? "Enter at least 3 characters to run." : undefined;

  return (
    <>
      <ExamplePicker
        examples={SAMPLE_PRESETS}
        isSelected={(p) =>
          p.text === search.text &&
          p.mode === search.mode &&
          p.minWordLength === search.minWordLength
        }
        onSelect={selectPreset}
      />

      <PanelSection title="Parameters">
        <div className="flex flex-col gap-1.5">
          <label htmlFor="sample-text" className="text-xs text-muted-foreground">
            Input text
          </label>
          <textarea
            id="sample-text"
            rows={4}
            value={search.text}
            onChange={(e) => onChange({ text: e.target.value, run: false })}
            className="w-full rounded-lg border border-input bg-input/30 p-2.5 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
            placeholder="Paste notes, a pitch draft, or sample records…"
          />
          {textError && (
            <p className="text-xs text-red-400" role="alert">
              {textError}
            </p>
          )}
        </div>

        <Field label="Mode">
          <Segmented
            label="Analysis mode"
            value={search.mode}
            options={MODES}
            onChange={(mode) => onChange({ mode, run: false })}
          />
        </Field>

        <Field
          label="Min length"
          htmlFor="sample-min-len"
          hint="Filter terms shorter than this (2–12)"
        >
          <Input
            id="sample-min-len"
            type="number"
            min={2}
            max={12}
            value={search.minWordLength}
            onChange={(e) => {
              const parsed = Number.parseInt(e.target.value, 10);
              if (!Number.isNaN(parsed)) {
                onChange({ minWordLength: Math.min(12, Math.max(2, parsed)), run: false });
              }
            }}
          />
        </Field>
      </PanelSection>
    </>
  );
}
