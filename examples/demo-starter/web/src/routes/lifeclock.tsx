import { createFileRoute } from "@tanstack/react-router";
import { Hourglass } from "lucide-react";
import { LifeClockPage } from "@/features/lifeclock/lifeclock-page";
import { lifeclockSearchSchema } from "@/features/lifeclock/search";

export const Route = createFileRoute("/lifeclock")({
  validateSearch: lifeclockSearchSchema,
  staticData: {
    demo: {
      label: "LifeClock Pro + Convoy Link",
      description:
        "Hospital survival beacon: verified convoy delay, norm-aware load shedding, and offline two-tablet fuel sync merged by CRDT into a tiny QR payload.",
      tags: ["Time-to-Zero", "Load shedding", "CRDT sync", "QR payload"],
      icon: Hourglass,
      accent: "text-amber-400",
      order: 2,
    },
  },
  head: () => ({ meta: [{ title: "LifeClock Pro + Convoy Link — BHL 2026" }] }),
  component: LifeClockPage,
});
