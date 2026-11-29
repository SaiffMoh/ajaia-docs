import { expect, test, type Browser, type Page } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

// Two real users in two browser contexts against the real API: presence, "updated by someone
// else", version history restore, and access inherited through a shared project.
const here = path.dirname(fileURLToPath(import.meta.url));
const shots = path.resolve(here, "../../docs/screenshots");
const PASSWORD = "Password123!";

async function signedIn(browser: Browser, email: string): Promise<Page> {
  const context = await browser.newContext({ viewport: { width: 1366, height: 860 } });
  const page = await context.newPage();
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByRole("textbox", { name: "Password" }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("region", { name: "My documents" })).toBeVisible();
  return page;
}

async function typeAndSave(page: Page, text: string) {
  const body = page.getByRole("textbox", { name: "Document body" });
  await body.click();
  await page.keyboard.press("Control+End");
  await page.keyboard.press("Enter");
  await page.keyboard.type(text);
  await expect(page.getByText("Saved", { exact: true })).toBeVisible({ timeout: 10_000 });
}

test("presence, live update and history restore between two editors", async ({ browser }) => {
  const alice = await signedIn(browser, "alice@ajaia.test");
  const bob = await signedIn(browser, "bob@ajaia.test");

  // Alice creates a doc and shares it with Bob as editor.
  const title = `Collab ${Date.now()}`;
  await alice.getByRole("button", { name: "New document" }).click();
  await alice.getByLabel("Document title").fill(title);
  await alice.getByLabel("Document title").press("Enter");
  await typeAndSave(alice, "Version one from Alice");
  await alice.getByRole("button", { name: "Share", exact: true }).click();
  const dialog = alice.getByRole("dialog");
  await dialog.getByPlaceholder("or type an email").fill("bob@ajaia.test");
  await dialog.getByLabel("Role", { exact: true }).selectOption("editor");
  await dialog.getByRole("button", { name: "Share", exact: true }).click();
  await expect(dialog.getByText("bob@ajaia.test")).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();

  // Bob opens it: both see each other in the presence list.
  await bob.goto(alice.url());
  await expect(bob.getByRole("list", { name: "People in this document" }).getByLabel(/Alice/)).toBeVisible({ timeout: 15_000 });
  await expect(alice.getByRole("list", { name: "People in this document" }).getByLabel(/Bob/)).toBeVisible({ timeout: 15_000 });

  // Bob edits; Alice (no unsaved edits) gets a non-blocking "updated" bar and loads the change.
  await typeAndSave(bob, "Bob's addition");
  await expect(alice.getByText(/updated this document/)).toBeVisible({ timeout: 15_000 });
  await alice.screenshot({ path: `${shots}/e2e-presence-updated-desktop.png` });
  await alice.getByRole("button", { name: "Load changes" }).click();
  await expect(alice.getByRole("textbox", { name: "Document body" }).getByText("Bob's addition")).toBeVisible();

  // History: Alice restores the version before Bob's edit; the restore is itself a new version.
  await alice.getByRole("button", { name: "Version history" }).click();
  const drawer = alice.getByRole("dialog");
  await expect(drawer.getByText("Current")).toBeVisible();
  const entries = drawer.getByRole("listitem");
  await expect(entries).not.toHaveCount(1);
  await entries.last().click();
  await expect(drawer.getByLabel("Version preview")).toContainText("Version one from Alice");
  await alice.screenshot({ path: `${shots}/e2e-history-desktop.png` });
  await drawer.getByRole("button", { name: "Restore this version" }).click();
  await expect(alice.getByRole("textbox", { name: "Document body" }).getByText("Bob's addition")).toHaveCount(0);
  await expect(alice.getByRole("textbox", { name: "Document body" })).toContainText("Version one from Alice");

  await alice.context().close();
  await bob.context().close();
});

test("project membership grants access to every document inside", async ({ browser }) => {
  const alice = await signedIn(browser, "alice@ajaia.test");
  const name = `Project ${Date.now()}`;

  // Alice creates a project and adds Carol as viewer.
  await alice.getByRole("button", { name: "New project" }).first().click();
  await alice.getByRole("textbox", { name: "Project name" }).first().fill(name);
  await alice.getByRole("textbox", { name: "Project name" }).first().press("Enter");
  await expect(alice.getByRole("textbox", { name: "Project name" }).or(alice.getByRole("heading", { name }))).toBeVisible();
  await alice.getByRole("button", { name: "Members" }).click();
  const members = alice.getByRole("dialog");
  await members.getByPlaceholder("or type an email").fill("carol@ajaia.test");
  await members.getByLabel("Role", { exact: true }).selectOption("viewer");
  await members.getByRole("button", { name: /Add|Share|Invite/ }).click();
  await expect(members.getByText("carol@ajaia.test")).toBeVisible();
  await members.getByRole("button", { name: "Close" }).click();

  // A document created inside the project, never shared directly with Carol.
  await alice.getByRole("button", { name: "New document" }).click();
  const docTitle = `In ${name}`;
  await alice.getByLabel("Document title").fill(docTitle);
  await alice.getByLabel("Document title").press("Enter");
  await typeAndSave(alice, "Visible to project members");
  const docUrl = alice.url();
  await alice.screenshot({ path: `${shots}/e2e-project-doc-desktop.png` });

  // Carol reaches it through the project, read-only.
  const carol = await signedIn(browser, "carol@ajaia.test");
  await expect(carol.getByRole("region", { name: "Shared with me" }).getByText(docTitle)).toBeVisible();
  await expect(carol.getByRole("region", { name: "Shared with me" }).getByText(`Viewer · via project ${name}`)).toBeVisible();
  await carol.screenshot({ path: `${shots}/e2e-project-carol-desktop.png` });
  await carol.goto(docUrl);
  await expect(carol.getByText("View only")).toBeVisible();
  await expect(carol.getByRole("textbox", { name: "Document body" })).toHaveAttribute("contenteditable", "false");

  await alice.context().close();
  await carol.context().close();
});
