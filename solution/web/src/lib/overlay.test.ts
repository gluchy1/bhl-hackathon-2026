import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, test } from "vite-plus/test";
import { parsePack, predictFloodField, type PackDoc } from "@/sdk";
import { COLORS, layerDefs, paintLayer } from "./overlay";

const golden = JSON.parse(
  readFileSync(
    fileURLToPath(new URL("../../../tests/fixtures/golden_vectors.json", import.meta.url)),
    "utf8",
  ),
) as { synthetic: { pack: PackDoc } };

test("paints P10 / P50 / P90 cells of a real (synthetic) pack with distinct colours", async () => {
  const pack = await parsePack(golden.synthetic.pack);
  const field = predictFloodField(pack, { stage_cm: 250 });
  const px = new Uint8ClampedArray(pack.width * pack.height * 4);
  const painted = paintLayer(px, "forecast", pack, field);
  let wet90 = 0;
  for (let i = 0; i < pack.width * pack.height; i++) {
    const rgba = Array.from(px.subarray(i * 4, i * 4 + 4));
    if (field.depthP90[i] <= 0) {
      expect(rgba[3]).toBe(0);
      continue;
    }
    wet90++;
    const want =
      field.depthP10[i] > 0 ? COLORS.p10 : field.depthP50[i] > 0 ? COLORS.p50 : COLORS.p90;
    expect(rgba).toEqual([...want]);
  }
  expect(painted).toBe(wet90);
  expect(wet90).toBeGreaterThan(0);
});

test("offers only layers the pack carries; EGMS is always disabled", async () => {
  const pack = await parsePack(golden.synthetic.pack);
  const avail = Object.fromEntries(layerDefs(pack).map((l) => [l.id, l.available]));
  expect(avail).toEqual({ forecast: true, isok: true, ems: false, gfm: false, egms: false });
  expect(layerDefs(pack).find((l) => l.id === "egms")?.hint).toBe("brak otwartych danych dla PL");
});

test("routes P90-only cells to the hatched band buffer when one is given", async () => {
  const pack = await parsePack(golden.synthetic.pack);
  const field = predictFloodField(pack, { stage_cm: 250 });
  const n = pack.width * pack.height;
  const px = new Uint8ClampedArray(n * 4);
  const band = new Uint8ClampedArray(n * 4);
  const painted = paintLayer(px, "forecast", pack, field, band);
  let bandCells = 0;
  for (let i = 0; i < n; i++) {
    const onlyP90 = field.depthP90[i] > 0 && field.depthP50[i] <= 0 && field.depthP10[i] <= 0;
    expect(band[i * 4 + 3]).toBe(onlyP90 ? COLORS.p90[3] : 0);
    if (onlyP90) {
      bandCells++;
      expect(px[i * 4 + 3]).toBe(0);
    }
  }
  expect(bandCells).toBeGreaterThan(0);
  expect(painted).toBe(field.depthP90.filter((d) => d > 0).length);
});
