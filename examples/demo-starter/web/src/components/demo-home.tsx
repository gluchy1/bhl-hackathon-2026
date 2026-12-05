import { Link } from "@tanstack/react-router";
import { ArrowRight, FlaskConical } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { DEMO_SUMMARIES } from "@/features/summaries";
import { useDemos, type Demo } from "@/lib/demos";
import { cn } from "@/lib/utils";
import { SummaryAccentContext } from "./demo-summary-context";
import { DemoSwitcher } from "./demo-switcher";

/**
 * Overview on `/`: every demo with a registered summary runs its default scenario at once,
 * in a 2×2 grid (stacked on mobile), ordered by `staticData.demo.order`.
 */
export function DemoHome() {
  const demos = useDemos().filter((demo) => DEMO_SUMMARIES[demo.to]);
  return (
    <div className="dark flex min-h-dvh w-full flex-col bg-background text-foreground lg:h-dvh">
      <header className="flex items-center gap-3 border-b px-4 py-2.5">
        <FlaskConical className="size-4 shrink-0 text-sky-400" />
        <h1 className="min-w-0 truncate font-heading text-base font-semibold">
          BHL 2026 · all demos, live
        </h1>
        <span className="hidden text-sm text-muted-foreground md:inline">
          Each tile runs its default 90 s scenario now. Open one for the full walkthrough.
        </span>
        <DemoSwitcher className="ml-auto min-w-0 shrink" />
      </header>

      <main className="grid flex-1 gap-3 p-3 lg:min-h-0 lg:grid-cols-2 lg:grid-rows-2">
        {demos.map((demo) => (
          <DemoTile key={demo.to} demo={demo} />
        ))}
      </main>
    </div>
  );
}

function DemoTile({ demo }: { demo: Demo }) {
  const Summary = DEMO_SUMMARIES[demo.to];
  return (
    <section
      aria-label={demo.label}
      data-demo={demo.to}
      className="flex min-h-0 flex-col overflow-hidden rounded-xl border bg-card/90 text-foreground"
    >
      <div aria-hidden className={cn("h-1 shrink-0 bg-current", demo.accent)} />
      <div className={cn("flex items-center gap-2 px-4 pt-3 pb-2", demo.accent)}>
        <demo.icon className="size-5 shrink-0" />
        <h2 className="truncate font-heading text-base font-semibold text-foreground">
          {demo.label}
        </h2>
        <div className="ml-auto hidden min-w-0 gap-1 overflow-hidden xl:flex">
          {demo.tags.slice(0, 3).map((tag) => (
            <Badge key={tag} variant="secondary" className="shrink-0">
              {tag}
            </Badge>
          ))}
        </div>
      </div>

      <div className="scrollbar-thin flex min-h-40 flex-1 flex-col overflow-y-auto px-4 py-2">
        <SummaryAccentContext value={demo.accent}>{Summary && <Summary />}</SummaryAccentContext>
      </div>

      <div className="flex items-center gap-2 border-t px-4 py-2">
        <p className="line-clamp-1 min-w-0 flex-1 text-xs text-muted-foreground">
          {demo.description}
        </p>
        <Link
          to={demo.to}
          search={{ run: true } as never}
          className={cn("flex shrink-0 items-center gap-1 text-sm font-medium", demo.accent)}
        >
          Open demo
          <ArrowRight className="size-4" />
        </Link>
      </div>
    </section>
  );
}
