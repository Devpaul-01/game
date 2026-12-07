import { expect, test } from "@playwright/test";
import type { Locator, Page } from "@playwright/test";

function keyboardControls(page: Page) {
  async function tabTo(control: Locator) {
    await expect(control).toBeEnabled();
    for (let step = 0; step < 80; step++) {
      if (await control.evaluate((element) => element === document.activeElement)) return;
      await page.keyboard.press("Tab");
    }
    await expect(control).toBeFocused();
  }

  async function activate(name: string) {
    const button = page.getByRole("button", { name, exact: true });
    await tabTo(button);
    await expect(button).toHaveCSS("outline-style", "solid");
    await page.keyboard.press("Enter");
  }

  async function check(box: Locator, checked: boolean) {
    await tabTo(box);
    await page.keyboard.press("Space");
    await expect(box).toBeChecked({ checked });
  }

  async function choose(select: Locator, value: string) {
    const index = await select.locator("option").evaluateAll((options, wanted) => (
      options.findIndex((option) => (option as HTMLOptionElement).value === wanted)
    ), value);
    expect(index).toBeGreaterThanOrEqual(0);
    await tabTo(select);
    await page.keyboard.press("Home");
    for (let step = 0; step < index; step++) await page.keyboard.press("ArrowDown");
    await expect(select).toHaveValue(value);
  }

  async function type(field: Locator, value: string) {
    await tabTo(field);
    await page.keyboard.type(value);
    await expect(field).toHaveValue(value);
  }

  return { activate, tabTo, check, choose, type };
}

test("keyboard play with enlarged text reaches evidence and submits a cited claim", async ({ page }) => {
  await page.goto("/");
  await page.addStyleTag({ content: ":root { font-size: 200%; }" });
  const { activate, tabTo } = keyboardControls(page);

  await activate("Start Investigation");
  await activate("Inspect Gallery entrance");
  await expect(page.getByRole("button", { name: "Inspected", exact: true })).toBeDisabled();
  await activate("Evidence");
  await activate("Public door log");
  await expect(page.getByText("Source transcript", { exact: true })).toBeVisible();
  await expect(page.getByText(/The sensor records no identity/)).toBeVisible();

  await activate("Accusation");
  const suspect = page.getByRole("combobox", { name: "Suspect", exact: true });
  await tabTo(suspect);
  await page.keyboard.press("e");
  await expect(suspect).toHaveValue("elias");
  await activate("Add claim");
  const claimType = page.getByRole("combobox", { name: "Claim type", exact: true });
  await tabTo(claimType);
  await page.keyboard.press("End");
  await page.keyboard.press("ArrowUp");
  await expect(claimType).toHaveValue("public_door_opening");
  const time = page.getByRole("textbox", { name: "Door opening time", exact: true });
  await tabTo(time);
  await page.keyboard.type("6:12");
  const record = page.getByRole("checkbox", { name: "Public door log", exact: true });
  await tabTo(record);
  await page.keyboard.press("Space");
  await expect(record).toBeChecked();
  await expect.poll(() => page.evaluate(() => (
    document.documentElement.scrollWidth <= document.documentElement.clientWidth
  ))).toBe(true);

  const responsePromise = page.waitForResponse((response) => (
    response.request().method() === "POST" && new URL(response.url()).pathname === "/api/attempt/accusations"
  ));
  await activate("Submit accusation");
  const response = await responsePromise;
  expect(response.ok()).toBe(true);
  expect(await response.json()).toMatchObject({ status: "unsupported", gap: "irrelevant_claim" });
});


test("keyboard play at 200% text size solves the case and compares verified histories", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/");
  await page.addStyleTag({ content: ":root { font-size: 200%; }" });
  const { activate, check, choose, type } = keyboardControls(page);

  await activate("Start Investigation");
  for (const lead of [
    "Gallery entrance", "Display housing", "Gallery incident packet", "Lobby desk",
    "Staff passage", "Prep alcove", "Loading bay",
  ]) await activate(`Inspect ${lead}`);

  await activate("Evidence");
  await activate("Visitor photo");
  await expect(page.getByText("Source transcript", { exact: true })).toBeVisible();
  await expect(page.getByText(/6:10/).first()).toBeVisible();

  await activate("Accusation");
  await choose(page.getByRole("combobox", { name: "Suspect", exact: true }), "elias");
  async function addClaim(index: number, kind: string) {
    await activate("Add claim");
    const claim = page.getByRole("group", { name: `Claim ${index}`, exact: true });
    const selector = claim.getByRole("combobox", { name: "Claim type", exact: true });
    await expect(selector).toBeFocused();
    if (kind !== "removal_window") await choose(selector, kind);
    return claim;
  }
  const window = await addClaim(1, "removal_window");
  await type(window.getByRole("textbox", { name: "After", exact: true }), "6:10");
  await type(window.getByRole("textbox", { name: "By", exact: true }), "6:14");
  await check(window.getByRole("checkbox", { name: "Visitor photo", exact: true }), true);
  await check(window.getByRole("checkbox", { name: "Staff incident photo", exact: true }), true);

  const roster = await addClaim(2, "remover_on_roster");
  for (const name of ["Display inspection", "Handling access sheet"]) {
    await check(roster.getByRole("checkbox", { name, exact: true }), true);
  }
  for (const [index, person, place, name] of [
    [3, "mara", "lobby desk", "Desk camera record"],
    [4, "jo", "loading bay", "Loading-bay camera record"],
  ] as const) {
    const presence = await addClaim(index, "at_location");
    await choose(presence.getByRole("combobox", { name: "Person", exact: true }), person);
    await choose(presence.getByRole("combobox", { name: "Location", exact: true }), place);
    await type(presence.getByRole("textbox", { name: "From", exact: true }), "6:09");
    await type(presence.getByRole("textbox", { name: "Through", exact: true }), "6:15");
    await check(presence.getByRole("checkbox", { name, exact: true }), true);
  }
  await activate("Submit accusation");
  await expect(page.getByRole("heading", { name: "What you proved" })).toBeVisible();
  await expect(page.getByText("Elias Reed removed the miniature.")).toBeVisible();

  await activate("Ambiguity editor");
  const selection = page.getByRole("region", { name: "Evidence selection" });
  await check(selection.getByRole("checkbox", { name: "Loading-bay camera record" }), false);
  await check(selection.getByRole("checkbox", { name: "Unopened source 9" }), false);
  await activate("Run experiment");
  const current = page.getByRole("region", { name: "Current result" });
  await expect(current.getByText("A different remover fits the retained evidence.")).toBeVisible();
  await activate("Compare histories");
  const comparison = current.getByRole("table");
  await expect(comparison.getByRole("columnheader", { name: "What could have happened" })).toBeVisible();
  await expect(comparison.getByRole("cell", { name: "Jo Bell", exact: true })).toBeVisible();
  await expect.poll(() => page.evaluate(() => (
    document.documentElement.scrollWidth <= document.documentElement.clientWidth
  ))).toBe(true);
});
