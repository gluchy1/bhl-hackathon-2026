import { createFileRoute } from "@tanstack/react-router";
import { ShieldCheck } from "lucide-react";
import { tarczapassSearchSchema } from "@/features/tarczapass/search";
import { TarczaPassPage } from "@/features/tarczapass/tarczapass-page";

export const Route = createFileRoute("/tarczapass")({
  validateSearch: tarczapassSearchSchema,
  staticData: {
    demo: {
      label: "TarczaPass",
      description:
        "Offline crisis pass: bank-signed QR vouchers pay for insulin with no network, reconnect clearing catches double spends, and a 1 KB Bloom roster finds family in shelters with zero PII.",
      tags: ["Ed25519 offline", "CRDT clearing", "Bloom SafeRoster"],
      icon: ShieldCheck,
      accent: "text-lime-400",
      order: 1,
    },
  },
  head: () => ({ meta: [{ title: "TarczaPass — BHL 2026" }] }),
  component: TarczaPassPage,
});
