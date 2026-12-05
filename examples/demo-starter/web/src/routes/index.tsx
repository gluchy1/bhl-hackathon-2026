import { createFileRoute } from "@tanstack/react-router";
import { DemoHome } from "@/components/demo-home";

export const Route = createFileRoute("/")({
  component: DemoHome,
  head: () => ({ meta: [{ title: "BHL 2026 — Demos" }] }),
});
