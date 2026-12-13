import { defineConfig, devices } from "@playwright/test";
import { fileURLToPath } from "node:url";

const repositoryRoot = fileURLToPath(new URL("../", import.meta.url));
const baseURL = "http://127.0.0.1:8101";
const python = process.env.E2E_PYTHON || "python";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  globalTimeout: 180_000,
  timeout: 60_000,
  expect: { timeout: 15_000 },
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: [
    ["list"],
    ["html", { outputFolder: "playwright-report", open: "never" }],
  ],
  outputDir: "test-results",
  use: {
    baseURL,
    locale: "pt-BR",
    trace: "retain-on-failure",
    screenshot: { mode: "on", fullPage: true },
    video: "retain-on-failure",
  },
  projects: [
    {
      name: "desktop-chromium",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1280, height: 900 },
      },
    },
    {
      name: "mobile-chromium",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
  webServer: {
    command: `"${python}" -m uvicorn backend.main:app --host 127.0.0.1 --port 8101`,
    cwd: repositoryRoot,
    url: baseURL + "/health",
    timeout: 120_000,
    reuseExistingServer: false,
    env: {
      DATABASE_PATH: "data/e2e.sqlite3",
      DEMO_MODE: "true",
      API_KEY: "",
      ALLOWED_HOSTS: "localhost,127.0.0.1,testserver",
      OLLAMA_MODEL: "",
      YOLO_WEIGHTS: "",
    },
  },
});
