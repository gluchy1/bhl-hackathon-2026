// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider, onlineManager } from "@tanstack/react-query";
import { RouterProvider, createMemoryHistory, createRouter } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vite-plus/test";
import type {
  AegisDispatchJob,
  AegisDispatchResult,
  DispatchRoute,
  RoadUpdate,
} from "@/api/generated/api.schemas";
import { routeTree } from "@/routeTree.gen";
import { decodeCourier, mergeUpdates } from "./offline";

const blocked: RoadUpdate = { road_id: 5, authority: 1, replica: 1, clock: 1, blocked: true };
const open: RoadUpdate = { road_id: 5, authority: 0, replica: 2, clock: 2, blocked: false };
const initial: DispatchRoute = { nodes: ["start", "finish"], road_ids: [5], seconds: 40 };
const detour: DispatchRoute = { nodes: ["start", "turn", "finish"], road_ids: [7, 9], seconds: 55 };
const result: AegisDispatchResult = {
  map: {
    nodes: [
      { id: "start", label: "The Tides", lat: 52.23, lon: 21.036 },
      { id: "turn", label: "Ludna", lat: 52.231, lon: 21.037 },
      { id: "finish", label: "Solec", lat: 52.232, lon: 21.036 },
    ],
    roads: [
      { id: 5, label: "Solec", start: "start", end: "finish", seconds: 40, two_way: false },
      { id: 7, label: "Ludna", start: "start", end: "turn", seconds: 25 },
      { id: 9, label: "Kruczkowskiego", start: "turn", end: "finish", seconds: 30 },
    ],
    origin: "start",
    hospital: "finish",
    max_speed_mps: 30 / 3.6,
  },
  reports_received: 25,
  clusters: [
    {
      road_id: 5,
      report_count: 1,
      unique_sources: 1,
      duplicates: 0,
      burst_sources: 0,
      field_verified: true,
      score: 4,
      confirmed: true,
    },
    {
      road_id: 9,
      report_count: 24,
      unique_sources: 6,
      duplicates: 18,
      burst_sources: 6,
      field_verified: false,
      score: 0,
      confirmed: false,
    },
  ],
  initial_route: initial,
  dispatch_updates: [blocked],
  dispatch_route: detour,
  receiver_updates: [open],
  receiver_route: initial,
  merged_updates: [blocked],
  merged_route: detour,
  courier: {
    binary_bytes: 7,
    json_bytes: 68,
    hex: "01 01 05 03 01 00 01",
    base64url: "AQEFAwEAAQ",
  },
};

function renderDemo(path: string) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const router = createRouter({
    routeTree,
    history: createMemoryHistory({ initialEntries: [path] }),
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
  localStorage.clear();
  onlineManager.setOnline(true);
});

test("loads the default job, then reroutes and merges with the network disconnected", async () => {
  const job = {
    id: "exercise",
    state: "done",
    steps: [],
    error: null,
    request: { scenario: "flood", burst_reports: 24 },
    result,
  } satisfies AegisDispatchJob;
  const fetchJob = vi.fn(async () => Response.json(job));
  vi.stubGlobal("fetch", fetchJob);
  const view = renderDemo("/aegisdispatch");
  fireEvent.click(await screen.findByRole("button", { name: "Załaduj ćwiczenie" }));
  const offlineButton = await screen.findByRole("button", { name: "Przejdź do trybu offline" });
  expect(fetchJob.mock.calls.length).toBeGreaterThan(0);
  fetchJob.mockClear();
  fetchJob.mockRejectedValue(new Error("No network"));
  onlineManager.setOnline(false);

  fireEvent.click(offlineButton);
  fireEvent.click(screen.getByRole("button", { name: "Pokaż ocenę zgłoszeń" }));
  expect(screen.getByText("Wstrzymane · do weryfikacji")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Zastosuj potwierdzone blokady" }));
  expect(screen.getByText("0 min 55 s")).toBeTruthy();
  expect(screen.getByText("AQEFAwEAAQ")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Przekaż pakiet na tablet" }));
  expect(screen.getByText("Widok tabletu karetki")).toBeTruthy();
  expect(screen.getByText("Po scaleniu: zamknięte, wersja 1.")).toBeTruthy();
  expect(fetchJob).not.toHaveBeenCalled();

  view.unmount();
  renderDemo("/aegisdispatch?run=true");
  expect(await screen.findByText("Widok tabletu karetki")).toBeTruthy();
  expect(fetchJob).not.toHaveBeenCalled();
});

test("decodes the wire format and rejects invalid flags or unknown roads", () => {
  const received = decodeCourier(result.courier.base64url, result.map.roads);
  expect(received).toEqual([blocked]);
  expect(mergeUpdates(received, [open], received)).toEqual([blocked]);
  expect(() => decodeCourier("AQEFBQEAAQ", result.map.roads)).toThrow();
  expect(() => decodeCourier(result.courier.base64url, [])).toThrow();
});
