import { expect, test } from "vite-plus/test";
import { pinchView, type ScreenPoint, type View } from "./geo";

const toWorld = (v: View, p: ScreenPoint) => ({ x: v.x0 + p.x / v.scale, y: v.y0 + p.y / v.scale });

test("spreading two fingers zooms in around their midpoint", () => {
  const v: View = { x0: 1000, y0: 2000, scale: 0.1 };
  const next = pinchView(
    v,
    [
      { x: 100, y: 200 },
      { x: 200, y: 200 },
    ],
    [
      { x: 50, y: 200 },
      { x: 250, y: 200 },
    ],
  );
  expect(next.scale).toBeCloseTo(0.2);
  const before = toWorld(v, { x: 150, y: 200 });
  const after = toWorld(next, { x: 150, y: 200 });
  expect(after.x).toBeCloseTo(before.x);
  expect(after.y).toBeCloseTo(before.y);
});

test("moving both fingers together pans without zooming", () => {
  const v: View = { x0: 0, y0: 0, scale: 0.5 };
  const next = pinchView(
    v,
    [
      { x: 100, y: 100 },
      { x: 200, y: 100 },
    ],
    [
      { x: 130, y: 140 },
      { x: 230, y: 140 },
    ],
  );
  expect(next.scale).toBeCloseTo(0.5);
  // The world point under the old midpoint is now under the new midpoint.
  const before = toWorld(v, { x: 150, y: 100 });
  const after = toWorld(next, { x: 180, y: 140 });
  expect(after.x).toBeCloseTo(before.x);
  expect(after.y).toBeCloseTo(before.y);
});

test("coincident fingers never produce a non-finite view", () => {
  const v: View = { x0: 0, y0: 0, scale: 1 };
  const same = { x: 10, y: 10 };
  const next = pinchView(v, [same, same], [same, { x: 40, y: 10 }]);
  expect(Number.isFinite(next.scale) && Number.isFinite(next.x0) && Number.isFinite(next.y0)).toBe(
    true,
  );
  expect(next.scale).toBe(1);
});
