import type { TarczaPassRequest } from "@/api/generated/api.schemas";
import {
  createTarczapassJob,
  getGetTarczapassJobQueryOptions,
} from "@/api/generated/tarczapass/tarczapass";
import { useJob } from "@/lib/use-job";

export function useTarczaPassJob(request: TarczaPassRequest, enabled: boolean) {
  return useJob({
    request,
    enabled,
    createKey: ["tarczapass-job-create", request],
    create: createTarczapassJob,
    pollOptions: (id) => getGetTarczapassJobQueryOptions(id),
  });
}
