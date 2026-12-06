import { expect, test } from "@playwright/test";

test("HTTPS saves use a private host cookie and reject foreign mutation origins", async ({ page, context, baseURL }) => {
  test.skip(!baseURL?.startsWith("https://"), "Run with the local HTTPS Playwright configuration.");
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await expect(page.getByRole("heading", { name: "Follow a lead" })).toBeVisible();

  const cookie = (await context.cookies(baseURL)).find((entry) => entry.name === "__Host-small-alibis");
  expect(cookie).toMatchObject({
    domain: "127.0.0.1", path: "/", sameSite: "Lax", secure: true, httpOnly: true,
  });
  expect(cookie?.expires).toBeGreaterThan(Date.now() / 1_000 + 364 * 86_400);
  expect(await page.evaluate(() => document.cookie.includes("__Host-small-alibis"))).toBe(false);

  const resume = await page.request.get("/api/attempt");
  expect(resume.ok()).toBe(true);
  const current = await resume.json();
  const foreign = await page.request.post("/api/attempt/restart", {
    headers: { Origin: "https://other.example" },
    data: { attempt_id: current.id, case_version: current.case_version, confirmed: true },
  });
  expect(foreign.status()).toBe(403);
  const unchanged = await page.request.get("/api/attempt");
  expect((await unchanged.json()).id).toBe(current.id);
  await page.reload();
  await page.getByRole("button", { name: "Continue Investigation" }).click();
  await expect(page.getByRole("heading", { name: "Follow a lead" })).toBeVisible();
});
