import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

function nextStart(page: Page) {
  return page.waitForResponse((response) => (
    response.request().method() === "POST" && new URL(response.url()).pathname === "/api/attempt/start"
  ));
}

test("simultaneous first starts share one save in the same browser profile", async ({ page, context }) => {
  const other = await context.newPage();
  await Promise.all([page.goto("/"), other.goto("/")]);
  let firstSessionSeen!: () => void;
  const firstSession = new Promise<void>((resolve) => { firstSessionSeen = resolve; });
  let releaseFirstSession!: () => void;
  const holdFirstSession = new Promise<void>((resolve) => { releaseFirstSession = resolve; });
  let holdNext = true;
  await context.route("**/api/session", async (route) => {
    if (holdNext && route.request().method() === "POST") {
      holdNext = false;
      firstSessionSeen();
      await holdFirstSession;
    }
    await route.continue();
  });

  const starts = Promise.all([nextStart(page), nextStart(other)]);
  try {
    await page.getByRole("button", { name: "Start Investigation" }).click();
    await firstSession;
    await other.getByRole("button", { name: "Start Investigation" }).click();
    await expect.poll(() => other.evaluate(async () => (
      (await navigator.locks.query()).pending.some(({ name }) => name === "alibis-start-attempt")
    ))).toBe(true);
  } finally {
    releaseFirstSession();
  }
  const responses = await starts;
  for (const response of responses) expect(response.ok()).toBe(true);
  const [first, second] = await Promise.all(responses.map((response) => response.json()));
  expect(second.id).toBe(first.id);

  await page.getByRole("button", { name: "Inspect Gallery entrance" }).click();
  await expect(page.getByRole("button", { name: "Inspect Staff passage" })).toBeVisible();
  await other.reload();
  await other.getByRole("button", { name: "Continue Investigation" }).click();
  await expect(other.getByRole("button", { name: "Inspect Staff passage" })).toBeVisible();

  await context.clearCookies();
  await other.reload();
  await expect(other.getByRole("button", { name: "Start Investigation" })).toBeEnabled();
});
