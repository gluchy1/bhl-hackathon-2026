import { createRouter } from "@tanstack/react-router";
import { Sparkles } from "lucide-react";
import { describe, expect, it } from "vite-plus/test";
import { routeTree } from "@/routeTree.gen";
import { listDemos, type DemoMeta } from "./demos";

const meta = (label: string, order: number): DemoMeta => ({
  label,
  description: `${label} demo`,
  tags: ["Prototype"],
  icon: Sparkles,
  accent: "text-sky-400",
  order,
});

describe("listDemos", () => {
  it("keeps only routes with demo metadata, in order", () => {
    const demos = listDemos([
      { fullPath: "/", options: {} },
      { fullPath: "/b", options: { staticData: { demo: meta("B", 20) } } },
      { fullPath: "/a", options: { staticData: { demo: meta("A", 10) } } },
      { fullPath: "/c", options: {} },
    ]);
    expect(demos.map((d) => [d.to, d.label])).toEqual([
      ["/a", "A"],
      ["/b", "B"],
    ]);
  });

  it("finds every demo page in the app's route tree", () => {
    const router = createRouter({ routeTree, context: { queryClient: undefined! } });
    const demos = listDemos(Object.values(router.routesById));
    expect(demos.map((d) => d.to)).toEqual([
      "/tarczapass",
      "/lifeclock",
      "/pulsegrid",
      "/aegisdispatch",
      "/sample",
    ]);
    for (const demo of demos) expect(demo.tags.length).toBeGreaterThan(0);

    const pages = Object.values(router.routesById)
      .map((r) => r.fullPath)
      .filter((path) => path !== "/" && path !== "");
    expect(new Set(pages)).toEqual(new Set(demos.map((d) => d.to)));
  });
});
