import { ApiError } from "@/api/fetcher";

/** Turn an error from the generated API client (or fetch) into one readable line. */
export function apiErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    const { detail } = error;
    if (Array.isArray(detail))
      return detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
    return error.message;
  }
  return error instanceof Error && error.message ? error.message : "Request failed";
}
