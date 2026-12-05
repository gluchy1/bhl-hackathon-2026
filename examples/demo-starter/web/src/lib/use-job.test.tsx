// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, test, vi } from "vite-plus/test";
import { ApiError } from "@/api/fetcher";
import { useJob, type Job } from "./use-job";

const job = (id: string, state: Job["state"]): Job => ({ id, state });

function setup(polls: (Job | ApiError)[], { enabled = true, created = [job("a", "queued")] } = {}) {
  const create = vi.fn(async () => created.shift() ?? job("b", "queued"));
  const fetchJob = vi.fn(async (_id: string) => {
    const next = polls.length > 1 ? polls.shift()! : polls[0];
    if (next instanceof ApiError) throw next;
    return next;
  });
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  );
  const hook = renderHook(
    () =>
      useJob({
        request: { text: "hello" },
        enabled,
        createKey: ["createJob", { text: "hello" }],
        create,
        pollOptions: (id) => ({ queryKey: ["job", id], queryFn: () => fetchJob(id) }),
        interval: 5,
      }),
    { wrapper },
  );
  return { ...hook, create, fetchJob };
}

describe("useJob", () => {
  test("does nothing until enabled", async () => {
    const { result, create } = setup([job("a", "done")], { enabled: false });
    await new Promise((r) => setTimeout(r, 30));
    expect(create).not.toHaveBeenCalled();
    expect(result.current.isRunning).toBe(false);
  });

  test("polls until the job finishes, then stops", async () => {
    const { result, fetchJob } = setup([
      job("a", "running"),
      job("a", "running"),
      job("a", "done"),
    ]);
    await waitFor(() => expect(result.current.job?.state).toBe("done"));
    expect(result.current.isRunning).toBe(false);
    const calls = fetchJob.mock.calls.length;
    await new Promise((r) => setTimeout(r, 30));
    expect(fetchJob.mock.calls.length).toBe(calls);
  });

  test("stops polling on an error and surfaces it", async () => {
    const { result, fetchJob } = setup([
      job("a", "running"),
      new ApiError(500, { detail: "boom" }),
    ]);
    await waitFor(() => expect(result.current.error?.message).toBe("boom"));
    expect(result.current.isRunning).toBe(false);
    const calls = fetchJob.mock.calls.length;
    await new Promise((r) => setTimeout(r, 30));
    expect(fetchJob.mock.calls.length).toBe(calls);
  });

  test("resubmits when the API has forgotten the job (404)", async () => {
    const { result, create } = setup([new ApiError(404, { detail: "no job a" }), job("b", "done")]);
    await waitFor(() => expect(result.current.job).toEqual(job("b", "done")));
    expect(create).toHaveBeenCalledTimes(2);
    expect(result.current.error).toBeNull();
  });

  test("resubmits once per job, then surfaces a persistent 404", async () => {
    const lost = new ApiError(404, { detail: "no job a" });
    const { result, create } = setup([lost], { created: [job("a", "queued"), job("a", "queued")] });
    await waitFor(() => expect(result.current.error?.status).toBe(404));
    await new Promise((r) => setTimeout(r, 30));
    expect(create).toHaveBeenCalledTimes(2);
    expect(result.current.isRunning).toBe(false);
  });
});
