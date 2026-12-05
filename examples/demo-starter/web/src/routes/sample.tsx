import { createFileRoute } from "@tanstack/react-router";
import { Sparkles } from "lucide-react";
import { SamplePage } from "@/features/sample/sample-page";
import { sampleSearchSchema } from "@/features/sample/search";

export const Route = createFileRoute("/sample")({
  validateSearch: sampleSearchSchema,
  staticData: {
    demo: {
      label: "Sample Analyzer",
      description:
        "Reference end-to-end demo: form inputs, background job steps, disk cache, and metrics.",
      tags: ["FastAPI Jobs", "URL State", "Disk Cache"],
      icon: Sparkles,
      accent: "text-sky-400",
      order: 10,
    },
  },
  head: () => ({ meta: [{ title: "Sample Analyzer — BHL 2026" }] }),
  component: SamplePage,
});
