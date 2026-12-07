import { defineConfig, devices } from "@playwright/test";

const channel = process.env.ALIBIS_E2E_CHANNEL;
if (channel && channel !== "chrome" && channel !== "msedge") {
  throw new Error("ALIBIS_E2E_CHANNEL must be chrome or msedge.");
}
const cert = process.env.ALIBIS_E2E_TLS_CERT;
const key = process.env.ALIBIS_E2E_TLS_KEY;
const https = Boolean(cert && key);
if ((cert || key) && (!https || !process.env.ALIBIS_DATABASE_URL)) {
  throw new Error("HTTPS browser tests require ALIBIS_E2E_TLS_CERT, ALIBIS_E2E_TLS_KEY, and ALIBIS_DATABASE_URL.");
}
const origin = `${https ? "https" : "http"}://127.0.0.1:48731`;

export default defineConfig({
  testDir: "./tests",
  timeout: 180_000,
  expect: { timeout: 15_000 },
  workers: 1,
  projects: [{ name: channel || "chromium", use: { ...devices["Desktop Chrome"], channel } }],
  use: { baseURL: origin, ignoreHTTPSErrors: https, launchOptions: { timeout: 120_000 } },
  webServer: {
    cwd: "..",
    command: "uv run --project backend --locked uvicorn --app-dir backend archive_of_small_alibis.preview:app --host 127.0.0.1 --port 48731",
    url: `${origin}/health/${https ? "ready" : "live"}`,
    ignoreHTTPSErrors: https,
    timeout: 180_000,
    stderr: "pipe",
    env: {
      GROQ_API_KEY: "",
      ALIBIS_PUBLIC_ORIGIN: https ? origin : "",
      ALIBIS_PLAYTEST_CONTACT: https ? "privacy@example.test" : "",
      ...(cert && key ? { UVICORN_SSL_CERTFILE: cert, UVICORN_SSL_KEYFILE: key } : {}),
    },
  },
});
