import { expect, test } from "vite-plus/test";
import { MinHeap } from "./heap";

test("pops (f, node) pairs in Python tuple order", () => {
  const pairs: [number, number][] = [];
  let seed = 7;
  const rand = () => (seed = (seed * 1103515245 + 12345) % 2 ** 31) / 2 ** 31;
  for (let i = 0; i < 500; i++) pairs.push([Math.floor(rand() * 40) / 4, Math.floor(rand() * 100)]);
  const heap = new MinHeap(2);
  for (const [f, n] of pairs) heap.push(f, n);
  const popped: number[] = [];
  while (heap.size > 0) popped.push(heap.pop());
  const expected = [...pairs].sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(([, n]) => n);
  expect(popped).toEqual(expected);
  expect(heap.pop()).toBe(-1);
});
