import { createFileRoute } from "@tanstack/react-router";
import { HeartPulse } from "lucide-react";
import { PulseGridPage } from "@/features/pulsegrid/pulsegrid-page";
import { pulseGridSearchSchema } from "@/features/pulsegrid/search";

export const Route = createFileRoute("/pulsegrid")({
  validateSearch: pulseGridSearchSchema,
  staticData: {
    demo: {
      label: "PulseGrid",
      description:
        "Hospital fuel Time-to-Zero, trust-filtered field alerts, offline A* convoy routing and CRDT tablet sync in QR-sized packets.",
      tags: ["Survival solver", "Trust engine", "A* offline", "CRDT + QR"],
      icon: HeartPulse,
      accent: "text-rose-400",
      order: 3,
    },
  },
  head: () => ({ meta: [{ title: "PulseGrid — BHL 2026" }] }),
  component: PulseGridPage,
});
