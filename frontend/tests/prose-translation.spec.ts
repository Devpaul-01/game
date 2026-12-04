import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";

const PROSE = "I accuse Elias. The public door opened at 6:12, according to the door log.";

async function openBuilder(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Accusation", exact: true }).click();
  await page.getByText("Describe your accusation in your own words", { exact: true }).click();
  await page.getByLabel("Accusation in your own words").fill(PROSE);
  await expect(page.getByRole("button", { name: "Translate draft" })).toBeDisabled();
  await page.getByLabel("Allow AI translation for this draft").check();
}

test("a translation can be reviewed and edited before a real submission", async ({ page }) => {
  await page.route("**/api/attempt/accusations/translate", async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({ prose: PROSE, consent: true });
    await route.fulfill({ json: {
      status: "ready",
      draft: { suspect: "elias", claims: [{ kind: "public_door_opening", time: "6:12", sources: ["E01"] }] },
    }});
  });
  const sent: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && new URL(request.url()).pathname === "/api/attempt/accusations") {
      sent.push(request.postDataJSON().draft.claims[0].time);
    }
  });
  await openBuilder(page);
  await page.getByRole("button", { name: "Translate draft" }).click();
  await expect(page.getByLabel("Suspect")).toHaveValue("");
  await page.getByRole("button", { name: "Load translation into builder" }).click();
  await expect(page.getByLabel("Suspect")).toHaveValue("elias");
  await expect(page.getByLabel("Public door log")).toBeChecked();
  const time = page.getByLabel("Door opening time");
  await expect(time).toHaveValue("6:12");
  await time.fill("6:13");
  expect(sent).toEqual([]);
  const [response] = await Promise.all([
    page.waitForResponse((candidate) =>
      candidate.request().method() === "POST"
      && new URL(candidate.url()).pathname === "/api/attempt/accusations", { timeout: 60_000 }),
    page.getByRole("button", { name: "Submit accusation" }).click(),
  ]);
  expect(response.ok()).toBe(true);
  expect(await response.json()).toMatchObject({ status: "unsupported", gap: "claim_not_established" });
  await expect(page.getByText(/The cited record does not establish this claim/)).toBeVisible();
  expect(sent).toEqual(["6:13"]);
});

test("translation failure preserves prose and the existing manual draft", async ({ page }) => {
  await page.route("**/api/attempt/accusations/translate", async (route) => {
    await route.fulfill({ json: { status: "timeout", draft: null } });
  });
  await openBuilder(page);
  await page.getByLabel("Suspect").selectOption("mara");
  await page.getByRole("button", { name: "Add claim" }).click();
  await page.getByLabel("After").fill("6:10");
  await page.getByRole("button", { name: "Translate draft" }).click();
  await expect(page.getByText(/Translation timed out/)).toBeVisible();
  await expect(page.getByLabel("Accusation in your own words")).toHaveValue(PROSE);
  await expect(page.getByLabel("Suspect")).toHaveValue("mara");
  await expect(page.getByLabel("After")).toHaveValue("6:10");
  const by = page.getByRole("textbox", { name: "By", exact: true });
  await by.fill("6:14");
  await expect(by).toHaveValue("6:14");
});
