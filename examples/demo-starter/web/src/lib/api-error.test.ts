import { expect, test } from "vite-plus/test";
import { ApiError } from "@/api/fetcher";
import { apiErrorMessage } from "./api-error";

test("uses FastAPI's string detail", () => {
  expect(apiErrorMessage(new ApiError(404, { detail: "Unknown sample job 'x'" }))).toBe(
    "Unknown sample job 'x'",
  );
});

test("joins 422 issues without pydantic's prefix", () => {
  const body = {
    detail: [
      { loc: ["body", "text"], msg: "Value error, input too short", type: "value_error" },
      {
        loc: ["body", "mode"],
        msg: "Input should be 'quick' or 'detailed'",
        type: "literal_error",
      },
    ],
  };
  expect(apiErrorMessage(new ApiError(422, body))).toBe(
    "input too short; Input should be 'quick' or 'detailed'",
  );
});

test("falls back to status, then error message", () => {
  expect(apiErrorMessage(new ApiError(502, "<html>Bad gateway</html>"))).toBe(
    "Request failed with HTTP 502",
  );
  expect(apiErrorMessage(new TypeError("Failed to fetch"))).toBe("Failed to fetch");
  expect(apiErrorMessage(null)).toBe("Request failed");
});
