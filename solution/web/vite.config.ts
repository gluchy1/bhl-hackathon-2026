import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { VitePWA } from "vite-plugin-pwa";
import { defineConfig, lazyPlugins, type Plugin } from "vite-plus";

const ICON = "icon.svg";

/** Emits `icon.svg` under a stable name so the web manifest can reference it (publicDir holds the packs). */
function stableIcon(): Plugin {
  const source = readFileSync(fileURLToPath(new URL(`./${ICON}`, import.meta.url)), "utf8");
  return {
    name: "stable-icon",
    generateBundle() {
      this.emitFile({ type: "asset", fileName: ICON, source });
    },
  };
}

export default defineConfig({
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  // RegionPacks are served as static files: /packs/index.json and /packs/<id>.json.
  publicDir: "../demo-data",
  // Static hosting under a subpath (GitHub Pages: /<repo>/) sets VITE_BASE at build time.
  base: process.env.VITE_BASE ?? "/",
  server: {
    port: Number(process.env.WEB_PORT ?? 5173),
    strictPort: true,
  },
  preview: { port: Number(process.env.WEB_PORT ?? 4173) },
  build: { chunkSizeWarningLimit: 1024 },
  fmt: { ignorePatterns: ["dist/**"] },
  lint: {
    ignorePatterns: ["dist/**"],
    plugins: ["react", "typescript", "oxc"],
    rules: {
      "react/rules-of-hooks": "error",
      "react/only-export-components": ["warn", { allowConstantExport: true }],
      "vite-plus/prefer-vite-plus-imports": "error",
    },
    options: { typeAware: true, typeCheck: true },
    jsPlugins: [{ name: "vite-plus", specifier: "vite-plus/oxlint-plugin" }],
  },
  test: {
    // The golden parity suite inflates three full RegionPacks.
    testTimeout: 60_000,
  },
  plugins: lazyPlugins(() => [
    react(),
    tailwindcss(),
    stableIcon(),
    VitePWA({
      registerType: "autoUpdate",
      injectRegister: "script-defer",
      includeAssets: [],
      manifest: {
        name: "Offline Flood Engine SDK",
        short_name: "Flood SDK",
        description: "On-device flood forecast + flood-aware 3-zone A* router (offline sandbox).",
        lang: "pl",
        theme_color: "#f5f5ef",
        background_color: "#f5f5ef",
        display: "standalone",
        start_url: ".",
        icons: [{ src: ICON, sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
      workbox: {
        clientsClaim: true,
        skipWaiting: true,
        globPatterns: ["**/*.{js,css,html,svg,png,ico,json,woff2}"],
        maximumFileSizeToCacheInBytes: 8 * 1024 * 1024,
        navigateFallback: "index.html",
        cleanupOutdatedCaches: true,
      },
    }),
  ]),
});
