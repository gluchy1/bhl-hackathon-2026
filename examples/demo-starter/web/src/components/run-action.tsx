import { Loader2, type LucideIcon } from "lucide-react";
import type { JobStep } from "@/api/generated/api.schemas";
import { Button } from "@/components/ui/button";
import { apiErrorMessage } from "@/lib/api-error";
import type { Job } from "@/lib/use-job";
import { useCompactAction } from "./demo-page-context";
import { Notice } from "./notice";

interface Run {
  job?: Job & { steps: JobStep[]; error: string | null };
  error: unknown;
  isRunning: boolean;
  retry: () => Promise<void>;
}

/**
 * Primary run button + live step progress / error status.
 * Inside a folded mobile sheet it collapses to a compact progress bar or one-line error.
 */
export function RunAction({
  run,
  started,
  onStart,
  disabled,
  icon: Icon,
  labels,
}: {
  run: Run;
  started: boolean;
  onStart: () => void;
  disabled?: boolean;
  icon: LucideIcon;
  labels: { idle: string; running: string; done: string };
}) {
  const { job, error, isRunning } = run;
  const compact = useCompactAction();
  const done = started && job?.state === "done";
  if (compact) return started ? <CompactStatus job={job} error={error} /> : null;
  return (
    <>
      <Button
        size="lg"
        disabled={disabled || isRunning || done}
        onClick={() => (started ? void run.retry() : onStart())}
      >
        {isRunning ? <Loader2 className="animate-spin" /> : <Icon />}
        {isRunning
          ? labels.running
          : done
            ? labels.done
            : started && (job || error)
              ? "Try again"
              : labels.idle}
      </Button>
      {started && error ? <Notice error>{apiErrorMessage(error)}</Notice> : null}
      {started && job && !error && <JobStatus job={job} />}
    </>
  );
}

function JobStatus({ job }: { job: NonNullable<Run["job"]> }) {
  const { steps } = job;
  if (job.state === "done") return null;
  if (job.state === "failed") {
    const failed = steps.find((s) => s.state === "failed");
    return (
      <Notice error>
        {failed && <div className="font-medium">{failed.label} failed</div>}
        <div className="scrollbar-thin max-h-24 overflow-y-auto">
          {job.error ?? "The job failed."}
        </div>
      </Notice>
    );
  }
  const finished = steps.filter((s) => s.state === "done").length;
  const current =
    steps.find((s) => s.state === "running") ?? steps.find((s) => s.state === "pending");
  return (
    <div className="flex flex-col gap-1.5" role="status" aria-live="polite">
      <div className="flex items-baseline gap-2 text-xs">
        <span className="min-w-0 flex-1 truncate">
          {job.state === "queued" ? "Queued…" : (current?.label ?? "Working…")}
        </span>
        {steps.length > 0 && (
          <span className="text-muted-foreground tabular-nums">
            {Math.min(finished + 1, steps.length)}/{steps.length}
          </span>
        )}
      </div>
      <div className="h-1 overflow-hidden rounded-full bg-muted">
        <div
          className="h-full rounded-full bg-sky-400 transition-[width] duration-500"
          style={{ width: `${steps.length ? ((finished + 0.5) / steps.length) * 100 : 5}%` }}
        />
      </div>
    </div>
  );
}

function CompactStatus({ job, error }: { job: Run["job"]; error: unknown }) {
  if (error || job?.state === "failed") {
    const failed = job?.steps.find((s) => s.state === "failed");
    return (
      <div className="truncate text-xs text-red-400" role="alert">
        {failed ? `${failed.label} failed` : "The run failed"}; open the panel to retry.
      </div>
    );
  }
  if (!job) return <JobStatus job={{ state: "queued", steps: [], error: null, id: "" }} />;
  return <JobStatus job={job} />;
}
