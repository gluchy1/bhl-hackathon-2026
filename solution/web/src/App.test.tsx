// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, expect, test, vi } from "vite-plus/test";
import { App } from "./App";

// A real, tiny RegionPack (the synthetic pack of the golden vectors), served from memory.
const golden = JSON.parse(
  readFileSync(
    resolve(dirname(fileURLToPath(import.meta.url)), "../../tests/fixtures/golden_vectors.json"),
    "utf8",
  ),
) as { synthetic: { pack: { id: string; name: string } } };
// Same scenario as golden case 0 (stage 250 cm): the flood-aware router must refuse the preset.
const synthetic = {
  ...golden.synthetic.pack,
  scenarios: {
    demo: {
      label: "test",
      stage_cm: 250,
      rate_cm_h: 0,
      data_age_h: 0,
      horizon_h: 0,
      levee_breach: false,
    },
  },
  default_scenario: "demo",
};
const second = { ...synthetic, id: "synthetic-b", name: "Synthetic B" };
const files: Record<string, unknown> = {
  "/packs/index.json": {
    packs: [
      { id: synthetic.id, name: synthetic.name, bytes: 1000 },
      { id: second.id, name: second.name, bytes: 1000 },
    ],
  },
  [`/packs/${synthetic.id}.json`]: synthetic,
  [`/packs/${second.id}.json`]: second,
};

function serveFromMemory() {
  const requested: string[] = [];
  vi.stubGlobal("fetch", async (url: string) => {
    requested.push(url);
    const body = files[url];
    const bytes = new TextEncoder().encode(JSON.stringify(body ?? {}));
    return {
      ok: body !== undefined,
      status: body === undefined ? 404 : 200,
      arrayBuffer: async () => bytes.buffer,
    } as unknown as Response;
  });
  return requested;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("loads packs from /packs only, runs the SDK and switches packs", async () => {
  const requested = serveFromMemory();
  render(<App />);

  const switcher = await screen.findByRole("group", { name: "Region pack" });
  const first = await within(switcher).findByRole("button", { name: "Synthetic 12x10" });
  await waitFor(() => expect(first.getAttribute("aria-pressed")).toBe("true"));

  // Field + routes computed on-device for the preset; telemetry shows the SDK calls.
  await screen.findByText("SDK Telemetry & B2B Integration Preview");
  await waitFor(() => expect(screen.getByText("predictFloodField() → summary")).toBeTruthy());
  expect(screen.getAllByText("NO_SAFE_ROUTE").length).toBeGreaterThan(0);
  expect(screen.queryByText(/bezpieczn/i)).toBeNull();
  // On NO_SAFE_ROUTE, avoidedWetM is not shown as metres driven around water.
  expect(screen.getByText("brak przejazdu flood-aware")).toBeTruthy();

  // Backspace + out-of-range typing in a number input clamps on blur without crashing.
  const ageInput = screen.getByLabelText("Wiek odczytu (h)") as HTMLInputElement;
  fireEvent.focus(ageInput);
  fireEvent.change(ageInput, { target: { value: "" } });
  expect(ageInput.value).toBe("");
  fireEvent.change(ageInput, { target: { value: "-10" } });
  fireEvent.blur(ageInput);
  expect(ageInput.value).toBe("0");

  fireEvent.click(within(switcher).getByRole("button", { name: "Synthetic B" }));
  await waitFor(() =>
    expect(
      within(switcher).getByRole("button", { name: "Synthetic B" }).getAttribute("aria-pressed"),
    ).toBe("true"),
  );
  await waitFor(() => expect(requested).toContain("/packs/synthetic-b.json"));
  expect(requested.every((u) => u.startsWith("/packs/"))).toBe(true);
});

test("shows retry recovery button when pack loading fails", async () => {
  let failOnce = true;
  vi.stubGlobal("fetch", async (url: string) => {
    if (url.endsWith("/synthetic.json") && failOnce) {
      failOnce = false;
      return { ok: false, status: 503, arrayBuffer: async () => new ArrayBuffer(0) } as Response;
    }
    const body = files[url];
    const bytes = new TextEncoder().encode(JSON.stringify(body ?? {}));
    return {
      ok: body !== undefined,
      status: body === undefined ? 404 : 200,
      arrayBuffer: async () => bytes.buffer,
    } as unknown as Response;
  });
  render(<App />);
  const retryButtons = await screen.findAllByRole("button", { name: "Spróbuj ponownie" });
  expect(retryButtons.length).toBeGreaterThan(0);
  fireEvent.click(retryButtons[0]);
  await screen.findByText("SDK Telemetry & B2B Integration Preview");
});
