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

test("a production first visit never mentions the dev server", () => {
  const prod = networkBadge({ online: true, sw: "none" }, "network", false);
  expect(prod.label).toBe("ONLINE • SW: rejestracja…");
  expect(`${prod.label} ${prod.detail}`).not.toMatch(/dev|mise run/);
  const prodOffline = networkBadge({ online: false, sw: "none" }, "network", false);
  expect(prodOffline.detail).not.toMatch(/dev/);
  expect(networkBadge({ online: true, sw: "none" }, "network", true).label).toBe(
    "ONLINE • dev (bez SW)",
  );
  for (const dev of [true, false]) {
    const unsupported = networkBadge({ online: true, sw: "unsupported" }, "network", dev);
    expect(unsupported.label).toBe("ONLINE • brak Service Workera");
    expect(unsupported.detail).not.toMatch(/dev|mise run/);
  }
});
