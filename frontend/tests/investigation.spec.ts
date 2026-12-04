import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

async function start(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await expect(page.getByRole("heading", { name: "Follow a lead" })).toBeVisible();
}

async function submitProof(page: Page) {
  const [response] = await Promise.all([
    page.waitForResponse((candidate) =>
      candidate.request().method() === "POST"
      && new URL(candidate.url()).pathname === "/api/attempt/accusations", { timeout: 60_000 }),
    page.getByRole("button", { name: "Submit accusation" }).click(),
  ]);
  expect(response.ok()).toBe(true);
  return response.json();
}

test("both opening leads are available and accepted work resumes in its browser", async ({ page, browser }) => {
  await start(page);
  await expect(page.getByRole("button", { name: "Inspect Gallery entrance" })).toBeVisible();
  const interview = page.getByRole("button", { name: "Interview Mara Vale" });
  await interview.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText("The public gallery door stayed shut after six.")).toBeVisible();
  await page.getByLabel("Evidence to present").selectOption("E01");
  await page.getByRole("button", { name: "Present evidence" }).click();
  await expect(page.getByText(/I stepped away before the closing round/)).toBeVisible();
  await expect(page.getByText("The public gallery door stayed shut after six.")).toBeVisible();
  await page.getByRole("button", { name: "Inspect Gallery entrance" }).click();
  await page.getByRole("button", { name: "Evidence", exact: true }).click();
  await page.getByRole("button", { name: "Public door log" }).click();
  await expect(page.getByText(/The sensor records no identity/)).toBeVisible();
  expect((await page.request.get("/api/attempt/evidence/E09")).status()).toBe(404);

  await page.reload();
  await page.getByRole("button", { name: "Continue Investigation" }).click();
  await page.getByRole("button", { name: "Interview Mara Vale" }).click();
  await expect(page.getByText(/I stepped away before the closing round/)).toBeVisible();

  const isolated = await browser.newContext({ baseURL: new URL(page.url()).origin });
  try {
    const fresh = await isolated.newPage();
    await start(fresh);
    await expect(fresh.getByRole("button", { name: "Inspect Staff passage" })).toHaveCount(0);
    expect((await fresh.request.get("/api/attempt/evidence/E02")).status()).toBe(404);
  } finally {
    await isolated.close();
  }
});

test("a structured proof closes the case only on explicit submission", async ({ page }) => {
  await start(page);
  for (const lead of [
    "Gallery entrance", "Display housing", "Gallery incident packet", "Lobby desk",
    "Staff passage", "Prep alcove", "Loading bay",
  ]) {
    await page.getByRole("button", { name: `Inspect ${lead}`, exact: true }).click();
  }
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await page.getByLabel("Suspect").selectOption("elias");
  await page.getByRole("button", { name: "Add claim" }).click();
  const windowClaim = page.getByRole("group", { name: "Claim 1", exact: true });
  await windowClaim.getByLabel("After").fill("6:10");
  await windowClaim.getByRole("textbox", { name: "By", exact: true }).fill("6:14");
  await windowClaim.getByLabel("Visitor photo", { exact: true }).check();
  await windowClaim.getByLabel("Staff incident photo").check();
  expect(await submitProof(page)).toMatchObject({ status: "unsupported", gap: "claims_do_not_identify" });
  await expect(page.getByText("The claims leave a gap in the identification.")).toBeVisible();
  await expect(windowClaim.getByLabel("After")).toHaveValue("6:10");

  await page.getByRole("button", { name: "Add claim" }).click();
  const roster = page.getByRole("group", { name: "Claim 2", exact: true });
  await roster.getByLabel("Claim type").selectOption("remover_on_roster");
  await roster.getByLabel("Display inspection").check();
  await roster.getByLabel("Handling access sheet").check();

  for (const [index, person, place, record] of [
    [3, "mara", "lobby desk", "Desk camera record"],
    [4, "jo", "loading bay", "Loading-bay camera record"],
  ] as const) {
    await page.getByRole("button", { name: "Add claim" }).click();
    const presence = page.getByRole("group", { name: `Claim ${index}`, exact: true });
    await presence.getByLabel("Claim type").selectOption("at_location");
    await presence.getByRole("combobox", { name: "Person", exact: true }).selectOption(person);
    await presence.getByRole("combobox", { name: "Location", exact: true }).selectOption(place);
    await presence.getByLabel("From").fill("6:09");
    await presence.getByLabel("Through").fill("6:15");
    await presence.getByLabel(record).check();
  }
  expect((await page.request.get("/api/attempt/proof")).status()).toBe(404);
  expect(await submitProof(page)).toMatchObject({ status: "supported" });
  await expect(page.getByRole("heading", { name: "What you proved" })).toBeVisible({ timeout: 12_000 });
  await expect(page.getByText("Elias Reed removed the miniature.")).toBeVisible();
  await expect(page.getByText("Loading-bay camera record")).toBeVisible();
  await expect(page.getByText("Courier inventory recording")).toHaveCount(0);
});
