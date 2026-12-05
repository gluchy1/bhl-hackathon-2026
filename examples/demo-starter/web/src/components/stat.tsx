import type { ReactNode } from "react";
import { useCurrentDemo } from "@/lib/demos";
import { cn } from "@/lib/utils";

/** Primary headline metric in the demo's accent color. */
export function Headline({
  value,
  label,
  detail,
}: {
  value: string;
  label: string;
  detail?: ReactNode;
}) {
  const demo = useCurrentDemo();
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex flex-wrap items-baseline gap-x-2">
        <span
          className={cn(
            "text-3xl leading-none font-semibold tracking-tight tabular-nums",
            demo?.accent,
          )}
        >
          {value}
        </span>
        <span className="text-sm">{label}</span>
      </div>
      {detail && <div className="text-xs text-muted-foreground">{detail}</div>}
    </div>
  );
}

/** Supporting metrics rendered below Headline. */
export function StatList({ children }: { children: ReactNode }) {
  return <dl className="flex flex-col gap-1.5 text-sm">{children}</dl>;
}

/** Label on the left, tabular value on the right. */
export function Stat({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-3">
      <dt className="shrink-0 text-muted-foreground">{label}</dt>
      <dd className="min-w-0 text-right tabular-nums">{value}</dd>
    </div>
  );
}
