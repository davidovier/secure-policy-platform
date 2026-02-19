import { test, expect } from "@playwright/test";

test.describe("Home Page", () => {
  test("renders home page", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle(/secure policy platform/i);
  });

  test("has navigation to dashboard", async ({ page }) => {
    await page.goto("/");
    const dashboardLink = page.getByRole("link", { name: /dashboard/i });
    await expect(dashboardLink).toBeVisible();
  });
});
