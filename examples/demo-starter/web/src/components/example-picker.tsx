import { Check } from "lucide-react";
import { useCurrentDemo } from "@/lib/demos";
import { cn } from "@/lib/utils";
import { PanelSection } from "./panel-section";

/** Ready-made input presets; selecting one populates the demo form and URL search params. */
export function ExamplePicker<T extends { name: string; caption: string }>({
  examples,
  isSelected,
  onSelect,
}: {
  examples: readonly T[];
  isSelected: (example: T) => boolean;
  onSelect: (example: T) => void;
}) {
  const demo = useCurrentDemo();
  return (
    <PanelSection title="Examples">
      <div className="-mx-2 -mt-1 flex flex-col gap-0.5">
        {examples.map((example) => {
          const selected = isSelected(example);
          return (
            <button
              key={example.name}
              type="button"
              aria-pressed={selected}
              onClick={() => onSelect(example)}
              className={cn(
                "flex items-center gap-2 rounded-md px-2 py-1.5 text-left transition-colors hover:bg-foreground/5 focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none",
                selected && "bg-foreground/8 hover:bg-foreground/8",
              )}
            >
              <span className="flex min-w-0 flex-1 flex-col">
                <span className="truncate text-sm font-medium">{example.name}</span>
                <span className="truncate text-xs text-muted-foreground">{example.caption}</span>
              </span>
              {selected && <Check className={cn("size-4 shrink-0", demo?.accent)} />}
            </button>
          );
        })}
      </div>
    </PanelSection>
  );
}
