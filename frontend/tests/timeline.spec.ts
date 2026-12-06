import { expect, test } from "@playwright/test";

test("the timeline files discovered records and keeps both witness accounts attributed", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Timeline", exact: true }).click();
  const recorded = page.getByRole("region", { name: "Recorded times" });
  const reported = page.getByRole("region", { name: "Reported times" });
  await expect(recorded.getByRole("heading", { name: "6:12 p.m." })).toBeVisible();
  await expect(reported.getByRole("heading", { name: "After six" })).toBeVisible();
  await expect(recorded.getByRole("listitem")).toHaveCount(1);
  await expect(reported.getByRole("listitem")).toHaveCount(1);

  await page.getByRole("button", { name: "Leads", exact: true }).click();
  await page.getByRole("button", { name: "Interview Mara Vale" }).click();
  await page.getByLabel("Evidence to present").selectOption("E01");
  await page.getByRole("button", { name: "Present evidence" }).click();
  await expect(page.getByText(/I stepped away before the closing round/)).toBeVisible();
  for (const lead of ["Gallery entrance", "Display housing", "Gallery incident packet"]) {
    await page.getByRole("button", { name: `Inspect ${lead}`, exact: true }).click();
  }
  await page.getByRole("button", { name: "Timeline", exact: true }).click();
  await expect(recorded.getByRole("heading", { level: 4 })).toHaveText(["6:10 p.m.", "6:12 p.m.", "6:14 p.m."]);
  await expect(reported.getByRole("heading", { level: 4 })).toHaveText(["After six", "Before the closing round"]);
  await expect(reported.getByText("Relative time, as reported")).toHaveCount(2);
  await expect(reported.getByText(/Witness claim.*Mara Vale/)).toHaveCount(2);
  await recorded.getByRole("button", { name: "Read Staff incident photo" }).click();
  await expect(page.getByRole("region", { name: "Timeline source" })
    .getByRole("heading", { name: "Staff incident photo" })).toBeVisible();
});
