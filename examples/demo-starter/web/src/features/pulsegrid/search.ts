import { z } from "zod";
import { PULSEGRID_PRESETS } from "./presets";

const D = PULSEGRID_PRESETS[0];

export const pulseGridSearchSchema = z.object({
  scenario: z
    .enum(["blackout_90s", "spam_wave", "citizen_only_flood", "quiet_night"])
    .catch(D.scenario)
    .default(D.scenario),
  fuelL: z.coerce.number().min(0).max(50000).catch(D.fuelL).default(D.fuelL),
  dispatchDelayMin: z.coerce
    .number()
    .int()
    .min(0)
    .max(2880)
    .catch(D.dispatchDelayMin)
    .default(D.dispatchDelayMin),
  safetyMarginMin: z.coerce
    .number()
    .int()
    .min(0)
    .max(600)
    .catch(D.safetyMarginMin)
    .default(D.safetyMarginMin),
  trustThreshold: z.coerce
    .number()
    .min(0.1)
    .max(10)
    .catch(D.trustThreshold)
    .default(D.trustThreshold),
  run: z.boolean().catch(false).default(false),
});

export type PulseGridSearch = z.infer<typeof pulseGridSearchSchema>;
