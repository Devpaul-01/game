import { expect, test } from "@playwright/test";

test("a timeline annotation links a record and both preserved witness accounts", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Investigation" }).click();
  await page.getByRole("button", { name: "Interview Mara Vale" }).click();
  await page.getByLabel("Evidence to present").selectOption("E01");
  await page.getByRole("button", { name: "Present evidence" }).click();
  await expect(page.getByText(/I stepped away before the closing round/)).toBeVisible();
  await page.getByRole("button", { name: "Timeline", exact: true }).click();
  await page.getByRole("button", { name: "Annotate 6:12 p.m." }).click();
  const notebook = page.getByRole("region", { name: "Notebook", exact: true });
  await expect(notebook.getByLabel("Entry type")).toHaveValue("annotation");
  await expect(notebook.getByLabel("Public door log")).toBeChecked();
  await expect(notebook.getByLabel("Courier inventory recording")).toHaveCount(0);
  await notebook.getByLabel("Mara Vale, statement 1").check();
  await notebook.getByLabel("Mara Vale, statement 2").check();
  await notebook.getByLabel("Note text").fill("Compare the door log with both accounts.");
  await notebook.getByRole("button", { name: "Save note", exact: true }).click();
  await expect(notebook.getByText("Note saved.")).toBeVisible();
  const linked = notebook.getByRole("region", { name: "Linked source" });
  await notebook.getByRole("button", { name: "Open Mara Vale, statement 1" }).click();
  await expect(linked.getByText(/The public gallery door stayed shut after six/)).toBeVisible();
  await notebook.getByRole("button", { name: "Open Mara Vale, statement 2" }).click();
  await expect(linked.getByText(/I stepped away before the closing round/)).toBeVisible();
  await notebook.getByRole("button", { name: "Open Public door log" }).click();
  await expect(linked.getByRole("heading", { name: "Public door log" })).toBeVisible();

  await page.reload();
  await page.getByRole("button", { name: "Continue Investigation" }).click();
  await page.getByRole("button", { name: "Timeline", exact: true }).click();
  await expect(page.getByRole("region", { name: "Your annotations" })
    .getByText("Compare the door log with both accounts.")).toBeVisible();
  await page.getByRole("button", { name: "Notebook", exact: true }).click();
  await notebook.getByRole("button", { name: "Edit entry" }).click();
  await expect(notebook.getByLabel("Mara Vale, statement 2")).toBeChecked();
  await notebook.getByLabel("Note text").fill("Keep these accounts separate.");
  await notebook.getByRole("button", { name: "Save note", exact: true }).click();
  await expect(notebook.getByText("Keep these accounts separate.")).toBeVisible();
  await expect(notebook.getByText("Compare the door log with both accounts.")).toHaveCount(0);
});
