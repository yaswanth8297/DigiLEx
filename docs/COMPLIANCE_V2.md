# DigiLEx v2 Compliance, Security, Performance & Hardening Report (R13)

Audited on **2026-12-24** against `AGENTS.md`, `docs/PRD.md`, and `docs/V2_SPEC.md` (branch `v2/R13-hardening`). All metrics below are strictly measured script outputs.

---

## 1. Requirement Matrix (`L1–L17`, `A1–A13`, `H1–H9`, `D1–D5`)

### Lawyer Module (`L1–L17`)

| ID | Feature | Priority | Status | Evidence (file & test) | Known Limitations |
| --- | --- | --- | --- | --- | --- |
| L1 | Lawyer registration and profile | Must | **Met** | `backend/app/api/{auth,lawyer}.py`, `mobile/src/pages/LawyerRegisterPage.jsx`, `mobile/src/layouts/LawyerLayout.jsx` · `tests/test_roles_and_lawyer_auth.py`, `tests/test_permission_matrix.py` | Pending lawyers remain limited to citizen routes until admin approval. |
| L2 | Case workspace | Must | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/{LawyerDashboardPage,LawyerCasesPage,LawyerCaseDetailPage}.jsx` · `tests/test_lawyer_cases.py` | 404 isolation between lawyers. |
| L3 | Case documents | Must | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerDocumentsTab.jsx` · `tests/test_lawyer_cases.py` | Upload into case or link existing owned doc. |
| L4 | Pre-trial case brief | Must | **Met** | `backend/app/services/case_brief.py`, `backend/app/prompts/brief_v1.txt`, `mobile/src/components/lawyer/LawyerBriefTab.jsx` · `tests/test_lawyer_ai.py`, `scripts/evaluate_brief.py` | Deterministic eval: `21/21` (`100.0%`) sourced statements. Live LLM eval pending `--use-llm`. |
| L5 | Hearing diary and calendar | Must | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerHearingsTab.jsx`, `mobile/src/pages/LawyerCalendarPage.jsx`, `mobile/src/features/notifications.js` · `tests/test_lawyer_cases.py` | 7d / 1d / morning reminder offsets. |
| L6 | Case-scoped AI chat | Must | **Met** | `backend/app/services/chat.py`, `mobile/src/components/lawyer/LawyerChatTab.jsx` · `tests/test_lawyer_ai.py` | Multi-doc + law corpus citations; prompt injection contained. |
| L7 | Case timeline | Should | **Met** | `backend/app/services/timeline.py`, `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerCaseDetailPage.jsx` · `tests/test_lawyer_cases.py` | Includes documents, deadlines, hearings, and notes. |
| L8 | Notes and annotations | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerCaseDetailPage.jsx` · `tests/test_lawyer_cases.py` | Case- and clause-level notes with voice dictation. |
| L9 | Case tasks | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/{LawyerDashboardPage,LawyerCaseDetailPage}.jsx` · `tests/test_lawyer_cases.py` | Due dates, priority, overdue counter. |
| L10 | Authorities and law search | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerLawSearchPage.jsx` · `tests/test_lawyer_cases.py` | FTS + vector law corpus search, save to case. |
| L11 | Professional review mode | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerDocumentsTab.jsx` · `tests/test_lawyer_ai.py` | Toggle between `professional` and `plain`. |
| L12 | Lawyer drafts | Should | **Met** | `backend/app/services/lawyer_drafts.py`, `backend/app/api/lawyer.py` · `tests/test_lawyer_ai.py` | Prefixed "Draft for lawyer review". |
| L13 | Document comparison | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerDocumentsTab.jsx` · `tests/test_lawyer_ai.py` | In-case reuse of compare service. |
| L14 | Court-room offline mode | Should | **Met** | `mobile/src/features/offlineDb.js`, `mobile/src/pages/LawyerCaseDetailPage.jsx` | Dexie v2 `lawyerCases` cache. Physical phone check pending. |
| L15 | Case file export | Should | **Partly met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerBriefTab.jsx`, `mobile/src/index.css` | Web print stylesheet PDF + native Share sheet. Android Telugu PDF font rendering pending real-device check. |
| L16 | Evidence and witness checklist | Could | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerCaseDetailPage.jsx` · `tests/test_lawyer_cases.py` | Exhibit/witness CRUD with statuses. |
| L17 | Client directory and share | Could | **Missing** | — | Deferred Could feature; not in R1–R13 scope. |

### Admin Portal (`A1–A13`)

Every admin write route calls `audit()` (enforced by `tests/test_admin_api.py::test_every_admin_write_route_creates_an_audit_row`). Zero admin routes return document text, clause text, chat text, or case briefs. Admin UI is lazy-loaded and excluded from APK builds (`MARKER_WHEN_FALSE=0`).

| ID | Module | Status | Evidence (file & test) | Notes |
| --- | --- | --- | --- | --- |
| A1 | Dashboard | **Met** | `backend/app/api/admin_read.py`, `mobile/src/admin/AdminDashboardPage.jsx` · `tests/test_admin_api.py` | SQL aggregates + inline SVG charts. |
| A2 | Users | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminUsersPage.jsx` · `tests/test_admin_api.py` | Full data delete & role change require recent password. |
| A3 | Lawyer verification | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminLawyersPage.jsx` · `tests/test_admin_api.py` | Approve, reject with reason, revoke. |
| A4 | Audit log | **Met** | `backend/app/services/audit.py`, `alembic/versions/0005_*`, `mobile/src/admin/AdminLogTablePage.jsx` · `tests/test_audit_logs_settings_public.py` | Append-only PG trigger + CSV export. |
| A5 | System logs | **Met** | `backend/app/services/{request_logs,llm_usage}.py`, `mobile/src/admin/AdminLogTablePage.jsx` · `tests/test_audit_logs_settings_public.py` | Metadata only; no bodies/prompts/tokens. |
| A6 | Security events | **Met** | `backend/app/services/security_events.py`, `mobile/src/admin/AdminLogTablePage.jsx` · `tests/test_admin_auth.py` | Login failures, lockouts, role changes. |
| A7 | Content | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminContentPage.jsx` · `tests/test_admin_api.py` | EN/TE CRUD + law JSON ingest. |
| A8 | AI controls | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminAiPage.jsx` · `tests/test_admin_api.py` | Fixed-prompt test call; no user data. |
| A9 | Feature flags & maintenance | **Met** | `backend/app/services/settings_store.py`, `mobile/src/admin/AdminSettingsPage.jsx` · `tests/test_audit_logs_settings_public.py` | 30 s cache + 503 maintenance mode. |
| A10 | Announcements | **Met** | `backend/app/api/{admin_read,admin_write,public}.py`, `mobile/src/admin/AdminAnnouncementsPage.jsx` · `tests/test_admin_api.py` | Scheduled EN/TE UTC banners. |
| A11 | Feedback review | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminFeedbackPage.jsx` · `tests/test_admin_api.py` | Question, answer, cited sources, resolve note. |
| A12 | Data & retention | **Met** | `backend/app/services/request_logs.py`, `backend/app/api/admin_write.py`, `mobile/src/admin/AdminSettingsPage.jsx` · `tests/test_audit_logs_settings_public.py` | Retention cleanup + deletion job. |
| A13 | Admin accounts | **Met** | `backend/app/api/{admin_auth,admin_write}.py`, `mobile/src/admin/AdminAccountsPage.jsx` · `tests/test_admin_auth.py`, `tests/test_admin_api.py` | TOTP 2FA, recovery codes, memory-only token. |

### Public Home Page (`H1–H9`)

| ID | Section | Status | Evidence (file & test) | Notes |
| --- | --- | --- | --- | --- |
| H1 | Header | **Met** | `mobile/src/layouts/PublicLayout.jsx` · `mobile/e2e/a11y.spec.js` | Logo, EN/TE switch, Log in, Get started, For lawyers. |
| H2 | Hero | **Met** | `mobile/src/pages/PublicHomePage.jsx` · `mobile/e2e/auth-routing.spec.js` | Upload, Ask the AI, Find legal aid buttons. |
| H3 | Metrics strip | **Met** | `backend/app/api/public.py`, `mobile/src/pages/PublicHomePage.jsx` · `tests/test_audit_logs_settings_public.py` | Counts `< 50` returned as `null` → capability fallback text. |
| H4 | Feature grid | **Met** | `mobile/src/pages/PublicHomePage.jsx` | 10 citizen cards with action buttons. |
| H5 | How it works | **Met** | `mobile/src/pages/PublicHomePage.jsx` | 3-step summary. |
| H6 | Languages & accessibility | **Met** | `mobile/src/pages/PublicHomePage.jsx` · `mobile/e2e/a11y.spec.js` | EN/TE, voice, large text. |
| H7 | Privacy & trust | **Met** | `mobile/src/pages/PublicHomePage.jsx` | Masking, delete data, disclaimer. |
| H8 | For lawyers | **Met** | `mobile/src/pages/{PublicHomePage,ForLawyersPage}.jsx` | Links to `/lawyer/register` and `/login?next=/lawyer/cases`. |
| H9 | Footer | **Met** | `mobile/src/layouts/PublicLayout.jsx`, `/legal-aid`, `/glossary`, `/privacy`, `/terms` | Public links, no admin link. |

### Redesign (`D1–D5`)

| ID | Area | Status | Evidence (file & test) | Notes |
| --- | --- | --- | --- | --- |
| D1 | Civic Clarity palette | **Met** | `mobile/tailwind.config.js`, `mobile/src/index.css`, `mobile/src/components/LanguageToggle.jsx` · `mobile/e2e/a11y.spec.js` | 0 hard-coded hex colors; contrast fixed (`4.4:1` → `6.7:1`). |
| D2 | Bundled typography | **Met** | `@fontsource/{inter,noto-sans-telugu,source-serif-4}`, `mobile/src/main.jsx` | Offline bundled; EN `1.6` / TE `1.75` line-height, zero TE letter-spacing. |
| D3 | Role layouts | **Met** | `mobile/src/layouts/{PublicLayout,CitizenLayout,LawyerLayout,AdminLayout}.jsx` · `mobile/e2e/auth-routing.spec.js` | 4 distinct responsive shells; lawyer & admin lazy-loaded. |
| D4 | Shared UI library | **Met** | `mobile/src/components/ui/` (14 components), `/dev/style` (dev-only) | `module` accent prop on all components. |
| D5 | Accessibility | **Partly met** | `mobile/e2e/a11y.spec.js` (EN + TE) | Automated axe WCAG 2.0/2.1 AA: **`0` violations** and **`0` horizontal overflow** on EN/TE audited pages. Manual TalkBack & 200% scaling on physical Android phones still pending. |

---

## 2. Security Audit Summary

- **OpenAPI permission matrix:** `119/119` routes classified and enforced (`tests/test_permission_matrix.py`).
- **Rate limits:** enforced on user login (`5/min`), admin login (`3/min` per IP + account, 5-fail lockout), and all AI routes (`chat`, `compare`, `drafts`, `lawyer` brief/chat/drafts/compare).
- **Security headers:** added in `backend/app/main.py` (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `X-Request-ID`) and verified in `tests/test_health.py`; SPA headers + CSP live in `mobile/vercel.json`.
- **Admin token handling:** strictly in-memory (`mobile/src/admin/adminStore.js`); zero `localStorage`/`sessionStorage` usage; 30-min expiry; `aud=digilex-admin` rejected by user routes.
- **Secrets, logs & binaries:** zero secret regex matches in tracked files; zero unsafe log lines referencing prompts/passwords/tokens/secrets/doc text; `.env`, `recovery-codes.txt`, `.jks`, `.keystore`, `.exe` untracked. Only large tracked asset is `docs/DigiLEx_Official_Project_Brief.pdf` (`2.01 MB`).
- **Open redirects & prompt injection:** `//evil.com` and `https://evil.com` blocked (`mobile/e2e/auth-routing.spec.js`); prompt injections contained inside `<sources>` (`tests/test_rag_chat.py`, `tests/test_lawyer_ai.py`).
- **Dependency audits (recorded honestly — not force-upgraded before review):**
  - **`npm audit` (`mobile/`):** 2 vulnerabilities — `i18next` (**moderate**, breaking major bump to `27.x`), `tar` (**high**, transitive dep via Capacitor CLI, fix available).
  - **`pip-audit` (`backend/requirements.txt`):** `239` advisories across 7 pinned packages (`python-multipart==0.0.20`, `pyjwt==2.10.1`, `cryptography==44.0.0`, `pypdf==5.1.0`, `pillow==11.1.0`, `pytest==8.3.4`, `starlette==0.41.3`). Schedule a dedicated dependency-refresh branch with regression tests after the review.

---

## 3. Performance & Bundle Sizes

- **Lazy loading:** both **admin** (`AdminRoutes`) and **lawyer** (`LawyerLayout` + 5 lawyer pages) are lazy-loaded via `React.lazy()`.
- **Measured `mobile/dist/assets/` bundle sizes (`VITE_ENABLE_ADMIN=true`):**
  - Main bundle `index-DYDyYoP3.js`: **`1,110.75 KB`** (`1,137.41 kB` raw / **`383.05 kB` gzip**, down from `1,170.11 KB` before lazy-loading lawyer routes).
  - CSS `index-ByKk5cq1.css`: **`56.94 KB`** (`58.31 kB` raw / `9.58 kB` gzip).
  - Lazy `AdminRoutes`: **`48.50 KB`** (`49.67 kB` raw / `13.11 kB` gzip) — **excluded completely when `VITE_ENABLE_ADMIN=false` (`MARKER_WHEN_FALSE=0`)**.
  - Lazy lawyer chunks: `LawyerCaseDetailPage` (`32.47 KB`), `LawyerCasesPage` (`7.37 KB`), `LawyerLayout` (`5.65 KB`), `lawyer` API (`4.21 KB`), `LawyerDashboardPage` (`3.94 KB`), `LawyerLawSearchPage` (`3.48 KB`), `LawyerCalendarPage` (`2.63 KB`).
- **Throttled home page load (Fast 3G: 1.6 Mbps down / 750 kbps up / 150 ms RTT on `vite preview`):** hero CTA visible in **`2,677 ms`** (**`< 3,000 ms` target met**; `15/15` Playwright tests passing).

---

## 4. Accessibility & Telugu Verification

Measured via Playwright + `@axe-core/playwright` (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `1280×800`):
- **English:** `public-home` (`0`), `citizen-dashboard` (`0`), `lawyer-case-detail` (`0`), `admin-login` (`0`).
- **Telugu (`lang="te"`):** `public-home-te` (`0` violations, `scrollWidth=1280/1280`), `citizen-dashboard-te` (`0` violations, `scrollWidth=1280/1280`), `lawyer-case-detail-te` (`0` violations, `scrollWidth=1280/1280`).

---

## 5. Demo Data (`backend/scripts/seed_demo.py`)

- Refuses to run unless `DEMO_SEED=true` and `DEMO_PASSWORD` (≥ 10 chars) are set in the environment.
- Idempotently creates `demo.citizen@digilex.example`, verified `demo.lawyer@digilex.example`, 1 case (`DEMO-2026-01`) with English and Telugu sample docs, clauses, embeddings, deadlines, 2 hearings, and 2 tasks.
- **Never creates an admin account** (verified in `backend/tests/test_seed_demo.py`).
