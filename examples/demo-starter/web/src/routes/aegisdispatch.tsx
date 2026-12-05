import { createFileRoute } from "@tanstack/react-router";
import { ShieldAlert } from "lucide-react";
import { AegisDispatchPage } from "@/features/aegisdispatch/aegisdispatch-page";
import { dispatchSearchSchema } from "@/features/aegisdispatch/search";

export const Route = createFileRoute("/aegisdispatch")({
  validateSearch: dispatchSearchSchema,
  staticData: {
    demo: {
      label: "AegisDispatch",
      description: "Odfiltruj fałszywe alarmy, wyznacz objazd i przekaż blokadę bez sieci.",
      tags: ["Powiśle", "Trasa offline", "QR Courier"],
      icon: ShieldAlert,
      accent: "text-violet-400",
      order: 4,
    },
  },
  head: () => ({ meta: [{ title: "AegisDispatch | BHL 2026" }] }),
  component: AegisDispatchPage,
});
