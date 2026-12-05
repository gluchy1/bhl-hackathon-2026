// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vite-plus/test";
import type { LifeClockResult } from "@/api/generated/api.schemas";
import fixture from "./__fixtures__/default-result.json";
import { hm } from "./format";
import { LifeClockStage } from "./lifeclock-stage";

// Output of the default (90 s) request, captured from the API pipeline.
const result = fixture as unknown as LifeClockResult;

afterEach(cleanup);

describe("hm", () => {
  test("formats minutes as hours and padded minutes", () => {
    expect(hm(400)).toBe("6h 40m");
    expect(hm(660)).toBe("11h 00m");
    expect(hm(-80)).toBe("-1h 20m");
  });
});

describe("LifeClockStage", () => {
  test("shows the empty state before a run", () => {
    render(<LifeClockStage result={undefined} />);
    expect(screen.getByText("Hospital blackout, 90 seconds")).toBeTruthy();
  });

  test("walks through the 90 s story", () => {
    render(<LifeClockStage result={result} />);
    // 1. red beacon: blackout before the 8 h convoy
    expect(screen.getByText("6h 40m")).toBeTruthy();
    expect(screen.getByText("Blackout 1h 20m BEFORE the convoy arrives")).toBeTruthy();

    // 2. verified flood alert moves the convoy to 11 h
    fireEvent.click(screen.getByRole("button", { name: /Next: Flood alert/ }));
    expect(screen.getByText("Verified road alert")).toBeTruthy();
    expect(screen.getAllByText("11h 00m").length).toBeGreaterThan(0);

    // 3. plan keeps Group 2 locked and extends Time-to-Zero past ETA + margin
    fireEvent.click(screen.getByRole("button", { name: /Next: Survival plan/ }));
    expect(screen.getAllByText("Protected").length).toBe(3);
    expect(screen.getByText("14h 16m")).toBeTruthy();

    // 4. tablets: OIOM protected where naive LWW is short
    fireEvent.click(screen.getByRole("button", { name: /Next: Tablet sync/ }));
    expect(screen.getByText("OIOM fuel protected")).toBeTruthy();
    expect(screen.getByText(/last-write-wins sync would have left OIOM 600 L short/)).toBeTruthy();

    // 5. QR payload bytes and size
    fireEvent.click(screen.getByRole("button", { name: /Next: QR payload/ }));
    expect(screen.getByText("43 B")).toBeTruthy();
    expect(screen.getByText(result.payload.base45)).toBeTruthy();
  });
});
