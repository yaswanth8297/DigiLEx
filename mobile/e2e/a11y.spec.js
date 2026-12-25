import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const MOCK_API_ORIGIN = "https://api.example.invalid";

function mockA11yBackend(page, { role = "citizen", verificationStatus = null } = {}) {
  const user = {
    id: `${role}-a11y-1`,
    email: `${role}@digilex.example`,
    role,
    status: "active",
    verification_status: verificationStatus,
    language: "en",
    text_size: "normal",
  };
  const sampleCase = {
    id: "case-1",
    owner_id: user.id,
    title: "Rao v. Sharma Tenancy Dispute",
    case_number: "OS/42/2026",
    court: "City Civil Court, Hyderabad",
    case_type: "Civil",
    stage: "Arguments",
    client_name: "Rao",
    opposite_party: "Sharma",
    status: "open",
    tags: ["tenancy"],
    created_at: "2026-12-01T10:00:00Z",
    next_hearing_date: "2026-12-30",
  };

  return page.route(`${MOCK_API_ORIGIN}/api/v1/**`, async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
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
    if (path === "/api/v1/public/announcements/active") return route.fulfill({ json: [] });
    if (path === "/api/v1/auth/login") {
      return route.fulfill({
        json: {
          access_token: "mock-access",
          refresh_token: "mock-refresh",
          token_type: "bearer",
          user,
        },
      });
    }
    if (path === "/api/v1/me") return route.fulfill({ json: user });
    if (path === "/api/v1/documents") return route.fulfill({ json: [] });
    if (path === "/api/v1/deadlines") return route.fulfill({ json: [] });
    if (path === "/api/v1/lawyer/dashboard") {
      return route.fulfill({
        json: { open_cases: 1, hearings_this_week: 1, overdue_tasks: 0, documents_processing: 0 },
      });
    }
    if (path === "/api/v1/lawyer/cases") {
      return route.fulfill({ json: { items: [sampleCase], total: 1, page: 1, page_size: 20 } });
    }
    if (path === "/api/v1/lawyer/cases/case-1") return route.fulfill({ json: sampleCase });
    if (path === "/api/v1/lawyer/cases/case-1/brief") {
      return route.fulfill({
        json: {
          id: "brief-1",
          case_id: "case-1",
          version: 1,
          generated_at: "2026-12-20T09:00:00Z",
          edited_by_user: false,
          is_stale: false,
          brief: {
            header: {
              case_id: "case-1",
              title: sampleCase.title,
              case_number: sampleCase.case_number,
              court: sampleCase.court,
              client_name: "Rao",
              opposite_party: "Sharma",
              stage: "Arguments",
              status: "open",
              next_hearing_date: "2026-12-30",
              days_to_next_hearing: 6,
            },
            snapshot: [
              { text: "Tenancy deposit refund claim.", sources: [{ source_kind: "case", ref_id: "case-1" }] },
            ],
            key_facts: [],
            chronology: [],
            claims_and_amounts: [],
            risks_and_issues: [],
            open_tasks: [],
            latest_notes: [],
            evidence: [],
            authorities: [],
            verify_points: [],
            disclaimer: "AI-assisted summary. Verify against the original documents before relying on it.",
          },
        },
      });
    }
    if (
      path.startsWith("/api/v1/lawyer/cases/case-1/") &&
      ["documents", "hearings", "notes", "tasks", "evidence", "authorities"].some((s) =>
        path.endsWith(`/${s}`),
      )
    ) {
      return route.fulfill({ json: [] });
    }
    if (path === "/api/v1/lawyer/cases/case-1/timeline") {
      return route.fulfill({ json: { case_id: "case-1", events: [] } });
    }
    if (path === "/api/v1/lawyer/cases/case-1/chat") {
      return route.fulfill({ json: { messages: [] } });
    }
    return route.fulfill({ status: 404, json: { error: { code: "NOT_FOUND", message: "Not mocked" } } });
  });
}

async function loginViaUi(page, role, verificationStatus = null) {
  await mockA11yBackend(page, { role, verificationStatus });
  await page.goto("/login");
  await page.locator("#login-email").fill(`${role}@digilex.example`);
  await page.locator("#login-password").fill("StrongPassword123");
  await page.locator('button[type="submit"]').click();
  const consentCheckbox = page.locator('input[type="checkbox"]').first();
  if (await consentCheckbox.isVisible({ timeout: 1500 }).catch(() => false)) {
    await consentCheckbox.check();
    await page.getByRole("button", { name: /continue|agree/i }).last().click();
  }
}

async function auditPage(page, label) {
  await page.waitForLoadState("networkidle");
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const seriousOrCritical = results.violations.filter(
    (v) => v.impact === "serious" || v.impact === "critical",
  );
  console.log(
    `AXE [${label}] total=${results.violations.length} serious_or_critical=${seriousOrCritical.length} ` +
      `ids=${results.violations.map((v) => `${v.id}(${v.impact})`).join(",") || "none"}`,
  );
  expect(seriousOrCritical, `axe serious/critical violations on ${label}`).toEqual([]);
}

test("axe audit: public home page", async ({ page }) => {
  await mockA11yBackend(page);
  await page.goto("/");
  await expect(page.getByRole("button", { name: /Upload a document/i }).first()).toBeVisible();
  await auditPage(page, "public-home");
});

test("axe audit: citizen dashboard", async ({ page }) => {
  await loginViaUi(page, "citizen");
  await expect(page).toHaveURL(/\/dashboard$/);
  await auditPage(page, "citizen-dashboard");
});

test("axe audit: lawyer case page", async ({ page }) => {
  await loginViaUi(page, "lawyer", "verified");
  await expect(page).toHaveURL(/\/lawyer$/);
  await page.goto("/lawyer/cases/case-1");
  await expect(page.getByText(/Rao v\. Sharma Tenancy Dispute/i)).toBeVisible();
  await auditPage(page, "lawyer-case-detail");
});

test("axe audit: admin login", async ({ page }) => {
  await mockA11yBackend(page);
  await page.goto("/admin/login");
  await expect(page.locator("#admin-email, input[type='email']").first()).toBeVisible();
  await auditPage(page, "admin-login");
});

async function switchToTeluguAndVerify(page, label) {
  const teBtn = page.getByRole("button", { name: "తెలుగు" }).first();
  if (await teBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
    await teBtn.click();
    await expect(page.locator("html")).toHaveAttribute("lang", "te");
  }
  const metrics = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  console.log(`OVERFLOW [${label}] scrollWidth=${metrics.scrollWidth} clientWidth=${metrics.clientWidth}`);
  expect(metrics.scrollWidth, `horizontal overflow on ${label}`).toBeLessThanOrEqual(
    metrics.clientWidth + 2,
  );
  await auditPage(page, `${label}-te`);
}

test("telugu axe & overflow audit: public home page", async ({ page }) => {
  await mockA11yBackend(page);
  await page.goto("/");
  await expect(page.getByRole("button", { name: "తెలుగు" }).first()).toBeVisible();
  await switchToTeluguAndVerify(page, "public-home");
});

test("telugu axe & overflow audit: citizen dashboard", async ({ page }) => {
  await loginViaUi(page, "citizen");
  await expect(page).toHaveURL(/\/dashboard$/);
  await switchToTeluguAndVerify(page, "citizen-dashboard");
});

test("telugu axe & overflow audit: lawyer case page", async ({ page }) => {
  await loginViaUi(page, "lawyer", "verified");
  await expect(page).toHaveURL(/\/lawyer$/);
  await page.goto("/lawyer/cases/case-1");
  await expect(page.getByText(/Rao v\. Sharma Tenancy Dispute/i)).toBeVisible();
  await switchToTeluguAndVerify(page, "lawyer-case-detail");
});

test("perf: public home page loads under 3s on throttled Fast 3G", async ({ page, context }) => {
  const cdp = await context.newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: 150,
    downloadThroughput: (1.6 * 1024 * 1024) / 8,
    uploadThroughput: (750 * 1024) / 8,
  });
  await mockA11yBackend(page);
  const start = Date.now();
  await page.goto("/", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("button", { name: /Upload a document/i }).first()).toBeVisible();
  const elapsedMs = Date.now() - start;
  console.log(`PERF [public-home Fast-3G] visible_ms=${elapsedMs}`);
  expect(elapsedMs).toBeLessThan(3000);
});

async function switchToDarkAndAudit(page, label) {
  const darkBtn = page.getByRole("button", { name: /Switch to dark theme/i }).first();
  await expect(darkBtn).toBeVisible();
  await darkBtn.click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await auditPage(page, `${label}-dark`);
}

test("dark theme axe audit: public home page", async ({ page }) => {
  await mockA11yBackend(page);
  await page.goto("/");
  await switchToDarkAndAudit(page, "public-home");
});

test("dark theme axe audit: citizen dashboard", async ({ page }) => {
  await loginViaUi(page, "citizen");
  await expect(page).toHaveURL(/\/dashboard$/);
  await switchToDarkAndAudit(page, "citizen-dashboard");
});

test("dark theme axe audit: lawyer case page", async ({ page }) => {
  await loginViaUi(page, "lawyer", "verified");
  await expect(page).toHaveURL(/\/lawyer$/);
  await page.goto("/lawyer/cases/case-1");
  await expect(page.getByText(/Rao v\. Sharma Tenancy Dispute/i)).toBeVisible();
  await switchToDarkAndAudit(page, "lawyer-case-detail");
});

test("dark theme axe audit: admin login", async ({ page }) => {
  await mockA11yBackend(page);
  await page.goto("/admin/login");
  await expect(page.locator("#admin-email, input[type='email']").first()).toBeVisible();
  await switchToDarkAndAudit(page, "admin-login");
});
