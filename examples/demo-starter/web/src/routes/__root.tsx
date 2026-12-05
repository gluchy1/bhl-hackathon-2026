import type { QueryClient } from "@tanstack/react-query";
import { createRootRouteWithContext } from "@tanstack/react-router";
import { RootLayout } from "@/components/root-layout";
import { NotFound, RouteError } from "@/components/route-fallbacks";

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  head: () => ({ meta: [{ title: "BHL 2026 — Demo Workbench" }] }),
  component: RootLayout,
  errorComponent: RouteError,
  notFoundComponent: NotFound,
});
