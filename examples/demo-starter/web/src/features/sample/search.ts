import { z } from "zod";
import { SAMPLE_PRESETS } from "./presets";

const DEFAULT_PRESET = SAMPLE_PRESETS[0];

export const sampleSearchSchema = z.object({
  text: z.string().catch(DEFAULT_PRESET.text).default(DEFAULT_PRESET.text),
  mode: z.enum(["quick", "detailed"]).catch(DEFAULT_PRESET.mode).default(DEFAULT_PRESET.mode),
  minWordLength: z.coerce
    .number()
    .int()
    .min(2)
    .max(12)
    .catch(DEFAULT_PRESET.minWordLength)
    .default(DEFAULT_PRESET.minWordLength),
  run: z.boolean().catch(false).default(false),
});

export type SampleSearch = z.infer<typeof sampleSearchSchema>;
