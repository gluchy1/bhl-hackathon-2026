// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider, createMemoryHistory, createRouter } from "@tanstack/react-router";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import { routeTree } from "@/routeTree.gen";

const SLUGS = ["tarczapass", "lifeclock", "pulsegrid", "aegisdispatch"];

function renderHome() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const router = createRouter({
    routeTree,
    history: createMemoryHistory({ initialEntries: ["/"] }),
    context: { queryClient },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("renders one tile per demo in order, without sample, and auto-starts every job", async () => {
  const fetchMock = vi.fn(async (url: string, _init?: RequestInit) => {
    const slug = SLUGS.find((s) => url.includes(s)) ?? "unknown";
    return Response.json({
      id: `${slug}-job`,
      state: "running",
      steps: [
        { key: "a", label: `${slug} step one`, state: "running" },
        { key: "b", label: "step two", state: "pending" },
      ],
      error: null,
      request: {},
      result: null,
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  renderHome();

  const tiles = await screen.findAllByRole("region");
  expect(tiles.map((tile) => tile.dataset.demo)).toEqual(SLUGS.map((s) => `/${s}`));
  expect(screen.queryByRole("region", { name: "Sample Analyzer" })).toBeNull();

  await waitFor(() => {
    const posts = fetchMock.mock.calls.filter(([, init]) => init?.method === "POST");
    expect(new Set(posts.map(([url]) => SLUGS.find((s) => url.includes(s))))).toEqual(
      new Set(SLUGS),
    );
    expect(posts).toHaveLength(SLUGS.length);
  });

  for (const [i, tile] of tiles.entries()) {
    expect(await within(tile).findByText(`${SLUGS[i]} step one`)).toBeTruthy();
    expect(
      within(tile)
        .getByRole("link", { name: /Open demo/ })
        .getAttribute("href"),
    ).toBe(`/${SLUGS[i]}?run=true`);
  }
});
