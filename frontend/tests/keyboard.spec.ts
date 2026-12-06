import { expect, test } from "@playwright/test";
import type { Locator } from "@playwright/test";

test("keyboard play with enlarged text reaches evidence and submits a cited claim", async ({ page }) => {
  await page.goto("/");
  await page.addStyleTag({ content: ":root { font-size: 200%; }" });

  async function tabTo(control: Locator) {
    await expect(control).toBeEnabled();
    for (let step = 0; step < 40; step++) {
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
