import type { ValidationError } from "./generated/api.schemas";

/** FastAPI's `detail`: a message string, or one issue per invalid field on HTTP 422. */
export type ApiErrorDetail = string | ValidationError[] | null;

/** Any non-2xx response; React Query receives it as `error` with HTTP status intact. */
export class ApiError<TBody = unknown> extends Error {
  readonly status: number;
  readonly detail: ApiErrorDetail;
  readonly body: TBody | undefined;

  constructor(status: number, body: TBody | undefined) {
    const detail = readDetail(body);
    super(typeof detail === "string" ? detail : `Request failed with HTTP ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.body = body;
  }
}

export type ErrorType<TBody> = ApiError<TBody>;

/** Orval mutator: every generated API call goes through here and resolves to the parsed body. */
export async function customFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  const text = [204, 205, 304].includes(res.status) ? "" : await res.text();
  const body = text ? parseJson(text) : undefined;
  if (!res.ok) throw new ApiError(res.status, body);
  return body as T;
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function readDetail(body: unknown): ApiErrorDetail {
  if (typeof body !== "object" || body === null || !("detail" in body)) return null;
  const { detail } = body;
  return typeof detail === "string" || Array.isArray(detail) ? (detail as ApiErrorDetail) : null;
}
