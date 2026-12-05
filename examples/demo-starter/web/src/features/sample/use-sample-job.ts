import type { SampleRequest } from "@/api/generated/api.schemas";
import { createSampleJob, getGetSampleJobQueryOptions } from "@/api/generated/sample/sample";
import { useJob } from "@/lib/use-job";

export function useSampleJob(request: SampleRequest, enabled: boolean) {
  return useJob({
    request,
    enabled,
    createKey: ["sample-job-create", request],
    create: createSampleJob,
    pollOptions: (id) => getGetSampleJobQueryOptions(id),
  });
}
