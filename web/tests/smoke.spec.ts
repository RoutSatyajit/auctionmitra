import { expect, test } from "@playwright/test";

// Needs: docker compose up (backend + seed data) and `npm run dev`.

test("home shows stats and upcoming auctions", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("active auctions")).toBeVisible();
  await expect(page.locator('a[href^="/listings/"]').first()).toBeVisible();
});

test("search filters by state and opens a listing", async ({ page }) => {
  await page.goto("/search?state=Karnataka");
  await expect(page.getByText(/4\s+results/)).toBeVisible();
  await page.locator('a[href^="/listings/"]').first().click();
  await expect(page.getByText("Reserve price").first()).toBeVisible();
  await expect(page.getByText("Before you bid")).toBeVisible();
});

test("unknown listing shows not found", async ({ page }) => {
  await page.goto("/listings/00000000-0000-0000-0000-000000000000");
  await expect(page.getByText("This auction was not found")).toBeVisible();
});

test("language switch shows Hindi", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "हिंदी" }).click();
  await expect(page.getByText("सक्रिय नीलामियां")).toBeVisible();
});
