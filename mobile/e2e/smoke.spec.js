// Opt-in Playwright smoke test for the DigiLEx web build (Phase 7a).
// Not executed by default CI because Chromium is not preinstalled in this workspace.
//
// Run locally against a running backend + Vite build:
//   npm install -D @playwright/test && npx playwright install chromium
//   npx playwright test e2e/smoke.spec.js

import { expect, test } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:5173";

test("splash consent, language switch, and login screen render", async ({ page }) => {
  await page.goto(BASE_URL);
  await expect(page.getByText(/Understand legal documents/i)).toBeVisible();

  // Switch to Telugu and verify UI updates at runtime (FR2)
  await page.getByRole("button", { name: "తెలుగు" }).click();
  await expect(page.getByRole("button", { name: /అర్థమైంది/i })).toBeVisible();

  // Switch back to English and accept consent (FR27)
  await page.getByRole("button", { name: "English" }).click();
  await page.getByRole("button", { name: /I understand and agree/i }).click();

  await expect(page.getByRole("heading", { name: /Sign in/i })).toBeVisible();
  await expect(page.getByLabel(/Email address/i)).toBeVisible();
  await expect(page.getByLabel(/Password/i)).toBeVisible();
});
