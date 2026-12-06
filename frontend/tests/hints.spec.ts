import { expect, test } from "@playwright/test";

test("each hint is requested, gated by discoveries, and restored after reload", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Hints", exact: true }).click();
  const hints = page.getByRole("region", { name: "Hints", exact: true });
  await expect(hints.getByRole("listitem")).toHaveCount(0);
  await hints.getByRole("button", { name: "Request a hint" }).click();
  await expect(hints.getByText(/event type in the public door log/)).toBeVisible();
  await expect(hints.getByText(/visitor photo/)).toHaveCount(0);
  await expect(hints.getByRole("button", { name: "Request another hint" })).toHaveCount(0);

  await page.getByRole("button", { name: "Leads", exact: true }).click();
  for (const lead of ["Gallery entrance", "Display housing", "Gallery incident packet"]) {
    await page.getByRole("button", { name: `Inspect ${lead}`, exact: true }).click();
  }
  await page.getByRole("button", { name: "Hints", exact: true }).click();
  await expect(hints.getByRole("listitem")).toHaveCount(1);
  await hints.getByRole("button", { name: "Request another hint" }).click();
  await expect(hints.getByText(/in time order/)).toBeVisible();
  await expect(hints.getByText(/bound the removal/)).toHaveCount(0);
  await hints.getByRole("button", { name: "Request another hint" }).click();
  await expect(hints.getByText(/bound the removal/)).toBeVisible();
  await expect(hints.getByRole("button", { name: "Request another hint" })).toHaveCount(0);

  await page.reload();
  await page.getByRole("button", { name: "Continue Investigation" }).click();
  await page.getByRole("button", { name: "Hints", exact: true }).click();
  await expect(hints.getByRole("listitem")).toHaveCount(3);
  await expect(hints.getByText(/bound the removal/)).toBeVisible();
});
