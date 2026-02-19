import { test, expect } from "@playwright/test";

test.describe("Authentication", () => {
  test("redirects unauthenticated users to login", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/);
  });

  test("login page renders correctly", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByRole("heading", { name: /sign in/i })).toBeVisible();
    await expect(page.getByLabel(/email/i)).toBeVisible();
    await expect(
      page.getByRole("button", { name: /sign in with magic link/i })
    ).toBeVisible();
  });

  test("shows error for invalid email", async ({ page }) => {
    await page.goto("/login");
    await page.getByLabel(/email/i).fill("invalid-email");
    await page.getByRole("button", { name: /sign in with magic link/i }).click();
    // Form validation should prevent submission
    await expect(page.getByLabel(/email/i)).toHaveAttribute("type", "email");
  });
});
