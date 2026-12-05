import type { LifeClockRequest } from "@/api/generated/api.schemas";
import {
  createLifeclockJob,
  getGetLifeclockJobQueryOptions,
} from "@/api/generated/lifeclock/lifeclock";
import { useJob } from "@/lib/use-job";

export function useLifeClockJob(request: LifeClockRequest, enabled: boolean) {
  return useJob({
    request,
    enabled,
    createKey: ["lifeclock-job-create", request],
    create: createLifeclockJob,
    pollOptions: (id) => getGetLifeclockJobQueryOptions(id),
  });
}
