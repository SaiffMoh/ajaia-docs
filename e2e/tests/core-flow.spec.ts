import { expect, test, type Page } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

// End-to-end against the real API and database (no mocks): create → format → rename → reload →
// share as editor/viewer → recipient sees it in "Shared with me" → viewer is read-only → import.
const here = path.dirname(fileURLToPath(import.meta.url));
const shots = path.resolve(here, "../../docs/screenshots");
const PASSWORD = "Password123!";

async function login(page: Page, email: string) {
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByRole("textbox", { name: "Password" }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("region", { name: "My documents" })).toBeVisible();
}

async function logout(page: Page) {
  await page.evaluate(() => localStorage.clear());
}

test("create, format, rename, persist, share and import", async ({ page }) => {
  const title = `E2E plan ${Date.now()}`;

  // Alice creates and formats a document.
  await login(page, "alice@ajaia.test");
  await page.getByRole("button", { name: "New document" }).click();
  const body = page.getByRole("textbox", { name: "Document body" });
  await expect(body).toBeVisible();

  await page.getByLabel("Document title").fill(title);
  await page.getByLabel("Document title").press("Enter");

  await body.click();
  await page.getByRole("button", { name: "Heading 1" }).click();
  await page.keyboard.type("Launch plan");
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Bold" }).click();
  await page.keyboard.type("Bold point");
  await page.getByRole("button", { name: "Bold" }).click();
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Bullet list" }).click();
  await page.keyboard.type("First item");
  await expect(page.getByText("Saved", { exact: true })).toBeVisible({ timeout: 10_000 });

  // Reload: formatting and title survive.
  const url = page.url();
  await page.reload();
  await expect(page.getByLabel("Document title")).toHaveValue(title);
  await expect(body.locator("h1")).toHaveText("Launch plan");
  await expect(body.locator("strong")).toHaveText("Bold point");
  await expect(body.locator("ul li")).toHaveText("First item");
  await page.screenshot({ path: `${shots}/e2e-editor-desktop.png` });

  // Share: Bob as editor, Carol as viewer.
  await page.getByRole("button", { name: "Share", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByPlaceholder("or type an email").fill("bob@ajaia.test");
  await dialog.getByLabel("Role", { exact: true }).selectOption("editor");
  await dialog.getByRole("button", { name: "Share", exact: true }).click();
  await expect(dialog.getByText("bob@ajaia.test")).toBeVisible();
  await dialog.getByPlaceholder("or type an email").fill("carol@ajaia.test");
  await dialog.getByLabel("Role", { exact: true }).selectOption("viewer");
  await dialog.getByRole("button", { name: "Share", exact: true }).click();
  await expect(dialog.getByText("carol@ajaia.test")).toBeVisible();
  await page.screenshot({ path: `${shots}/e2e-share-desktop.png` });
  await dialog.getByRole("button", { name: "Close" }).click();

  // Bob sees it under "Shared with me" and can edit.
  await logout(page);
  await login(page, "bob@ajaia.test");
  const shared = page.getByRole("region", { name: "Shared with me" });
  await expect(shared.getByText(title)).toBeVisible();
  await expect(page.getByRole("region", { name: "My documents" }).getByText(title)).toHaveCount(0);
  await page.screenshot({ path: `${shots}/e2e-documents-bob-desktop.png` });
  await shared.getByText(title).click();
  await expect(page.getByRole("toolbar", { name: "Formatting" })).toBeVisible();
  await body.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.press("Enter");
  await page.keyboard.type("Bob was here");
  await expect(page.getByText("Saved", { exact: true })).toBeVisible({ timeout: 10_000 });

  // Carol is a viewer: read-only, no toolbar, no share button.
  await logout(page);
  await login(page, "carol@ajaia.test");
  await page.goto(url);
  await expect(page.getByText("View only")).toBeVisible();
  await expect(page.getByRole("toolbar", { name: "Formatting" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Share", exact: true })).toHaveCount(0);
  await expect(body).toHaveAttribute("contenteditable", "false");
  await expect(body.getByText("Bob was here")).toBeVisible();
  await page.screenshot({ path: `${shots}/e2e-viewer-desktop.png` });

  // Import a Markdown file as a new document (Carol owns the import).
  await page.goto("/");
  await page.getByLabel("Import file").setInputFiles(path.resolve(here, "../fixtures/notes.md"));
  await expect(page.getByLabel("Document title")).toHaveValue("notes");
  await expect(body.locator("h1")).toHaveText("Meeting notes");
  await expect(body.locator("ul li").first()).toContainText("Ship the editor first");
  await expect(body.locator("ol li")).toHaveCount(2);
});
