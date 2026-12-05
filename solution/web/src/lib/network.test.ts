import { expect, test } from "vite-plus/test";
import { networkBadge } from "./network";

test("claims 0 B network only when offline with an active Service Worker", () => {
  expect(networkBadge({ online: false, sw: "active" }, "network").label).toBe(
    "OFFLINE READY • 0 B network",
  );
  for (const sw of ["none", "installing", "unsupported"] as const) {
    expect(networkBadge({ online: false, sw }, "network").label).not.toContain("0 B");
    expect(networkBadge({ online: true, sw }, "network").label).toMatch(/^ONLINE/);
  }
  expect(networkBadge({ online: false, sw: "none" }, "cache").label).toBe(
    "OFFLINE • paczka z IndexedDB",
  );
  expect(networkBadge({ online: true, sw: "active" }, "network").label).toBe(
    "ONLINE • packs cached",
  );
});
