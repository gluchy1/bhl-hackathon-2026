import { defineConfig } from "orval";

// `mise run gen` exports openapi.json from FastAPI, then runs this config
export default defineConfig({
  api: {
    input: "./openapi.json",
    output: {
      mode: "tags-split",
      target: "./src/api/generated/api.ts",
      client: "react-query",
      httpClient: "fetch",
      clean: true,
      override: {
        mutator: { path: "./src/api/fetcher.ts", name: "customFetch" },
        fetch: { forceSuccessResponse: true, includeHttpResponseReturnType: false },
      },
    },
  },
});
