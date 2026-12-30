import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const apiTarget = process.env.ARGUS_DEV_API_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      name: "argus-font-licenses",
      apply: "build",
      generateBundle() {
        for (const font of ["inter", "jetbrains-mono"]) {
          const css = import.meta.resolve(`@fontsource-variable/${font}`);
          this.emitFile({
            type: "asset",
            fileName: `_assets/${font}-OFL.txt`,
            source: readFileSync(new URL("LICENSE", css)),
          });
        }
      },
    },
  ],
  build: {
    assetsDir: "_assets",
    assetsInlineLimit: 0,
    license: { fileName: "licenses.md" },
  },
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    proxy: {
      "/health/": apiTarget,
      "/api/v1/": apiTarget,
    },
  },
  test: { environment: "jsdom", include: ["tests/**/*.test.{ts,tsx}"] },
});
