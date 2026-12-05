import type { AegisDispatchRequest } from "@/api/generated/api.schemas";
import {
  createAegisdispatchJob,
  getGetAegisdispatchJobQueryOptions,
} from "@/api/generated/aegisdispatch/aegisdispatch";
import { useJob } from "@/lib/use-job";

export function useAegisDispatchJob(request: AegisDispatchRequest, enabled: boolean) {
  return useJob({
    request,
    enabled,
    createKey: ["aegisdispatch-job-create", request],
    create: createAegisdispatchJob,
    pollOptions: (id) =>
      getGetAegisdispatchJobQueryOptions(id, {
        query: { refetchOnWindowFocus: false, refetchOnReconnect: false },
      }),
  });
}
