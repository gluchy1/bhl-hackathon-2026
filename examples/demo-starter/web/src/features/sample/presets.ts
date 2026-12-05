import type { SampleRequestMode } from "@/api/generated/api.schemas";

export interface SamplePreset {
  name: string;
  caption: string;
  text: string;
  mode: SampleRequestMode;
  minWordLength: number;
}

export const SAMPLE_PRESETS: readonly SamplePreset[] = [
  {
    name: "Hackathon pitch",
    caption: "Short problem statement in quick mode",
    text: "Our workbench lets teams prototype, compare, and benchmark multiple hackathon ideas in a single shared web app with typed APIs and cached results.",
    mode: "quick",
    minWordLength: 4,
  },
  {
    name: "Technical notes",
    caption: "Detailed keyword breakdown (min length 5)",
    text: "Background pipelines execute deterministically under per-analysis directories. Identical requests deduplicate via content hashes and survive reloads through typed URL search parameters.",
    mode: "detailed",
    minWordLength: 5,
  },
];
