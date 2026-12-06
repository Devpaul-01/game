import { expect, test } from "@playwright/test";

test("canceling restart keeps work and confirmation opens a clean attempt", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await expect(page.getByRole("heading", { name: "Follow a lead" })).toBeVisible();
  const original = await (await page.request.get("/api/attempt")).json();
  const entrance = page.getByRole("button", { name: "Inspect Gallery entrance", exact: true });
  await entrance.click();
  await expect(page.getByRole("button", { name: "Inspect Staff passage", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await page.getByLabel("Suspect").selectOption("elias");
  await page.getByRole("button", { name: "Restart investigation", exact: true }).click();
  await expect(page.getByRole("region", { name: "Confirm restart" })).toBeVisible();
  await page.getByRole("button", { name: "Keep investigating" }).click();
  await expect(page.getByLabel("Suspect")).toHaveValue("elias");
  expect((await (await page.request.get("/api/attempt")).json()).id).toBe(original.id);

  await page.getByRole("button", { name: "Restart investigation", exact: true }).click();
  await page.getByRole("button", { name: "Start fresh investigation" }).click();
  await expect(entrance).toBeVisible();
  await expect(page.getByRole("button", { name: "Inspect Staff passage", exact: true })).toHaveCount(0);
  const current = await (await page.request.get("/api/attempt")).json();
  expect(current.id).not.toBe(original.id);
  expect(current.case_version).toBe(original.case_version);
  expect(current.evidence.map(({ id }: { id: string }) => id)).toEqual(["E01"]);
  const stale = await page.request.post("/api/attempt/inspections", {
    headers: { Origin: new URL(page.url()).origin },
    data: { attempt_id: original.id, case_version: original.case_version, lead: "entrance" },
  });
  expect(stale.status()).toBe(409);
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await expect(page.getByLabel("Suspect")).toHaveValue("");
});
