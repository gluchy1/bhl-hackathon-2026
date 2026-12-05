import type { PulseGridRequest } from "@/api/generated/api.schemas";
import {
  createPulsegridJob,
  getGetPulsegridJobQueryOptions,
} from "@/api/generated/pulsegrid/pulsegrid";
import { useJob } from "@/lib/use-job";

export function usePulseGridJob(request: PulseGridRequest, enabled: boolean) {
  return useJob({
    request,
    enabled,
    createKey: ["pulsegrid-job-create", request],
    create: createPulsegridJob,
    pollOptions: (id) => getGetPulsegridJobQueryOptions(id),
  });
}
