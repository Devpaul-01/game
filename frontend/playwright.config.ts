import { defineConfig, devices } from "@playwright/test";

const origin = "http://127.0.0.1:48731";

export default defineConfig({
  testDir: "./tests",
  timeout: 180_000,
  expect: { timeout: 15_000 },
  workers: 1,
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  use: { baseURL: origin, launchOptions: { timeout: 120_000 } },
  webServer: {
    cwd: "..",
    command: "uv run --project backend --locked uvicorn --app-dir backend archive_of_small_alibis.preview:app --host 127.0.0.1 --port 48731",
    url: `${origin}/health/live`,
    timeout: 180_000,
    stderr: "pipe",
    env: { GROQ_API_KEY: "" },
  },
});
