import { z } from "zod";
import { DISPATCH_PRESETS } from "./presets";

const first = DISPATCH_PRESETS[0];

export const dispatchSearchSchema = z.object({
  scenario: z.enum(["flood", "no_detour"]).catch(first.scenario).default(first.scenario),
  burst: z.coerce.number().int().min(4).max(60).catch(first.burst).default(first.burst),
  run: z.boolean().catch(false).default(false),
});

export type DispatchSearch = z.infer<typeof dispatchSearchSchema>;
