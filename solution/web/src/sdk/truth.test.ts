import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "vite-plus/test";
import { FloodEngine, parsePack, type IntArray, type PackDoc, type RegionPack } from "./index";

const golden = JSON.parse(
  readFileSync(
    resolve(dirname(fileURLToPath(import.meta.url)), "../../../tests/fixtures/golden_vectors.json"),
    "utf8",
  ),
) as { synthetic: { pack: PackDoc } };

test("the engine API never reads truth layers (ems, ems_aoi)", async () => {
  const parsed = await parsePack(golden.synthetic.pack);
  const truth = new Uint8Array(parsed.width * parsed.height).fill(1);
  const read: string[] = [];
  const arrays = new Proxy<Record<string, IntArray>>(
    { ...parsed.arrays, ems: truth, ems_aoi: truth },
    {
      get(target, key: string) {
        if (key === "ems" || key === "ems_aoi") read.push(key);
        return target[key];
      },
    },
  );
  const pack: RegionPack = { ...parsed, arrays };
  const engine = new FloodEngine(pack);
  const input = { stage_cm: 330, levee_breach: true, use_gfm: true };
  engine.predict(input);
  const preset = pack.meta.presets![0];
  engine.compare(input, { start: preset.from, goal: preset.to });
  expect(read).toEqual([]);
});
