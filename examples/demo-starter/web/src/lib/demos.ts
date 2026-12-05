import { useMatches, useRouter, type StaticDataRouteOption } from "@tanstack/react-router";
import type { LucideIcon } from "lucide-react";
import { useMemo } from "react";

/** Metadata shown on the demo home page and in the top-right demo switcher. */
export interface DemoMeta {
  /** Short name shown in the switcher and page header. */
  label: string;
  /** One sentence describing what the demo evaluates or demonstrates. */
  description: string;
  /** Key capabilities, track labels, or data inputs shown as badges. */
  tags: string[];
  icon: LucideIcon;
  /** Tailwind text color class for the icon and headline metric. */
  accent: string;
  /** Lower values appear first. */
  order: number;
}

declare module "@tanstack/react-router" {
  interface StaticDataRouteOption {
    /** Registers this route on the demo home page and in the demo switcher. */
    demo?: DemoMeta;
  }
}

export type Demo<P extends string = string> = DemoMeta & { to: P };

type RouteLike<P extends string> = {
  fullPath: P;
  options: { staticData?: StaticDataRouteOption };
};

/** Returns all routes declaring `staticData.demo` in display order. */
export function listDemos<P extends string>(routes: Iterable<RouteLike<P>>): Demo<P>[] {
  return [...routes]
    .flatMap((route) => {
      const demo = route.options.staticData?.demo;
      return demo ? [{ ...demo, to: route.fullPath }] : [];
    })
    .sort((a, b) => a.order - b.order || a.label.localeCompare(b.label));
}

/**
 * Every registered demo in the router. A page joins automatically by declaring
 * `staticData: { demo: { ... } }` on its route — no shared index needs editing.
 */
export function useDemos() {
  const router = useRouter();
  return useMemo(() => listDemos(Object.values(router.routesById)), [router]);
}

/** The demo metadata for the active route, if any. */
export function useCurrentDemo() {
  const demos = useDemos();
  const matches = useMatches();
  const match = matches.findLast((m) => m.staticData.demo);
  return match && demos.find((demo) => demo.to === match.fullPath);
}
