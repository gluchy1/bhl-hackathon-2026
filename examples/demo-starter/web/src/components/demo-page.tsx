import { LayoutGrid } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useCurrentDemo } from "@/lib/demos";
import { useMediaQuery } from "@/lib/use-media-query";
import { cn } from "@/lib/utils";
import { CompactActionContext } from "./demo-page-context";
import { DemoSwitcher } from "./demo-switcher";

const DESKTOP = "(min-width: 1024px)";
const SURFACE = "gap-0 bg-card/90 py-0 backdrop-blur-md";

export interface DemoPageProps {
  /** Short badge shown in the setup header (e.g. "Offline · Local Cache"). */
  badge: string;
  /** One short line describing what the demo does, above the setup controls. */
  intro: ReactNode;
  /** Input controls: notices, ExamplePicker, and PanelSections of Fields. */
  setup: ReactNode;
  /** Pinned under setup: RunAction button + live step progress. */
  action: ReactNode;
  /** Results panel sections; omit until a run produces output. */
  results?: ReactNode;
  /** Main visualization / workspace stage (charts, tables, previews, or canvas). */
  children?: ReactNode;
}

/**
 * Shared layout for every demo:
 * - Desktop (`>= 1024px`): left Setup card, flexible center Stage (`children`), right Results card
 *   with DemoSwitcher in the top-right header.
 * - Mobile (`< 1024px`): top bar with DemoSwitcher, main Stage, and a collapsible bottom Sheet
 *   with Setup / Results tabs that auto-switches to Results when a run finishes.
 */
export function DemoPage(props: DemoPageProps) {
  const desktop = useMediaQuery(DESKTOP);
  const { results } = props;

  const header = <PanelHeader badge={props.badge} />;
  const setup = (
    <>
      <p className="-mt-1 text-sm text-muted-foreground">{props.intro}</p>
      {props.setup}
    </>
  );

  if (desktop) {
    return (
      <div className="dark flex h-dvh w-full gap-4 overflow-hidden bg-background p-4 text-foreground">
        <Card className={cn(SURFACE, "w-[360px] shrink-0")}>
          {header}
          <PanelBody>{setup}</PanelBody>
          <PanelFooter>{props.action}</PanelFooter>
        </Card>

        <main className="flex min-w-0 flex-1 flex-col gap-3 overflow-hidden">
          <div className="flex items-center justify-end gap-2">
            <DemoSwitcher />
          </div>
          <div className="scrollbar-thin flex min-h-0 flex-1 flex-col overflow-y-auto rounded-xl border bg-card/40 p-4">
            {props.children}
          </div>
        </main>

        {results && (
          <Card className={cn(SURFACE, "w-[340px] shrink-0")}>
            <h2 className="px-4 pt-4 pb-3 font-heading text-base font-semibold">Results</h2>
            <PanelBody>{results}</PanelBody>
          </Card>
        )}
      </div>
    );
  }

  return (
    <div className="dark relative flex h-dvh w-full flex-col overflow-hidden bg-background text-foreground">
      <header className="flex items-center justify-end gap-2 border-b px-3 py-2.5">
        <DemoSwitcher className="min-w-0 shrink" />
      </header>

      <main className="scrollbar-thin flex min-h-0 flex-1 flex-col overflow-y-auto p-3 pb-24">
        {props.children}
      </main>

      <MobileSheet header={header} setup={setup} action={props.action} results={results} />
    </div>
  );
}

function MobileSheet(props: {
  header: ReactNode;
  setup: ReactNode;
  action: ReactNode;
  results?: ReactNode;
}) {
  const [open, setOpen] = useState(true);
  const [tab, setTab] = useState<"setup" | "results">(props.results ? "results" : "setup");
  const hasResults = Boolean(props.results);
  const [hadResults, setHadResults] = useState(hasResults);
  if (hasResults !== hadResults) {
    setHadResults(hasResults);
    setTab(hasResults ? "results" : "setup");
    if (hasResults) setOpen(true);
  }

  return (
    <Card
      className={cn(
        SURFACE,
        "absolute inset-x-3 bottom-3 z-20 sm:right-auto sm:w-[400px]",
        open && "h-[min(52dvh,32rem)]",
      )}
    >
      <button
        type="button"
        aria-label={open ? "Collapse panel" : "Expand panel"}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="flex justify-center pt-2"
      >
        <span className="h-1 w-10 rounded-full bg-foreground/25" />
      </button>

      <div onClick={() => setOpen(!open)}>
        {props.header}
        {!open && (
          <div className="flex flex-col gap-2 px-4 pb-3 empty:hidden">
            <CompactActionContext value>{props.action}</CompactActionContext>
          </div>
        )}
      </div>

      {open && (
        <>
          <div
            role="tablist"
            className="mx-4 mb-3 grid h-8 grid-cols-2 gap-0.5 rounded-lg bg-muted/70 p-0.5"
          >
            {(["setup", "results"] as const).map((key) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={tab === key}
                disabled={key === "results" && !hasResults}
                onClick={() => setTab(key)}
                className={cn(
                  "rounded-md text-sm font-medium text-muted-foreground transition-colors disabled:opacity-40",
                  tab === key && "bg-background text-foreground shadow-sm",
                )}
              >
                {key === "setup" ? "Setup" : "Results"}
              </button>
            ))}
          </div>
          {tab === "results" && hasResults ? (
            <PanelBody>{props.results}</PanelBody>
          ) : (
            <>
              <PanelBody>{props.setup}</PanelBody>
              <PanelFooter>{props.action}</PanelFooter>
            </>
          )}
        </>
      )}
    </Card>
  );
}

function PanelHeader({ badge }: { badge: string }) {
  const demo = useCurrentDemo();
  const Icon = demo?.icon ?? LayoutGrid;
  return (
    <div className="flex items-center gap-2 px-4 pt-1 pb-3 lg:pt-4">
      <Icon className={cn("size-5 shrink-0", demo?.accent)} />
      <h1 className="truncate font-heading text-base font-semibold">{demo?.label}</h1>
      <Badge variant="secondary" className="ml-auto shrink-0">
        {badge}
      </Badge>
    </div>
  );
}

function PanelBody({ children }: { children: ReactNode }) {
  return (
    <div className="scrollbar-thin flex min-h-0 flex-auto flex-col gap-5 overflow-y-auto border-t px-4 py-4">
      {children}
    </div>
  );
}

function PanelFooter({ children }: { children: ReactNode }) {
  return <div className="flex flex-col gap-2 border-t px-4 py-3">{children}</div>;
}
