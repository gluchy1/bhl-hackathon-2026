import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

/** One titled group inside a DemoPage panel. */
export function PanelSection({
  title,
  children,
  className,
}: {
  title?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={cn("flex flex-col gap-3", className)}>
      {title && <h2 className="text-xs font-medium text-muted-foreground">{title}</h2>}
      {children}
    </section>
  );
}

/** Quiet footer note at the end of a results panel, with an optional collapsible Method block. */
export function Footnote({ children, method }: { children: ReactNode; method?: ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5 text-[11px] leading-relaxed text-muted-foreground/80">
      {method && (
        <details className="group">
          <summary className="flex w-fit cursor-pointer list-none items-center gap-1 hover:text-foreground [&::-webkit-details-marker]:hidden">
            <ChevronRight className="size-3 transition-transform group-open:rotate-90" />
            Method
          </summary>
          <p className="mt-1 pl-4">{method}</p>
        </details>
      )}
      <p>{children}</p>
    </div>
  );
}
