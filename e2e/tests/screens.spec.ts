import { expect, test, type Page } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

// Not an assertion-heavy test: regenerates the real (unmocked) screenshots in docs/screenshots
// for light + dark at desktop and mobile widths. Run: npx playwright test screens
const here = path.dirname(fileURLToPath(import.meta.url));
const shots = path.resolve(here, "../../docs/screenshots");

const viewports = { desktop: { width: 1366, height: 860 }, mobile: { width: 390, height: 844 } } as const;

for (const theme of ["light", "dark"] as const) {
  for (const [device, viewport] of Object.entries(viewports)) {
    test(`screens ${theme} ${device}`, async ({ browser }) => {
      const context = await browser.newContext({ viewport, colorScheme: theme });
      await context.addInitScript((t) => localStorage.setItem("ajaia.theme", t), theme);
      const page = await context.newPage();
      const shot = (name: string) => page.screenshot({ path: `${shots}/${name}-${theme}-${device}.png` });

      await page.goto("/login");
      await shot("login");
      await page.getByRole("textbox", { name: "Email" }).fill("alice@ajaia.test");
      await page.getByRole("textbox", { name: "Password" }).fill("Password123!");
      await page.getByRole("button", { name: "Sign in" }).click();
      await expect(page.getByRole("region", { name: "My documents" })).toBeVisible();
      await shot("documents");

      await openDoc(page, "Welcome to Ajaia Docs");
      await shot("editor");

      await page.goto("/");
      await page.getByRole("link", { name: /Product launch/ }).first().click().catch(async () => {
        await page.getByRole("combobox").first().selectOption({ label: "Product launch" }).catch(() => undefined);
      });
      await page.waitForTimeout(800);
      await shot("project");
      await context.close();
    });
  }
}

async function openDoc(page: Page, title: string) {
  await page.getByRole("region", { name: "My documents" }).getByText(title).first().click();
  await expect(page.getByRole("textbox", { name: "Document body" })).toBeVisible();
  await page.waitForTimeout(600);
}
