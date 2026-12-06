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
