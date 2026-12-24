# DigiLEx PRD Compliance Matrix & Final Review

Audited against `docs/PRD.md` Sections 4 (**FR1–FR27**), 9 (**NFR1–NFR12**), and **Part C: Final review**.

## Functional Requirements (FR1–FR27)

| ID | Feature | Priority | Status | Evidence (file & test) | Notes / Known Limitations |
| --- | --- | --- | --- | --- | --- |
| FR1 | F1 | Must | **Met** | `backend/app/api/auth.py`, `backend/app/core/rate_limit.py`, `mobile/src/pages/{LoginPage,RegisterPage}.jsx` · `tests/test_auth.py` | Argon2 hashing, 60 m JWT + refresh, login rate limited 5/min. |
| FR2 | F1, F7 | Must | **Met** | `backend/app/api/auth.py` (`PATCH /me`), `mobile/src/i18n/`, `mobile/src/store/useAppStore.js` · `tests/test_auth.py` | Runtime EN/TE switching across app and new AI output. |
| FR3 | F2 | Must | **Met** | `backend/app/services/uploads.py`, `mobile/src/pages/AddDocumentPage.jsx`, `mobile/src/features/combineImagesToPdf.js` · `tests/test_documents.py` | PDF/DOCX/JPG/PNG ≤ 15 MB, magic-bytes check, multi-photo PDF combine. |
| FR4 | F2 | Must | **Met** | `backend/app/services/ocr.py`, `mobile/src/pages/ProcessingPage.jsx` · `tests/test_document_processing.py` | Direct PDF/DOCX + Tesseract OCR; warning below 70%. |
| FR5 | F2, F23 | Must / Could | **Partly met** | `backend/app/services/language.py`, `backend/app/services/ocr.py`, `mobile/src/pages/{ProcessingPage,SummaryPage}.jsx` · `tests/test_compare_timeline.py` | EN/TE/HI/SA script detection & user correction. Devanagari/Sanskrit OCR measured on 1 synthetic PNG only (`hi: 78.14%`, `sa: 66.83%`); real phone-photo CER pending. |
| FR6 | F3 | Must | **Met** | `backend/app/services/analysis.py`, `backend/app/prompts/summary_v1.txt`, `mobile/src/pages/SummaryPage.jsx` · `tests/test_analysis.py` | Purpose, parties, rights, obligations, amounts, penalties, dates; respects `lang` & `reading_level`. |
| FR7 | F4 | Must | **Met** | `backend/app/services/analysis.py`, `backend/app/schemas/analysis.py` · `tests/test_analysis.py` | Pydantic validation, 1 retry on invalid JSON, `partial` status fallback. |
| FR8 | F5 | Must | **Met** | `backend/app/prompts/risks_v1.txt`, `mobile/src/pages/ClauseReviewPage.jsx`, `mobile/src/components/RiskBadge.jsx` · `tests/test_analysis.py` | Red/yellow/green with icon + word + one-line reason, red first. |
| FR9 | F6 | Must | **Met** | `backend/app/services/{rag,chat}.py`, `backend/app/prompts/chat_v1.txt` · `tests/test_rag_chat.py` | Hybrid pgvector + FTS, source ID verification, abstention on weak retrieval. Recommend `EMBEDDING_PROVIDER=gemini` in prod. |
| FR10 | F6 | Must | **Met** | `backend/app/api/chat.py`, `mobile/src/pages/ChatPage.jsx`, `mobile/src/components/CitationSheet.jsx` · `tests/test_rag_chat.py` | History saved per doc; citation chips; thumbs up/down/report. |
| FR11 | F7 | Must | **Met** | `backend/app/api/{documents,chat,drafts,content}.py`, `mobile/src/components/LanguageToggle.jsx` · `tests/test_analysis.py`, `tests/test_drafts.py` | EN/TE toggle on summary, clauses, chat, drafts, checklists, glossary. |
| FR12 | F8 | Must | **Met** | `backend/app/services/dates.py` · `tests/test_dates_deadlines.py`, `tests/test_edge_cases.py` | Detects absolute + relative EN/TE dates (including `"with N days written notice"`). |
| FR13 | F8 | Must | **Met** | `backend/app/api/deadlines.py`, `mobile/src/pages/DeadlinesPage.jsx`, `mobile/src/features/{notifications,calendarExport}.js` · `tests/test_dates_deadlines.py` | Confirm/edit, base date prompt, 7d/1d/due-day local alarms (boot-restore receiver), `.ics` export. |
| FR14 | F9 | Must | **Met** | `mobile/src/pages/HomePage.jsx`, `mobile/src/features/dashboardCache.js` | Next 3 deadlines, recent docs, alerts, red clause count, instant cache render + retryable error fallback. |
| FR15 | F10 | Must | **Met** | `backend/app/services/pii.py`, `backend/app/api/{documents,auth}.py`, `mobile/src/features/offlineDb.js` · `tests/test_document_processing.py`, `tests/test_documents.py`, `tests/test_auth.py` | Masks seeded PII before LLM calls; delete doc / account removes files, rows, and cached summaries. |
| FR16 | F11 | Should | **Met** | `mobile/src/pages/ClauseReviewPage.jsx` | Side-by-side on wider screens, stacked on small phones, tap highlights explanation. |
| FR17 | F12 | Should | **Partly met** | `backend/data/glossary.json`, `mobile/src/components/{GlossaryText,GlossarySheet}.jsx` · `tests/test_content.py` | 50 bilingual starter terms underlined and tappable. **Known limitation:** LLM fallback for terms missing from glossary is not implemented. |
| FR18 | F13, F15 | Should | **Met** | `backend/data/checklists.json`, `mobile/src/pages/NextStepsPage.jsx` · `tests/test_content.py` | Checklists per doc type with urgent red **"Talk to a lawyer now"** warning + `tel:15100`. |
| FR19 | F14 | Should | **Met** | `mobile/src/features/voice.js`, `mobile/src/pages/ChatPage.jsx` | Native Capacitor STT (`popup: false` inline mode) & TTS (`en-IN`/`te-IN`). Requires physical Android phone test. |
| FR20 | F16 | Should | **Partly met** | `backend/app/api/drafts.py`, `mobile/src/pages/DraftsPage.jsx`, `mobile/src/features/draftShare.js` · `tests/test_drafts.py` | 3 templates, guided Qs, editable draft, text & PDF share. **Known limitation:** `pdf-lib` PDF uses Latin standard fonts; Telugu drafts prompt **Share as text**. |
| FR21 | F17 | Should | **Met** | `backend/data/legal_aid.json`, `mobile/src/pages/{NextStepsPage,LearnPage}.jsx` · `tests/test_content.py` | Searchable DLSA, 15100, and helpline contacts with `tel:` tap-to-call. |
| FR22 | F18 | Should | **Partly met** | `mobile/src/pages/SettingsPage.jsx`, `mobile/src/api/preferencesStorage.js`, `mobile/src/index.css` | 3 text sizes (up to 24 px base, stacks with Android scaling), high contrast, Simple/Detailed reading level. **Known limitation:** `PATCH /me` stores `language`/`text_size` only; `highContrast`/`readingLevel` persist on-device. |
| FR23 | F19 | Could | **Met** | `backend/data/rights_cards.json`, `mobile/src/pages/LearnPage.jsx`, `mobile/src/features/offlineDb.js` · `tests/test_content.py` | Searchable tenant/consumer/arrest/women's safety cards cached offline. |
| FR24 | F20 | Could | **Met** | `backend/app/api/compare.py`, `backend/app/services/compare.py`, `mobile/src/pages/ComparePage.jsx` · `tests/test_compare_timeline.py` | Deterministic clause diff + optional PII-masked LLM plain-language summaries. |
| FR25 | F21 | Could | **Met** | `backend/app/services/timeline.py`, `mobile/src/pages/TimelinePage.jsx` · `tests/test_compare_timeline.py` | Chronological documents + deadlines + undated relative items by `case_id`. |
| FR26 | F22 | Could | **Partly met** | `mobile/src/features/offlineDb.js`, `mobile/src/pages/{SummaryPage,LearnPage}.jsx` | Last 20 summaries, glossary, rights, checklists, and legal aid cached in IndexedDB. Server-dependent actions show offline message. |
| FR27 | all | Must | **Met** | `mobile/src/pages/SplashConsentPage.jsx`, `mobile/src/components/DisclaimerBanner.jsx`, `backend/app/schemas/analysis.py` | First-launch consent & privacy screen; disclaimer on every AI result screen. |

## Non-Functional Requirements (NFR1–NFR12)

| ID | Area | Status | Evidence / Notes |
| --- | --- | --- | --- |
| NFR1 | Performance | **Partly met** | Dashboard renders synchronously from cache (`< 2 s`); `evaluate.py` extract avg `8.59 ms`, date detect avg `0.09 ms` on small samples. Real 10-page PDF `< 60 s` and live chat `< 10 s` pending manual timing. |
| NFR2 | Availability | **Met** | `/api/v1/health` live on Render (`200 OK`); 5 s waking banner + 60 s timeout in `mobile/src/api/client.js`; UptimeRobot 5-min ping documented in `docs/DEPLOYMENT.md`. |
| NFR3 | Privacy | **Met** | PII masked before external AI calls; delete document/account clears DB, S3, and IndexedDB summaries; logs never contain document text, tokens, or secrets. |
| NFR4 | Security | **Partly met** | HTTPS enforced in prod builds; Argon2 + JWT; **per-IP login (5/min) AND per-user AI (20/min) rate limits**; upload magic-bytes & 15 MB checks; owner filter on every query; zero secrets in git. **Known limitation:** `npm audit` reports 1 moderate advisory in `i18next < 26.3.4` (`GHSA-6jcc-5g8w-32mx`); fix requires breaking major bump `i18next@27.x`. |
| NFR5 | Storage security | **Met** | Private S3 bucket (`STORAGE_BACKEND=s3`) or HMAC signed local URLs with expiry (`backend/app/services/storage.py`). |
| NFR6 | Reliability | **Met** | Retry with backoff, request queue, hash cache, and fallback LLM provider in `backend/app/services/llm.py`; clear retry UI on mobile. |
| NFR7 | Accessibility | **Partly met** | Contrast audit passed (`6.84:1`–`21.0:1`), `min-h-[48px]` touch targets, `:focus-visible` outlines, `Escape`/focus on sheets, icon + word + color on risks. Manual TalkBack & 200% on-device check pending. |
| NFR8 | Compatibility | **Partly met** | Capacitor 7 / Android API 24+; physical Android 8 / 2 GB RAM test pending. |
| NFR9 | Maintainability | **Met** | `ruff`, `eslint`, `pytest --cov=app`, `README.md`, `docs/API.md`, `docs/DEPLOYMENT.md`, `docs/TEST_PLAN.md`, `.env.example` files. |
| NFR10 | Observability | **Met** | Structured JSON logs with `X-Request-ID`, job statuses in `jobs` table, token/cost logging without text. |
| NFR11 | Legal & ethical | **Met** | Disclaimer on every AI result, confidence notes, citation verification, thumbs/report button, no claim to replace a lawyer. |
| NFR12 | Cost | **Met** | Free-tier stack documented in `render.yaml` and `docs/DEPLOYMENT.md` (Render free, Supabase free, Gemini free tier, GitHub Actions, UptimeRobot free). |

---

## v2 Requirements Compliance (`L1–L17`, `A1–A13`, `H1–H9`, `D1–D5`)

Audited against `docs/V2_SPEC.md` and `docs/PRD.md` v2 requirements. Backend coverage **`89.72%`**, **`119/119`** OpenAPI routes classified in `tests/test_permission_matrix.py`, **`11/11`** Playwright E2E + axe checks passing.

### Lawyer Module (`L1–L17`)

| ID | Feature | Priority | Status | Evidence (file & test) | Notes / Known Limitations |
| --- | --- | --- | --- | --- | --- |
| L1 | Lawyer registration and profile | Must | **Met** | `backend/app/api/{auth,lawyer}.py`, `mobile/src/pages/LawyerRegisterPage.jsx`, `mobile/src/layouts/LawyerLayout.jsx` · `tests/test_roles_and_lawyer_auth.py`, `tests/test_permission_matrix.py` | Pending lawyers use citizen routes only until approved by admin. |
| L2 | Case workspace | Must | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/{LawyerDashboardPage,LawyerCasesPage,LawyerCaseDetailPage}.jsx` · `tests/test_lawyer_cases.py` | Search, filters, pagination, 404 isolation across lawyers. |
| L3 | Case documents | Must | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerDocumentsTab.jsx` · `tests/test_lawyer_cases.py` | Upload into case or link existing owned doc. |
| L4 | Pre-trial case brief | Must | **Met** | `backend/app/services/case_brief.py`, `backend/app/prompts/brief_v1.txt`, `mobile/src/components/lawyer/LawyerBriefTab.jsx` · `tests/test_lawyer_ai.py`, `scripts/evaluate_brief.py` | Versioned, editable, stale flag, Hearing mode; deterministic eval **`21/21` (100%)** sourced statements. Live LLM eval pending `--use-llm`. |
| L5 | Hearing diary and calendar | Must | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerHearingsTab.jsx`, `mobile/src/pages/LawyerCalendarPage.jsx`, `mobile/src/features/notifications.js` · `tests/test_lawyer_cases.py` | Returns 7d / 1d / morning reminder timestamps for local notifications. |
| L6 | Case-scoped AI chat | Must | **Met** | `backend/app/services/chat.py`, `mobile/src/components/lawyer/LawyerChatTab.jsx` · `tests/test_lawyer_ai.py` | Multi-doc + law corpus retrieval, citations, prompt-injection contained. |
| L7 | Case timeline | Should | **Met** | `backend/app/services/timeline.py`, `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerCaseDetailPage.jsx` · `tests/test_lawyer_cases.py` | Combines documents, deadlines, hearings, and notes. |
| L8 | Notes and annotations | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerCaseDetailPage.jsx` · `tests/test_lawyer_cases.py` | Case- and clause-level notes with native voice dictation reuse. |
| L9 | Case tasks | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/{LawyerDashboardPage,LawyerCaseDetailPage}.jsx` · `tests/test_lawyer_cases.py` | Due dates, priority, overdue dashboard counter. |
| L10 | Authorities and law search | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerLawSearchPage.jsx` · `tests/test_lawyer_cases.py` | FTS + vector law corpus search, save to case. |
| L11 | Professional review mode | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerDocumentsTab.jsx` · `tests/test_lawyer_ai.py` | `mode=professional` vs `mode=plain` toggle. |
| L12 | Lawyer drafts | Should | **Met** | `backend/app/services/lawyer_drafts.py`, `backend/app/api/lawyer.py` · `tests/test_lawyer_ai.py` | Reply to notice, written statement outline, affidavit skeleton; marked "Draft for lawyer review". |
| L13 | Document comparison | Should | **Met** | `backend/app/api/lawyer.py`, `mobile/src/components/lawyer/LawyerDocumentsTab.jsx` · `tests/test_lawyer_ai.py` | Reuses compare service inside a case. |
| L14 | Court-room offline mode | Should | **Met** | `mobile/src/features/offlineDb.js`, `mobile/src/pages/LawyerCaseDetailPage.jsx` | Dexie v2 `lawyerCases` store; offline badge and read access without network. Physical phone check pending. |
| L15 | Case file export | Should | **Partly met** | `backend/app/api/lawyer.py` (`/export`), `mobile/src/components/lawyer/LawyerBriefTab.jsx`, `mobile/src/index.css` | Web print stylesheet PDF + native Share sheet. Telugu font rendering inside exported Android PDF pending real-device check. |
| L16 | Evidence and witness checklist | Could | **Met** | `backend/app/api/lawyer.py`, `mobile/src/pages/LawyerCaseDetailPage.jsx` · `tests/test_lawyer_cases.py` | CRUD for exhibits and witnesses with status tracking. |
| L17 | Client directory and share | Could | **Missing** | — | Deferred Could feature (not in R1–R11 scope); listed honestly as known limitation. |

### Admin Portal Modules (`A1–A13`)

Every admin write route is enforced to call `audit()` by `tests/test_admin_api.py::test_every_admin_write_route_creates_an_audit_row`. No admin route returns document text, clause text, chat text, or case briefs. Admin UI is lazy-loaded and excluded from APK builds (`MARKER_WHEN_FALSE=0`).

| ID | Module | Status | Evidence (file & test) | Notes |
| --- | --- | --- | --- | --- |
| A1 | Dashboard | **Met** | `backend/app/api/admin_read.py`, `mobile/src/admin/AdminDashboardPage.jsx` · `tests/test_admin_api.py` | SQL aggregates, inline SVG charts, zero document text. |
| A2 | Users | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminUsersPage.jsx` · `tests/test_admin_api.py` | Suspend, reactivate, role change, reset, full-data delete; recent-password check on dangerous routes. |
| A3 | Lawyer verification | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminLawyersPage.jsx` · `tests/test_admin_api.py` | Approve, reject (reason required), revoke. |
| A4 | Audit log | **Met** | `backend/app/services/audit.py`, `backend/alembic/versions/0005_*`, `mobile/src/admin/AdminLogTablePage.jsx` · `tests/test_audit_logs_settings_public.py`, `tests/test_admin_api.py` | Append-only DB trigger on PostgreSQL + CSV export. |
| A5 | System logs | **Met** | `backend/app/services/{request_logs,llm_usage}.py`, `mobile/src/admin/AdminLogTablePage.jsx` · `tests/test_audit_logs_settings_public.py` | Request, error/job failure, and LLM logs; metadata only + CSV export. |
| A6 | Security events | **Met** | `backend/app/services/security_events.py`, `mobile/src/admin/AdminLogTablePage.jsx` · `tests/test_admin_auth.py`, `tests/test_audit_logs_settings_public.py` | Failed logins, lockouts, admin logins, role changes. |
| A7 | Content | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminContentPage.jsx` · `tests/test_admin_api.py` | EN/TE CRUD + reviewed toggle + law JSON ingest. |
| A8 | AI controls | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminAiPage.jsx` · `tests/test_admin_api.py` | Provider/model/limits/test call with fixed prompt. |
| A9 | Feature flags and maintenance | **Met** | `backend/app/services/settings_store.py`, `mobile/src/admin/AdminSettingsPage.jsx` · `tests/test_audit_logs_settings_public.py` | 30 s cache; 503 maintenance response with message & `Retry-After`. |
| A10 | Announcements | **Met** | `backend/app/api/{admin_read,admin_write,public}.py`, `mobile/src/admin/AdminAnnouncementsPage.jsx` · `tests/test_admin_api.py` | Scheduled EN/TE banners with UTC ISO timestamps. |
| A11 | Feedback review | **Met** | `backend/app/api/{admin_read,admin_write}.py`, `mobile/src/admin/AdminFeedbackPage.jsx` · `tests/test_admin_api.py` | Shows question/answer/citations only, resolve with note. |
| A12 | Data and retention | **Met** | `backend/app/services/request_logs.py`, `backend/app/api/admin_write.py`, `mobile/src/admin/AdminSettingsPage.jsx` · `tests/test_audit_logs_settings_public.py` | Retention cleanup helper + configurable retention days + user deletion job. |
| A13 | Admin accounts | **Met** | `backend/app/api/admin_auth.py`, `backend/app/api/admin_write.py`, `mobile/src/admin/AdminAccountsPage.jsx` · `tests/test_admin_auth.py`, `tests/test_admin_api.py` | Bootstrap CLI, TOTP + recovery codes, 30 min memory-only token, disable/reset 2FA. |

### Public Home Page (`H1–H9`) & Redesign (`D1–D5`)

| ID | Area | Status | Evidence (file & test) | Notes |
| --- | --- | --- | --- | --- |
| H1–H9 | Public home page & login-then-continue | **Met** | `mobile/src/pages/{PublicHomePage,ForLawyersPage,PublicLegalAidPage,PublicGlossaryPage,PrivacyPage,TermsPage}.jsx`, `mobile/src/utils/navigation.js` · `mobile/e2e/auth-routing.spec.js` | Honest stats (`>= 50` or capability text); validated `next` redirect (`//evil.com` & `https://evil.com` blocked); 7/7 E2E passing. |
| D1 | Civic Clarity palette | **Met** | `mobile/tailwind.config.js`, `mobile/src/index.css`, `mobile/src/components/LanguageToggle.jsx` · `mobile/e2e/a11y.spec.js` | 0 hard-coded hex colors; fixed `LanguageToggle` contrast (`4.4:1` → `6.7:1`); 0 axe contrast violations. |
| D2 | Bundled typography | **Met** | `mobile/package.json` (`@fontsource/inter`, `@fontsource/noto-sans-telugu`, `@fontsource/source-serif-4`), `mobile/src/main.jsx` | Zero external font requests; EN `1.6` / TE `1.75` line-height. |
| D3 | Role layouts | **Met** | `mobile/src/layouts/{PublicLayout,CitizenLayout,LawyerLayout,AdminLayout}.jsx`, `mobile/src/admin/AdminShell.jsx` · `mobile/e2e/auth-routing.spec.js` | Public 1120 px, Citizen bento/top-bar/bottom-nav, Lawyer 240 px rail, Admin desktop-only amber bar. |
| D4 | Shared UI library | **Met** | `mobile/src/components/ui/` (14 components), `/dev/style` (dev-only) | `module` prop sets citizen/lawyer/admin accent consistently. |
| D5 | Accessibility | **Partly met** | `mobile/e2e/a11y.spec.js`, `mobile/src/components/RiskBadge.jsx` | Axe WCAG 2.0/2.1 AA: **`0` violations** on all 4 audited pages. Manual TalkBack, 200% on-device scaling, and Telugu overflow check on physical Android phones still pending. |

---

## Part C: Final Review Checklist (Tick only after real-phone team verification)

**Product**
- [ ] All 10 Must features (F1 to F10) work on the deployed backend and the installed APK.
- [ ] Should features (F11 to F18) work, or are listed as known limitations in `docs/COMPLIANCE.md`.
- [ ] Telugu and English both tested end to end, including one Telugu document.
- [ ] Disclaimer, consent screen and delete-my-data work.
- [ ] Demo documents prepared: one English rent agreement, one legal notice with a deadline, one Telugu document, one phone photo.

**Engineering**
- [ ] Backend and mobile are in separate folders and build independently.
- [ ] CI is green; tests, lint and coverage numbers recorded.
- [ ] No secrets in the repository or the APK; `.env.example` files present.
- [ ] README setup works for a new team member in 15 minutes.
- [ ] `docs/API.md`, `docs/DEPLOYMENT.md`, `docs/TEST_PLAN.md` and `docs/COMPLIANCE.md` are current.

**Evaluation**
- [ ] Evaluation script results recorded (date accuracy, citation correctness, OCR accuracy, latency).
- [ ] Usability study done with at least 5 users; SUS score and fixes documented.
- [ ] Known limitations written honestly, including Sanskrit accuracy and free-tier limits.

**Presentation**
- [ ] Slides: problem, solution, architecture, demo, AI design and safety, evaluation, limitations, future work.
- [ ] Demo script with timings and a rehearsed answer for "how is this different from a general chatbot?" and "what if the AI is wrong?".
- [ ] Presentation-day checklist from PRD section 10 completed; backup phone, backup backend and recorded demo ready.
- [ ] Report names the project consistently as DigiLEx and lists each team member's contribution.
