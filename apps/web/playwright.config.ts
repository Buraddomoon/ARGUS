import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  testMatch: ["status.browser.ts", "status.smoke.ts"],
  outputDir: "./coverage/browser",
  use: {
    baseURL: process.env.ARGUS_WEB_URL ?? "http://127.0.0.1:8080",
    viewport: { width: 1280, height: 900 },
  },
});
