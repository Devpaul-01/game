import { expect, test } from "@playwright/test";

test("live consent and provider failure preserve the question until a prepared reply is chosen", async ({ page }) => {
  const dispatched: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().endsWith("/interviews/mara/live")) {
      dispatched.push(request.postDataJSON().mode);
    }
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Interview Mara Vale" }).click();
  await page.getByRole("button", { name: "Ask in your own words" }).click();
  await expect(page.getByText(/Groq processes your question/)).toBeVisible();
  await page.getByLabel("Your question").fill("What could you see when the door opened?");
  await page.getByLabel("Record for this question").selectOption("E01");
  const send = page.getByRole("button", { name: "Send live question" });
  await expect(send).toBeDisabled();
  expect(dispatched).toEqual([]);
  await page.getByLabel("Allow live interview processing").check();
  await send.click();
  await expect(page.getByText(/Live replies are unavailable/)).toBeVisible();
  await expect(page.getByLabel("Your question")).toHaveValue("What could you see when the door opened?");
  await expect(page.getByLabel("Record for this question")).toHaveValue("E01");
  await expect(page.getByText(/I stepped away before the closing round/)).toHaveCount(0);
  await page.getByRole("button", { name: "Use prepared reply" }).click();
  await expect(page.getByText(/I stepped away before the closing round/)).toBeVisible();
  await expect(page.getByText("Prepared reply", { exact: true })).toBeVisible();
  await expect(page.getByText(/The public gallery door stayed shut after six/)).toBeVisible();
  expect(dispatched).toEqual(["live", "prepared"]);

  await page.reload();
  await page.getByRole("button", { name: "Continue Investigation" }).click();
  await page.getByRole("button", { name: "Interview Mara Vale" }).click();
  await expect(page.getByText(/I stepped away before the closing round/)).toBeVisible();
  await expect(page.getByText("Prepared reply", { exact: true })).toBeVisible();
});
