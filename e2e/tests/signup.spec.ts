import { expect, test } from "@playwright/test";

// Invite-gated signup against the real API: wrong code is refused, the right code creates an
// account that lands signed in, and the new user can be found in another user's share picker.
test("signup with invite code, then discoverable for sharing", async ({ page }) => {
  const email = `new.user.${Date.now()}@example.com`;

  await page.goto("/login");
  await page.getByRole("link", { name: /Create an account/ }).click();
  await page.getByLabel("Name").fill("Dana Doe");
  await page.getByRole("textbox", { name: "Email" }).fill(email);
  await page.getByRole("textbox", { name: "Password" }).fill("correcthorse42");
  await page.getByLabel("Invite code").fill("wrong-code");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("alert")).toBeVisible();

  await page.getByLabel("Invite code").fill("ajaia-review-2026");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("region", { name: "My documents" })).toBeVisible();
  await expect(page.getByText("Dana Doe")).toBeVisible();

  // Alice can now share with the new account.
  await page.evaluate(() => localStorage.clear());
  await page.goto("/login");
  await page.getByRole("textbox", { name: "Email" }).fill("alice@ajaia.test");
  await page.getByRole("textbox", { name: "Password" }).fill("Password123!");
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.getByRole("region", { name: "My documents" }).getByText("Welcome to Ajaia Docs").first().click();
  await page.getByRole("button", { name: "Share", exact: true }).click();
  await expect(page.getByRole("dialog").getByLabel("Pick a teammate").locator("option", { hasText: email })).toHaveCount(1);
});
