import { AlertTriangle, Loader2, RotateCcw } from "lucide-react";
import { use, type ReactNode } from "react";
import type { JobStep } from "@/api/generated/api.schemas";
import { Button } from "@/components/ui/button";
import { apiErrorMessage } from "@/lib/api-error";
import type { Job } from "@/lib/use-job";
import { cn } from "@/lib/utils";
import { SummaryAccentContext } from "./demo-summary-context";

/** What `useJob` returns, narrowed to what a summary tile needs. */
export interface SummaryJobRun<TResult> {
  job?: Job & { steps: JobStep[]; error: string | null; result?: TResult | null };
  error: unknown;
  retry: () => Promise<void>;
}

/**
 * Live progress → compact result for one auto-started job. Each demo's `<slug>-summary.tsx`
 * starts its own job and passes a render function for the finished result.
 */
export function SummaryRun<TResult>({
  run,
  children,
}: {
  run: SummaryJobRun<TResult>;
  children: (result: TResult) => ReactNode;
}) {
  const { job, error } = run;
  const result = job?.state === "done" ? job.result : undefined;
  if (result) return <div className="flex min-h-0 flex-1 flex-col gap-3">{children(result)}</div>;

  if (error || job?.state === "failed") {
    const failed = job?.steps.find((s) => s.state === "failed");
    return (
      <div role="alert" className="flex flex-col items-start gap-2 text-sm text-red-300">
        <span className="flex items-center gap-1.5 font-medium">
          <AlertTriangle className="size-4" />
          {failed ? `${failed.label} failed` : "The run failed"}
        </span>
        <span className="line-clamp-2 text-xs text-red-200/80">
          {error ? apiErrorMessage(error) : (job?.error ?? "")}
        </span>
        <Button size="sm" variant="secondary" onClick={() => void run.retry()}>
          <RotateCcw />
          Retry
        </Button>
      </div>
    );
  }

  return <SummaryProgress steps={job?.steps ?? []} queued={!job || job.state === "queued"} />;
}

function SummaryProgress({ steps, queued }: { steps: JobStep[]; queued: boolean }) {
  const accent = use(SummaryAccentContext);
  const finished = steps.filter((s) => s.state === "done").length;
  const current =
    steps.find((s) => s.state === "running") ?? steps.find((s) => s.state === "pending");
  const pct = steps.length ? ((finished + 0.5) / steps.length) * 100 : 5;
  return (
    <div className="flex flex-1 flex-col justify-center gap-2" role="status" aria-live="polite">
      <div className="flex items-baseline gap-2 text-sm">
        <Loader2 className={cn("size-4 shrink-0 animate-spin self-center", accent)} />
        <span className="min-w-0 flex-1 truncate">
          {queued ? "Starting default scenario…" : (current?.label ?? "Working…")}
        </span>
        {steps.length > 0 && (
          <span className="text-muted-foreground tabular-nums">
            {Math.min(finished + 1, steps.length)}/{steps.length}
          </span>
        )}
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-muted">
        <div
          className={cn("h-full rounded-full bg-current transition-[width] duration-500", accent)}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

/** Big accent-colored number with a one-line label. */
export function SummaryHeadline({ value, label }: { value: ReactNode; label: ReactNode }) {
  const accent = use(SummaryAccentContext);
  return (
    <div className="flex flex-col gap-0.5">
      <span className={cn("font-heading text-3xl leading-none font-semibold tabular-nums", accent)}>
        {value}
      </span>
      <span className="text-sm text-slate-200">{label}</span>
    </div>
  );
}

/** 2–4 key numbers in a compact grid. */
export function SummaryStats({ stats }: { stats: { label: string; value: ReactNode }[] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-3 gap-y-2 sm:grid-cols-4">
      {stats.map((stat) => (
        <div key={stat.label} className="flex min-w-0 flex-col rounded-md bg-muted/40 px-2 py-1.5">
          <dt className="truncate text-[11px] text-muted-foreground">{stat.label}</dt>
          <dd className="truncate text-sm font-semibold text-foreground tabular-nums">
            {stat.value}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** Frame for a small version of the demo's key visual. */
export function SummaryVisual({ children, label }: { children: ReactNode; label: string }) {
  return (
    <figure aria-label={label} className="min-h-0 overflow-hidden rounded-lg [&_figure]:border-0">
      {children}
    </figure>
  );
}
