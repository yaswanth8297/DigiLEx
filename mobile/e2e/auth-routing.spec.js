import { expect, test } from "@playwright/test";

const MOCK_API_ORIGIN = "https://api.example.invalid";

function mockBackendRoutes(page, { role = "citizen", verificationStatus = null } = {}) {
  const user = {
    id: `${role}-user-1`,
    email: `${role}@digilex.example`,
    role,
    status: "active",
    verification_status: verificationStatus,
    language: "en",
    text_size: "normal",
  };

  return page.route(`${MOCK_API_ORIGIN}/api/v1/**`, async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    const method = route.request().method();

    if (path === "/api/v1/health") {
      return route.fulfill({ json: { status: "ok", version: "0.1.0", time: new Date().toISOString() } });
    }
    if (path === "/api/v1/public/stats") {
      return route.fulfill({
        json: {
          documents_processed: null,
          questions_answered: null,
          clauses_flagged: null,
          median_processing_seconds: null,
          window_days: 30,
        },
      });
    }
    if (path === "/api/v1/public/announcements/active") {
      return route.fulfill({ json: [] });
    }
    if (path === "/api/v1/auth/login" && method === "POST") {
      return route.fulfill({
        json: {
          access_token: "mock-access-token",
          refresh_token: "mock-refresh-token",
          token_type: "bearer",
          user,
        },
      });
    }
    if (path === "/api/v1/me") {
      return route.fulfill({ json: user });
    }
    if (path === "/api/v1/documents") {
      return route.fulfill({ json: [] });
    }
    if (path === "/api/v1/deadlines") {
      return route.fulfill({ json: [] });
    }
    if (path === "/api/v1/lawyer/dashboard") {
      return route.fulfill({
        json: {
          open_cases: 1,
          hearings_this_week: 0,
          overdue_tasks: 0,
          documents_processing: 0,
        },
      });
    }
    if (path === "/api/v1/lawyer/hearings/upcoming") {
      return route.fulfill({ json: [] });
    }
    if (path === "/api/v1/lawyer/cases") {
      return route.fulfill({ json: { items: [], total: 0, page: 1, page_size: 20 } });
    }
    return route.fulfill({ status: 404, json: { error: { code: "NOT_FOUND", message: "Not mocked" } } });
  });
}

async function seedConsentAndLogin(page, role, verificationStatus = null) {
  await mockBackendRoutes(page, { role, verificationStatus });
  // Accept consent via localStorage/Capacitor Preferences web fallback so login goes straight through.
  await page.addInitScript(() => {
    window.localStorage.setItem("CapacitorStorage.digilex_consent_accepted", "true");
    window.localStorage.setItem("digilex_consent_accepted", "true");
  });
}

async function fillLoginForm(page, email) {
  await page.locator("#login-email").fill(email);
  await page.locator("#login-password").fill("StrongPassword123");
  await page.locator('button[type="submit"]').click();

  // If the first-login consent modal appears, accept it cleanly.
  const consentCheckbox = page.locator('input[type="checkbox"]').first();
  if (await consentCheckbox.isVisible({ timeout: 1500 }).catch(() => false)) {
    await consentCheckbox.check();
    await page.getByRole("button", { name: /continue|agree/i }).last().click();
  }
}

test("visitor clicks Upload on home, logs in, lands on /documents/add", async ({ page }) => {
  await seedConsentAndLogin(page, "citizen");
  await page.goto("/");
  await page.getByRole("button", { name: /Upload a document/i }).first().click();
  await expect(page).toHaveURL(/\/login\?next=%2Fdocuments%2Fadd/);

  await fillLoginForm(page, "citizen@digilex.example");
  await expect(page).toHaveURL(/\/documents\/add$/);
});

test("visitor clicks Ask the AI on home, logs in, lands on /ask", async ({ page }) => {
  await seedConsentAndLogin(page, "citizen");
  await page.goto("/");
  await page.getByRole("button", { name: /Ask the AI/i }).first().click();
  await expect(page).toHaveURL(/\/login\?next=%2Fask/);

  await fillLoginForm(page, "citizen@digilex.example");
  await expect(page).toHaveURL(/\/ask$/);
});

test("verified lawyer login lands on /lawyer", async ({ page }) => {
  await seedConsentAndLogin(page, "lawyer", "verified");
  await page.goto("/login");
  await fillLoginForm(page, "lawyer@digilex.example");
  await expect(page).toHaveURL(/\/lawyer$/);
});

test("citizen opening /lawyer/cases sees the role mismatch message", async ({ page }) => {
  await seedConsentAndLogin(page, "citizen");
  await page.goto("/login?next=%2Flawyer%2Fcases");
  await fillLoginForm(page, "citizen@digilex.example");
  await expect(page).toHaveURL(/\/lawyer\/cases$/);
  await expect(page.getByRole("heading", { name: /different|role|access|permission/i })).toBeVisible();
  await expect(page.getByRole("link", { name: /go to my home|home|dashboard/i }).first()).toBeVisible();
});

test("unauthenticated visit to /admin redirects to /admin/login", async ({ page }) => {
  await mockBackendRoutes(page, { role: "citizen" });
  await page.goto("/admin");
  await expect(page).toHaveURL(/\/admin\/login$/);
});

test("open-redirect next=//evil.com is ignored and lands on citizen dashboard", async ({ page }) => {
  await seedConsentAndLogin(page, "citizen");
  await page.goto("/login?next=//evil.com");
  await fillLoginForm(page, "citizen@digilex.example");
  await expect(page).toHaveURL(/\/dashboard$/);
});

test("open-redirect next=https://evil.com is ignored and lands on citizen dashboard", async ({ page }) => {
  await seedConsentAndLogin(page, "citizen");
  await page.goto("/login?next=https://evil.com");
  await fillLoginForm(page, "citizen@digilex.example");
  await expect(page).toHaveURL(/\/dashboard$/);
});

test("lawyer mobile (360px): no overflow, Dashboard first, synced Citizen/Lawyer view switchers", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await seedConsentAndLogin(page, "lawyer", "verified");
  await page.goto("/login");
  await fillLoginForm(page, "lawyer@digilex.example");
  await expect(page).toHaveURL(/\/lawyer$/);

  const overflow = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  expect(overflow.scrollWidth).toBeLessThanOrEqual(overflow.clientWidth + 1);

  const mobileNavLinks = page.locator("nav.fixed a");
  const labels = (await mobileNavLinks.allInnerTexts()).map((s) => s.trim());
  expect(labels).toEqual(["Dashboard", "Cases", "Calendar", "Law Search", "Citizen"]);

  await mobileNavLinks.last().click();
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("link", { name: /Lawyer view/i }).first()).toBeVisible();

  await page.getByRole("link", { name: /Lawyer view/i }).first().click();
  await expect(page).toHaveURL(/\/lawyer$/);
});

test("citizen mobile (360px): never sees Lawyer view button", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await seedConsentAndLogin(page, "citizen");
  await page.goto("/login");
  await fillLoginForm(page, "citizen@digilex.example");
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("link", { name: /Lawyer view/i })).toHaveCount(0);
});
