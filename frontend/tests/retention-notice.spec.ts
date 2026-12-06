import { expect, test } from "@playwright/test";

test("the hosted cover shows save retention and the configured deletion contact before play", async ({ page, baseURL }) => {
  test.skip(!baseURL?.startsWith("https://"), "Run with the local HTTPS Playwright configuration.");
  await page.goto("/");
  await expect(page.getByText(/Clearing browser data removes access to your save/)).toBeVisible();
  await page.getByText("Save retention and deletion", { exact: true }).click();
  await expect(page.getByText(/current and earlier attempts after the playtest with no scheduled deletion/)).toBeVisible();
  await expect(page.getByText("For deletion inquiries, contact privacy@example.test.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Start Investigation" })).toBeEnabled();
  expect(await page.context().cookies()).toHaveLength(0);
});
