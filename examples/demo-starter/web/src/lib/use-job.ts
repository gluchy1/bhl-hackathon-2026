import {
  useQuery,
  useQueryClient,
  type QueryKey,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { useEffect, useEffectEvent } from "react";
import type { ApiError } from "@/api/fetcher";

/** Shared shape of every background job returned by the API. */
export interface Job {
  id: string;
  state: "queued" | "running" | "done" | "failed";
}

export interface UseJobOptions<TRequest, TJob extends Job, TError extends ApiError> {
  request: TRequest;
  /** Off until the user triggers a run; flipping it on submits the request. */
  enabled: boolean;
  /** Cache key for the create call; include the request so each input set is its own job. */
  createKey: QueryKey;
  /** POST that returns the job for this request, new or already running. */
  create: (request: TRequest) => Promise<TJob>;
  /** Orval's `get...QueryOptions` for the job's GET endpoint. */
  pollOptions: (id: string) => UseQueryOptions<TJob, TError, TJob> & { queryKey: QueryKey };
  /** Poll interval in milliseconds. */
  interval?: number;
}

export const isFinished = (job?: Job) => job?.state === "done" || job?.state === "failed";

/**
 * Submit (or rejoin) an idempotent background job and poll until completion.
 *
 * Because job creation is idempotent on the server (same request -> same job id), modelling it as
 * a query keyed by the request lets page reloads and shared URLs reattach to the exact same run.
 */
export function useJob<TRequest, TJob extends Job, TError extends ApiError>({
  request,
  enabled,
  createKey,
  create,
  pollOptions,
  interval = 800,
}: UseJobOptions<TRequest, TJob, TError>) {
  const queryClient = useQueryClient();
  const created = useQuery<TJob, ApiError>({
    queryKey: createKey,
    queryFn: () => create(request),
    enabled,
    staleTime: Infinity,
    retry: false,
  });
  const id = created.data?.id ?? "";
  const poll = pollOptions(id);
  const polled = useQuery({
    ...poll,
    enabled: enabled && Boolean(id),
    refetchInterval: (query) =>
      query.state.error || isFinished(query.state.data) ? false : interval,
  });

  const retry = async () => {
    await created.refetch();
    await queryClient.resetQueries({ queryKey: poll.queryKey });
  };

  // Recover once if the API restarted and forgot the in-memory job (404).
  const lost = polled.error?.status === 404;
  const submissions = queryClient.getQueryState(createKey)?.dataUpdateCount ?? 0;
  const recovering = enabled && lost && submissions < 2;
  const resubmit = useEffectEvent(() => void retry());
  useEffect(() => {
    if (recovering) resubmit();
  }, [recovering]);

  const job = polled.data ?? created.data;
  const error = created.error ?? (recovering ? null : polled.error);
  return { job, error, isRunning: enabled && !isFinished(job) && !error, retry };
}
