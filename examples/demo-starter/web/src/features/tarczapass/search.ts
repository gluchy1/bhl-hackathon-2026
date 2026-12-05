import { z } from "zod";
import { TARCZAPASS_PRESETS } from "./presets";

const D = TARCZAPASS_PRESETS[0];

const int = (min: number, max: number, fallback: number) =>
  z.coerce.number().int().min(min).max(max).catch(fallback).default(fallback);

export const tarczapassSearchSchema = z.object({
  scenario: z.enum(["blackout_90s", "double_spend_burst"]).catch(D.scenario).default(D.scenario),
  insulinStock: int(0, 500, D.insulinStock),
  floorLimit: int(50, 5000, D.floorLimit),
  evacSzkola: int(0, 5000, D.evacSzkola),
  evacHala: int(0, 5000, D.evacHala),
  bloomBytes: int(128, 4096, D.bloomBytes),
  bloomHashes: int(1, 16, D.bloomHashes),
  run: z.boolean().catch(false).default(false),
});

export type TarczaPassSearch = z.infer<typeof tarczapassSearchSchema>;
