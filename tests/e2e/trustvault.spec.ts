import { test, expect } from "@playwright/test";

const BASE = process.env.APP_URL || "http://localhost:3000";

test.describe("TrustVault End-to-End Flows", () => {
  test("Landing page: mode switch, live verify demo, fee calculator, language switch", async ({ page }) => {
    await page.goto(BASE);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

    // Switch language to Hindi
    await page.locator("#lang-select").selectOption("hi");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("परिवार");

    // Back to English and test verify demo buttons
    await page.locator("#lang-select").selectOption("en");
    await page.getByRole("button", { name: "Altered Copy" }).click();
    await expect(page.getByText("Altered", { exact: true }).first()).toBeVisible();

    await page.getByRole("button", { name: "Genuine Land Paper" }).click();
    await expect(page.getByText("Verified", { exact: true }).first()).toBeVisible();

    // Test remittance calculator
    await page.locator("#calc-amount").fill("2000");
    await expect(page.getByText("Family Saves")).toBeVisible();
  });

  test("Onboarding & Vault offline queue", async ({ page }) => {
    await page.goto(`${BASE}/vault`);
    await page.getByPlaceholder(/Home Rent Agreement/i).fill("Offline Test Deed");
    await page.getByRole("button", { name: /Save Offline|Encrypt & Save/i }).click();
    await expect(page.getByText("Offline Test Deed")).toBeVisible();
  });

  test("Verify page renders public status cleanly", async ({ page }) => {
    await page.goto(`${BASE}/verify`);
    await expect(page.getByRole("heading", { name: /Verify Any Record/i })).toBeVisible();
  });

  test("ZK selective disclosure, Scam Checker, and Settings routes load", async ({ page }) => {
    await page.goto(`${BASE}/zk`);
    await expect(page.getByRole("heading", { name: /Zero-Knowledge/i })).toBeVisible();

    await page.goto(`${BASE}/scam-check`);
    await expect(page.getByRole("heading", { name: /Scam Alerts/i })).toBeVisible();

    await page.goto(`${BASE}/settings`);
    await page.getByRole("button", { name: /High Contrast/i }).click();
    await expect(page.locator("html")).toHaveAttribute("data-contrast", "high");
  });
});
