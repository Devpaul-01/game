import { expect, test } from "@playwright/test";

test("an incomplete draft and the previous verdict reopen after reload", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await page.getByLabel("Suspect").selectOption("elias");
  await page.getByRole("button", { name: "Add claim" }).click();
  await page.getByLabel("Claim type").selectOption("public_door_opening");
  await page.getByLabel("Door opening time").fill("6:12");
  await page.getByLabel("Public door log").check();
  await page.getByRole("button", { name: "Submit accusation" }).click();
  await expect(page.getByText(/This claim does not help identify/)).toBeVisible({ timeout: 30_000 });
  await page.getByLabel("Door opening time").fill("6:");
  await page.getByText("Describe your accusation in your own words").click();
  await page.getByLabel("Accusation in your own words").fill("The door log is a separate event.");
  await expect(page.getByText("Draft saved.", { exact: true })).toBeVisible();

  await page.reload();
  await page.getByRole("button", { name: "Continue Investigation" }).click();
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await expect(page.getByLabel("Suspect")).toHaveValue("elias");
  await expect(page.getByLabel("Door opening time")).toHaveValue("6:");
  await page.getByText("Describe your accusation in your own words").click();
  await expect(page.getByLabel("Accusation in your own words")).toHaveValue("The door log is a separate event.");
  await page.getByText("Previous submission results (1)", { exact: true }).click();
  await expect(page.getByText(/This claim does not help identify/)).toBeVisible();
});

test("a lost draft-save response preserves the edit and retry reuses the committed revision", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await page.getByLabel("Suspect").selectOption("elias");
  await expect(page.getByText("Draft saved.", { exact: true })).toBeVisible();
  const before = await (await page.request.get("/api/attempt")).json();

  let interrupted = false;
  await page.route("**/api/attempt/work", async (route) => {
    if (!interrupted && route.request().method() === "PATCH") {
      const saved = await route.fetch();
      expect(saved.ok()).toBe(true);
      interrupted = true;
      await route.abort("failed");
    } else {
      await route.continue();
    }
  });
  await page.getByText("Describe your accusation in your own words").click();
  const prose = page.getByLabel("Accusation in your own words");
  await prose.fill("Compare the door log with the reports.");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(prose).toHaveValue("Compare the door log with the reports.");
  await expect(page.getByLabel("Suspect")).toHaveValue("elias");
  await expect(page.getByText("Draft saved.", { exact: true })).toHaveCount(0);

  await page.getByRole("button", { name: "Retry draft save" }).click();
  await expect(page.getByText("Draft saved.", { exact: true })).toBeVisible();
  const after = await (await page.request.get("/api/attempt")).json();
  expect(after.accusation_work.revision).toBe(before.accusation_work.revision + 1);
  expect(after.accusation_work.prose).toBe("Compare the door log with the reports.");
});
