# DigiLEx v2: citizen, lawyer and admin modules with UI redesign

Dec 24, 2026 · @Yaswanth

## Part A: Change specification

## 1. What changes in v2

DigiLEx v2 turns the current single-role citizen app into one platform with a public website, three role-based modules (citizen, lawyer, admin) and a new design system. Nothing is rebuilt from scratch: the backend pipeline, tests and citizen features in the repository stay and are extended.

| Area | Today (repository state) | In v2 |
| --- | --- | --- |
| Entry point | App opens on a consent screen, then login | Public home page with feature buttons and real metrics; login sends the user straight to the feature they clicked |
| Roles | One implicit role (citizen); the `users` table has no role field | Citizen, lawyer, admin, enforced in the API and the UI |
| Lawyer tools | None | Case workspace, pre-trial case brief, hearing diary, case-scoped AI chat, notes, tasks, court-room offline mode |
| Admin | None | Separate admin login with 2FA, user control, lawyer verification, audit log, system logs, AI and content controls, metrics |
| Citizen module | Full feature set, flat navigation | Same features, made the most prominent part of the product |
| Interface | Warm paper and ink-blue theme, left rail | New design system “Civic Clarity” with module accents (section 6) |
| Web | The same Vite app runs in a browser and inside the APK; no web hosting is set up | Public web app deployed on a free static host, plus the APK built from the same code |

**Assumptions made in this specification.** Change any of them before sending the prompts.

- One client codebase (`mobile/`) serves all roles and uses role-based routes; the folder is not renamed, so CI and the Android project keep working.
- The admin portal is web-only; it is excluded from the APK by a build flag.
- Lawyers self-register with their Bar Council enrolment details and are verified by an admin; until then they use citizen features.
- Home page metrics are real, aggregated and anonymous. Where there is not enough data yet, the page shows capabilities instead of invented numbers.
- Admins can see metadata and aggregates but never the text of users’ documents, chats or case briefs.
- Citizen remains the default module: the home page, navigation order and dashboard put citizen actions first.

## 2. Roles and access model

Every account has exactly one role stored on the `users` table; the API checks it on every protected route and the client uses it only to choose what to show.

| Role | How an account is created | Notes |
| --- | --- | --- |
| Citizen | Public registration, active immediately | Default role; all current features |
| Lawyer | Public lawyer registration with Bar Council enrolment number and state; status starts as `pending` | Citizen features work at once; the lawyer module unlocks when an admin sets the status to `verified` |
| Admin | Never through the public API; created by a command-line script from environment variables, or by another admin | Separate login page and endpoint, two-factor code, short sessions |

**Permission matrix**

| Capability | Public visitor | Citizen | Lawyer (verified) | Admin |
| --- | --- | --- | --- | --- |
| View home page, legal aid directory, glossary | Yes | Yes | Yes | Yes |
| Upload, analyse and chat about own documents | No | Yes | Yes | No |
| Deadlines, drafts, learn, next steps | No | Yes | Yes | No |
| Cases, case brief, hearing diary, case chat | No | No | Yes | No |
| Read another user’s document text, chats or briefs | No | No | No | No |
| Manage users, content, AI settings, logs | No | No | No | Yes |

**Admin access rules**

- Admin login is `POST /api/v1/admin/auth/login`, separate from user login, with its own rate limit (3 attempts per minute per IP and per account) and a temporary lockout after 5 failures.
- Credentials come only from the server: a script `scripts/create_admin.py` reads `ADMIN_EMAIL` and `ADMIN_INITIAL_PASSWORD` from the environment, stores an argon2 hash and forces a password change at first login. No admin password is ever written in the repository.
- Two-factor authentication with a time-based one-time code (TOTP) is required for every admin login; setup happens at first login with a QR code, and recovery codes are shown once.
- Admin tokens carry `role=admin` and `aud=digilex-admin`, expire in 30 minutes with no silent refresh, and are rejected by user routes. User tokens are rejected by admin routes.
- Sensitive actions (delete a user, change AI provider, change maintenance mode, create an admin) ask for the password again.
- The admin page is not linked from the public site, but security does not depend on hiding it: the API enforces everything.
- Admins cannot read document text, chat messages or case briefs; the API has no route that returns them to an admin.
- Every admin action writes one row to an append-only audit log (section 4).

## 3. Lawyer module

The lawyer module is built around the case, not the document: a lawyer opens a case and finds everything needed to revisit it before a hearing in two minutes. It reuses the citizen pipeline (OCR, clauses, risk levels, deadlines, chat) and adds case-level features. Six Must features form the core, nine Should features complete it, and two are Could.

| ID | Feature | Priority | What it does |
| --- | --- | --- | --- |
| L1 | Lawyer registration and profile | Must | Bar Council enrolment number, state bar council, practice areas, courts, languages; status pending, verified or rejected |
| L2 | Case workspace | Must | Create and edit cases: title, case or CNR number, court, case type, stage, client, opposite party, status, tags |
| L3 | Case documents | Must | Upload or link several documents to a case; each keeps its summary, clauses, risks and deadlines |
| L4 | Pre-trial case brief | Must | One-screen brief generated from the case’s documents and notes, with citations, regenerate and edit, and a large-text hearing mode |
| L5 | Hearing diary and calendar | Must | Hearing date, stage, outcome and next date; reminders 7 days before, 1 day before and the morning of the hearing |
| L6 | Case-scoped AI chat | Must | Ask across all documents of one case; answers cite document, page and clause |
| L7 | Case timeline | Should | Existing timeline extended with hearings, filings and notes for one case |
| L8 | Notes and annotations | Should | Private notes per case and per clause, bookmarks, voice dictation |
| L9 | Case tasks | Should | To-dos with due date and priority, shown on the case and on the dashboard |
| L10 | Authorities and law search | Should | Search the law corpus by section and keyword, save sections to a case |
| L11 | Professional review mode | Should | Full clause text, section references and formal wording; one tap switches to plain language for a client |
| L12 | Lawyer drafts | Should | Reply to notice, written statement outline, affidavit skeleton; each marked “draft for lawyer review” |
| L13 | Document comparison | Should | Reuse the compare feature on two versions inside a case |
| L14 | Court-room offline mode | Should | Download selected cases (brief, notes, hearings, key clauses) for use without network |
| L15 | Case file export | Should | Export brief, timeline and notes as one PDF |
| L16 | Evidence and witness checklist | Could | Track exhibits and witnesses, with status per item |
| L17 | Client directory and share | Could | Client list; share a plain-language summary by expiring read-only link |

**Case brief contents (L4).** The brief fits one scrolling screen and every statement links to its source.

1. Header: case number, court, parties, stage, and a countdown to the next hearing.
2. Snapshot: five lines on what the case is about.
3. Key facts and a dated chronology.
4. Claims and amounts: money, interest, penalties and deadlines found in the documents.
5. Risk and issue list: red and yellow clauses and points to verify.
6. Open tasks and the lawyer’s latest notes.
7. Evidence checklist and saved authorities.
8. Footer: “AI-assisted summary. Verify against the original documents before relying on it.”

**Professional safeguards.** Client documents are masked before any AI call, exactly as for citizens. Briefs are cached with a version and a generated-at time, can be edited by the lawyer, and never leave the lawyer’s account unless the lawyer exports or shares them.

## 4. Admin portal

The admin portal is a web-only area at `/admin` with a dense, table-first layout. It gives the project owners control of users, content, AI behaviour and system health, and records everything they do.

| Module | Controls and views | What is recorded |
| --- | --- | --- |
| Dashboard | Users by role, new users per day, documents processed, questions answered, median processing time, failed jobs, LLM calls and estimated cost, queue depth, server and database health | Nothing (read-only) |
| Users | Search, filter by role and status; view profile and activity counts; suspend, reactivate, force password reset, change role, delete account with full data removal | Every change, with reason |
| Lawyer verification | Queue of pending lawyers with enrolment details; approve, reject with reason, revoke | Decision, reviewer, time |
| Audit log | Search and filter all admin actions by admin, action, target and date; export CSV | Append-only; cannot be edited or deleted from the portal |
| System logs | Request log (path, status, latency, user ID, request ID), error log, job failures, LLM call log; filters and CSV export | Metadata only; never document text, prompts or tokens |
| Security events | Failed logins, lockouts, admin logins, role changes, token errors | Event, IP, user agent |
| Content | Edit glossary, rights cards, checklists, legal aid contacts in English and Telugu; ingest or remove law texts; mark items reviewed | Before and after values |
| AI controls | Pick provider and model, set rate limits, view prompt versions, switch features on or off, test call with a sample prompt | Old and new setting |
| Feature flags and maintenance | Per-feature switches, maintenance mode with message, read-only mode | Flag, value, admin |
| Announcements | Banner for all users with start and end time and language | Text and schedule |
| Feedback review | Thumbs-down answers and reports from users (question, answer, cited sources), mark resolved | Resolution note |
| Data and retention | Retention period for unverified accounts and failed uploads, user data deletion requests | Policy change, deletion jobs |
| Admin accounts | Create or disable admins, reset a second factor, view active sessions | Every action |

**Audit and log rules**

- Table `audit_logs` stores actor ID, actor role, action, target type and ID, before and after values, IP, user agent, request ID and time. The application database user has insert and select rights only on this table, so rows cannot be updated or deleted by the app.
- Document text, chat text, case briefs, passwords, tokens and API keys are never written to any log. Logged text fields are cut to a safe length and personal data is masked.
- Log retention is configurable (default 90 days for request logs; audit log kept for the life of the project).
- Dangerous actions show a confirmation dialog that names the target and, for the most sensitive, require the admin’s password again.
- The dashboard and logs paginate on the server, so they stay fast on free hosting.

## 5. Public home page and the login-then-continue flow

A visitor sees the whole product on one page, can click any feature, is asked to log in or register, and lands directly on the feature they clicked.

**Home page sections, top to bottom**

1. Header: logo, language switch (English, Telugu), “Log in”, “Get started”, and a quiet “For lawyers” link.
2. Hero: one sentence on what DigiLEx does, with three large buttons: **Upload a document**, **Ask the AI**, **Find legal aid**.
3. Metrics strip: real, aggregated numbers from the public stats endpoint (documents explained, questions answered, clauses flagged, median processing time) plus fixed facts (languages supported, document types).
4. Feature grid for citizens, each card with an icon and a button: summaries, risk highlighting, cited chat, deadlines and reminders, drafts, next steps, learn and glossary, voice, compare, timeline.
5. How it works in three steps: upload or photograph, read the explanation, act before the deadline.
6. Languages and accessibility: Telugu and English, voice, large text.
7. Privacy and trust: masking before AI, delete my data, “information, not legal advice”.
8. For lawyers: case workspace and pre-trial brief, with a “Lawyer login” button.
9. Footer: legal aid directory, glossary, privacy, terms, contact.

**Metrics must be honest.** `GET /api/v1/public/stats` returns only aggregate counts and a median, cached for 10 minutes, with no personal data. A metric is shown only when its count is at least 50; otherwise the card shows a fixed capability (for example “English and Telugu”) instead. Numbers are never typed into the front end.

**Where each button goes**

| Button | Target after login | Required role |
| --- | --- | --- |
| Upload a document | `/documents/add` | Citizen or lawyer |
| Ask the AI | `/ask` | Citizen or lawyer |
| Deadlines, drafts, compare, timeline, learn cards | Their own routes | Citizen or lawyer |
| Find legal aid | `/legal-aid` (public, no login) | None |
| Lawyer login, Open my cases | `/lawyer/cases` | Verified lawyer |
| Admin portal | `/admin/login` (not linked anywhere public) | Admin |

**Continue-after-login behaviour**

- A protected button links to `/login?next=<path>`. The `next` value is accepted only if it starts with a single `/`, is not `//`, and matches the list of known routes, which prevents open redirects.
- The path is also kept in session storage, so it survives registration, the consent screen and a page reload.
- After a successful login or registration the app calls `navigate(next, { replace: true })` and clears the stored path. With no `next`, the user goes to their role home: citizen dashboard, lawyer case list or admin dashboard.
- If the role does not fit (a citizen clicking a lawyer route), the app shows a short explanation and a button to the correct home instead of a blank page.
- A visitor cannot attach a file before logging in; the Upload button opens the upload screen after login.
- Public routes: `/`, `/for-lawyers`, `/legal-aid`, `/glossary`, `/privacy`, `/terms`, `/login`, `/register`, `/lawyer/register`. The consent screen moves into registration and first login instead of blocking the home page.

## 6. UI redesign: “Civic Clarity”

The design direction is calm, trustworthy and plain: a warm off-white page, one strong colour per module, large readable type and card-based layouts. The citizen module gets the friendliest and most prominent treatment; the lawyer module is denser and navy; the admin portal is neutral slate with an amber warning accent so that a privileged area is never mistaken for the public app.

**Colour palette.** Contrast ratios are measured against the stated background and all meet WCAG AA (4.5:1 for text).

| Token | Hex | Use | Contrast |
| --- | --- | --- | --- |
| `page` | #FBFAF7 | Page background | Base |
| `surface` | #FFFFFF | Cards, sheets | Base |
| `sunken` | #F3F1EB | Inputs, table stripes | Base |
| `line` | #E4E0D6 | Borders, dividers | Decorative |
| `ink` | #14202B | Headings and body | 15.8:1 on page |
| `ink-2` | #475467 | Secondary text | 7.4:1 on page |
| `ink-3` | #667085 | Hints, captions | 4.8:1 on page |
| `citizen-600` | #0F766E | Citizen primary (teal), buttons and links | 5.5:1 with white text |
| `citizen-50` | #E6F4F1 | Citizen tints and highlights | Text #115E59 on it: 6.7:1 |
| `lawyer-700` | #1E40AF | Lawyer primary (royal navy), buttons and links | 8.7:1 with white text |
| `lawyer-900` | #1E3A8A | Lawyer headings and rail | 10.4:1 with white text |
| `admin-800` | #1F2937 | Admin sidebar and primary buttons (slate) | 14.7:1 with white text |
| `admin-warn` | #B45309 | Admin warning bar, dangerous actions | 5.0:1 with white text |
| `highlight` | #F59E0B | Home page metric accents and badges only | Text #14202B on it: 7.7:1 |
| `risk-green` | #166534 on #DCFCE7 | Low risk | 6.5:1 |
| `risk-amber` | #92400E on #FEF3C7 | Read carefully | 6.4:1 |
| `risk-red` | #991B1B on #FEE2E2 | High risk | 6.8:1 |

Risk colours always appear together with an icon and a word. The `highlight` colour is never used for text on white.

**Typography**

- UI and body: Inter, with Noto Sans Telugu as the Telugu face; both bundled with the app (no external font requests) so the APK works offline.
- Display headings on the home page and the lawyer case brief: Source Serif 4, for a legal, bookish tone.
- Sizes: body 16 px (18 px in citizen reading screens), line height 1.6 for English and 1.75 for Telugu, headings 24, 32 and 44 px on the home page. No letter-spacing on Telugu text.

**Layout formats**

| Module | Web layout | Phone layout |
| --- | --- | --- |
| Public | Top bar, full-width sections, 1120 px content width, card grid | Single column, sticky bottom call to action |
| Citizen | Top bar with five main links; dashboard of large cards (“bento” grid) with Upload and Ask as the biggest tiles; content column 720 px for reading | Bottom navigation: Home, Documents, Ask, Learn, Settings; tools in a “More” sheet |
| Lawyer | Left rail (240 px), list and detail split panes, tables, keyboard shortcuts for search | Bottom navigation: Cases, Calendar, Search, Tasks; case page with tabs |
| Admin | Left sidebar, sticky top bar with an amber “ADMIN” label, dense tables with filters and pagination | Not supported (desktop-only message) |

**Components and shape**

- Radius 12 px for cards and inputs, 999 px for chips and badges; 1 px `line` borders and a single soft shadow, no gradients.
- Buttons: 48 px minimum height, primary filled with the module colour, secondary outlined, destructive in `risk-red`; visible focus ring of 3 px in the module colour at 40% opacity.
- Reusable pieces to build once: `Button`, `Card`, `Badge`, `RiskBadge`, `Tabs`, `Table`, `Modal`, `Drawer`, `Toast`, `EmptyState`, `Stat`, `FormField`, `PageHeader`, `ModuleShell` for each of the four layouts.
- Motion: 150 to 200 ms fades and slides only; everything respects “reduce motion”.
- Icons: Lucide, already in the project. Illustrations: simple inline SVG drawn for DigiLEx; no stock photos.
- Dark mode is optional and comes last.

## 7. Data model and API changes

All changes are Alembic migrations (starting at `0004`) that keep existing data working.

**Changes to existing tables**

| Table | Change |
| --- | --- |
| users | Add `role` (citizen, lawyer, admin; default citizen), `status` (active, suspended), `last_login_at`, `failed_login_count`, `locked_until`, `must_change_password`, `totp_secret_encrypted`, `totp_enabled` |
| documents | Keep the string `case_id`; add nullable `case_ref` foreign key to `cases`; a migration creates one case per distinct non-empty `case_id` of each lawyer user |
| messages | Add nullable `case_id` for case-scoped chat |

**New tables**

| Table | Key fields |
| --- | --- |
| lawyer\_profiles | user\_id, enrolment\_no, state\_bar\_council, practice\_areas, courts, languages, verification\_status, verified\_by, verified\_at, rejection\_reason |
| cases | id, owner\_id, title, case\_number, court, case\_type, stage, client\_name, opposite\_party, status, tags, created\_at |
| case\_notes | id, case\_id, clause\_id (optional), body, created\_at, updated\_at |
| hearings | id, case\_id, hearing\_date, stage, outcome, next\_date, notes |
| case\_tasks | id, case\_id, title, due\_date, priority, done |
| case\_briefs | id, case\_id, version, brief\_json, generated\_at, edited\_by\_user |
| case\_authorities | id, case\_id, law\_chunk\_id, note |
| case\_evidence | id, case\_id, kind (exhibit or witness), title, status |
| audit\_logs | id, actor\_id, actor\_role, action, target\_type, target\_id, before\_json, after\_json, ip, user\_agent, request\_id, created\_at (append-only) |
| request\_logs | id, request\_id, method, path\_template, status, latency\_ms, user\_id, created\_at (no bodies) |
| llm\_usage | id, feature, provider, model, tokens\_in, tokens\_out, latency\_ms, status, estimated\_cost, user\_id, created\_at |
| feature\_flags | key, enabled, description, updated\_by, updated\_at |
| site\_settings | key, value\_json, updated\_by, updated\_at (maintenance mode, announcement, rate limits) |
| announcements | id, text\_en, text\_te, starts\_at, ends\_at, created\_by |
| security\_events | id, kind, user\_id, ip, user\_agent, created\_at |
| admin\_recovery\_codes | id, user\_id, code\_hash, used\_at |

**New and changed API routes (all under `/api/v1`)**

| Area | Routes |
| --- | --- |
| Public | `GET /public/stats`, `GET /public/legal-aid`, `GET /public/glossary` |
| Auth | `POST /auth/register` (citizen), `POST /auth/lawyer/register`, existing login and refresh; `GET /me` now returns role and lawyer status |
| Lawyer | `/lawyer/profile`; `/lawyer/cases` (CRUD, filter, search); `/lawyer/cases/{id}/documents`, `/notes`, `/hearings`, `/tasks`, `/evidence`, `/authorities`, `/timeline`, `/chat`, `/brief` (GET, POST regenerate, PATCH edit), `/export`; `GET /lawyer/search/law`; `GET /lawyer/hearings/upcoming` |
| Admin auth | `POST /admin/auth/login`, `/admin/auth/totp/setup`, `/admin/auth/totp/verify`, `/admin/auth/change-password`, `/admin/auth/logout` |
| Admin | `/admin/metrics`, `/admin/users` (list, detail, suspend, role, reset, delete), `/admin/lawyers/pending`, `/admin/lawyers/{id}/decision`, `/admin/audit-logs`, `/admin/logs/requests`, `/admin/logs/errors`, `/admin/logs/llm`, `/admin/security-events`, `/admin/content/*`, `/admin/ai/settings`, `/admin/flags`, `/admin/settings`, `/admin/announcements`, `/admin/feedback`, `/admin/admins` |

**Cross-cutting backend changes**

- A `require_role(*roles)` dependency, a `require_verified_lawyer` dependency and a separate `get_current_admin` dependency that checks the token audience.
- Middleware that writes `request_logs` and a helper `audit(action, target, before, after)` that every admin write route must call; a test fails if an admin write route does not write an audit row.
- A wrapper around `LLMProvider` that writes `llm_usage` and reads AI settings and feature flags from the database with a short cache.
- A public maintenance check: when maintenance mode is on, non-admin routes return `503` with the admin’s message.
- CORS origins now include the deployed web origin; JWT audience and role claims are added without breaking existing tokens.

## 8. Current state of the repository

Read from the latest commit (“add Dockerfile, OCR service, and document processing tests”, 23 December 2026) of [yaswanth8297/DigiLEx](https://github.com/yaswanth8297/DigiLEx). Only that commit was read, so earlier history is not covered.

| Area | Finding | Effect on v2 |
| --- | --- | --- |
| Backend | FastAPI with routers for auth, documents, chat, compare, deadlines, content, drafts, files, health; services for OCR, PII masking, clauses, RAG, LLM, dates, timeline; Alembic migrations 0001 to 0003; request-ID middleware; login rate limiter | Extend, do not rewrite; new migrations start at 0004 |
| Users | `User` has email, password hash, language and text size only; no role or status; JWT HS256 access and refresh tokens | Add roles and admin tokens (sections 2 and 7) |
| Client | `mobile/` is a React 18 + Vite + JavaScript + Tailwind app with React Router and Capacitor 7; 18 pages, 13 components; all routes except login and register are behind one `ProtectedLayout` | Add role layouts and a public layout; keep the folder name |
| Entry flow | A consent screen blocks everything before login; the dashboard is the root route | Replace with the public home page; move consent into sign-up |
| Design | Tailwind tokens `paper`, `ink`, `brand` blue; fonts Instrument Sans and Newsreader; 248 px left rail on large screens | Replaced by the new tokens in section 6 |
| Web hosting | No web host configured; `render.yaml` deploys only the API with CORS for localhost and Capacitor origins | Add static hosting config and the web origin to CORS |
| Tests | 14 backend test files, one opt-in Playwright smoke test | Every new route needs tests, including role and audit checks |
| Rules | `AGENTS.md` says every document query filters by the authenticated user | Keep it, and add the lawyer, admin and audit rules (prompt R0) |
| Housekeeping | `cloudflared.exe` (about 56 MB) is committed at the repository root; a pattern scan of tracked files found no API keys or database URLs | Remove it from Git and ignore it; also rotate any key that was ever pasted into a prompt or commit message |

## Part B: Prompts for Antigravity

### B1. Before you start

Your current version is demo-ready. These steps keep it safe while v2 is built.

1. **Protect v1.** Run `git tag v1-final` and `git push origin v1-final`. Keep the Render service and APK from v1 untouched until v2 passes its checks.
2. **Work on a branch per prompt**, for example `v2/R1-roles`, and merge to `main` only after tests pass and you have tried the feature. `render.yaml` has `autoDeploy: false`, so merging does not redeploy the live API by itself.
3. **Save this document in the repository.** Export it as Markdown and commit it as `docs/V2_SPEC.md`; every prompt tells the agent to read it.
4. **One prompt per Antigravity conversation**, in order. Read the plan the agent writes, approve it, then check the result yourself: run `pytest` and `npm run lint`, open the app and click the feature.
5. **Two tracks.** Backend prompts (R1 to R6) and client prompts (R7 to R10) can run in parallel once R1 has updated `docs/API.md`. Never let two agents edit the same folder at once.
6. **No secrets in prompts or Git.** The first admin’s email and password go only into your local `.env` and the Render dashboard (`ADMIN_EMAIL`, `ADMIN_INITIAL_PASSWORD`). Change the password at first login.
7. **If you are short of time,** build in this order and stop when time runs out: R0, R1, R2, R3, R5, R6, R7, R8, R9, then R4 and R10, then R11 to R13 (R11 and R13 are not optional before the review).

**Dependencies**

| Prompt | Needs | Track |
| --- | --- | --- |
| R0 housekeeping and rules | None | Both |
| R1 roles and lawyer registration | R0 | Backend |
| R2 logging, audit, flags, public API | R1 | Backend |
| R3 admin authentication | R1, R2 | Backend |
| R4 admin API | R3 | Backend |
| R5 case management API | R1 | Backend |
| R6 case AI features | R5 | Backend |
| R7 design system, public home, login flow | R0 (uses R2 public API when ready) | Client |
| R8 citizen module redesign | R7 | Client |
| R9 lawyer module screens | R7, R5, R6 | Client |
| R10 admin portal screens | R7, R3, R4 | Client |
| R11 web deployment and CI | R7 and the backend prompts | Both |
| R12 tests and evaluation | All feature prompts | Both |
| R13 final hardening and demo data | R12 | Both |

### B2. Prompt sequence

Each prompt is complete on its own and begins by making the agent read the three source files. Paste one per conversation. Prompts R0 to R6 are backend work, R7 to R10 are client work.

**R0: housekeeping and rules**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md completely. Task R0: housekeeping and rules. Do not build features.

1. Remove cloudflared.exe from the repository (git rm --cached and delete the file). Add *.exe, *.jks and *.keystore to .gitignore. In docs/DEPLOYMENT.md add a note on downloading cloudflared for the backup tunnel instead.
2. Update AGENTS.md. Keep all existing rules and add: roles are citizen, lawyer and admin and are enforced in the API, never only in the UI; lawyers see only their own cases and documents; admins can never read document text, chat messages or case briefs; every admin write route must call the audit helper; logs never contain document text, prompts, tokens or secrets; the client uses design tokens and shared components from docs/DESIGN_SYSTEM.md and never hard-codes colours; every new user-visible string has English and Telugu text.
3. Append a "v2 requirements" section to docs/PRD.md with IDs from docs/V2_SPEC.md: L1 to L17 (lawyer module), A1 to A13 (admin modules, in the order of the section 4 table), H1 to H9 (home page sections), D1 to D5 (redesign: palette, typography, layouts, components, accessibility). Later prompts will cite these IDs.
4. Create docs/DESIGN_SYSTEM.md with the palette, typography, layout formats and component list from section 6 of docs/V2_SPEC.md.
5. Update README.md structure and status lines for v2 without claiming features that are not built yet.

Show a short plan first. Make no changes inside backend/app or mobile/src.
```

**R1: roles and lawyer registration (backend)**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R1: roles and lawyer registration. Work only inside backend/.

- Alembic migration 0004: add to users: role (citizen, lawyer, admin; default citizen), status (active, suspended; default active), last_login_at, failed_login_count, locked_until, must_change_password, totp_secret_encrypted, totp_enabled. Create lawyer_profiles as in section 7. Existing users become citizens. The migration must work on PostgreSQL and on SQLite used by tests.
- Put the role in the JWT access token and return role and lawyer verification status from GET /me. Tokens without a role are treated as citizen so existing sessions keep working.
- POST /auth/register stays citizen-only and ignores any role in the body (add a test that sending role=admin does not create an admin).
- Add POST /auth/lawyer/register: email, password, full name, enrolment number, state bar council, practice areas, courts, languages. It creates a lawyer user with verification_status pending. Validate the enrolment number loosely (letters, digits, slash, hyphen) and require it to be unique.
- In app/api/deps.py add require_role(*roles) and require_verified_lawyer. Suspended users get 403 ACCOUNT_SUSPENDED at login and on every request.
- Existing endpoints and tests must keep working.
- Tests: role claim, citizen blocked from a lawyer-only route, unverified lawyer blocked from lawyer routes but allowed on citizen routes, suspended user blocked, old token still works.
- Regenerate docs/API.md.

Plan first. Run ruff and pytest and report the results.
```

**R2: audit, logs, settings and public API (backend)**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R2: audit, logs, settings and public API. Work only inside backend/.

- Migration 0005 creating audit_logs, request_logs, llm_usage, feature_flags, site_settings, announcements and security_events as in section 7.
- app/services/audit.py with audit(db, request, actor, action, target_type, target_id, before, after). There must be no function that updates or deletes audit rows. On PostgreSQL add a trigger in the migration that raises an error on UPDATE or DELETE of audit_logs; document it in docs/DEPLOYMENT.md.
- Middleware that writes request_logs: method, route template (not the raw path with IDs), status, latency, user ID, request ID. Never store bodies, query strings or headers. A logging failure must never break a request. Add a retention cleanup function (default 90 days).
- Wrap LLMProvider so every call writes llm_usage: feature, provider, model, token counts if available, latency, status, user ID and an estimated cost from a configurable price table. Never store prompts or outputs.
- feature_flags and site_settings services with a 30-second in-process cache and is_feature_enabled(key). Seed flags: chat, drafts, compare, timeline, voice, lawyer_module, public_stats. Maintenance mode: when on, every route except health and admin routes returns 503 with the stored message and a Retry-After header.
- Write security_events for login failures, lockouts and role changes.
- Public routes without authentication: GET /public/stats (documents processed, questions answered, clauses flagged, median processing seconds over the last 30 days; cached for 10 minutes; any count below 50 is returned as null so the client shows no number), GET /public/legal-aid, GET /public/glossary, GET /public/announcements/active.
- Tests: audit rows cannot be changed through the app, request logs hold no body text, flag cache, maintenance mode, stats thresholds and caching, llm_usage row written with the fake provider.

Plan first. Run ruff and pytest.
```

**R3: admin authentication (backend)**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R3: admin authentication. Work only inside backend/.

- scripts/create_admin.py reads ADMIN_EMAIL and ADMIN_INITIAL_PASSWORD from the environment, refuses to run if either is missing or the password is under 12 characters, and creates or updates one admin user with must_change_password true. Add placeholders to .env.example and instructions to docs/DEPLOYMENT.md. Public registration must never be able to create an admin.
- POST /admin/auth/login in its own router: limit 3 attempts per minute per IP and per account, lock the account for 15 minutes after 5 failures, return the same generic error whether or not the email exists, and write security_events and audit rows.
- Two-factor authentication with TOTP (pyotp): endpoints to set up (return the provisioning URI and a QR image), verify and enable, and to log in with a recovery code. Create 10 single-use recovery codes, stored hashed and shown once. A correct password alone returns only a short-lived pre-auth token that works for the TOTP and change-password endpoints.
- Admin access token: role admin, audience digilex-admin, 30 minutes, no refresh token. Add get_current_admin; user routes must reject admin tokens and admin routes must reject user tokens. Add logout with a token denylist until expiry, change-password, and a dependency require_recent_password(minutes=5) for dangerous routes.
- Encrypt the TOTP secret with Fernet using TOTP_ENCRYPTION_KEY from the environment; fail at startup in production if it is missing.
- Tests: wrong password, lockout, TOTP required, expired code, recovery code works once, user token rejected on admin routes and the reverse, must_change_password enforced, no email enumeration.

Plan first. Run ruff and pytest.
```

**R4: admin API (backend)**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R4: admin API. Work only inside backend/. Use get_current_admin on every route.

- Every admin write route calls audit() with before and after values. Add a test that lists all admin POST, PUT, PATCH and DELETE routes and fails if any of them does not create an audit row.
- /admin/metrics: users by role and status, new users per day for 30 days, documents processed per day, questions per day, median and 95th percentile processing time, failed jobs, LLM calls, tokens and estimated cost per day, queue depth. Use SQL aggregates and no document text.
- /admin/users: paginated list with search and filters; detail with role, status, counts of documents and chats, last login; suspend, reactivate, change role (never remove the last admin, never change your own role), force password reset, delete user with full data removal (documents, stored files, vectors, chats, cases) as a background job whose result is audited. Dangerous routes require require_recent_password.
- /admin/lawyers/pending and /admin/lawyers/{id}/decision (approve, reject with reason, revoke).
- /admin/audit-logs, /admin/logs/requests, /admin/logs/errors, /admin/logs/llm and /admin/security-events with server-side pagination, filters and streaming CSV export.
- /admin/content/*: create, read, update and delete glossary, rights cards, checklists and legal aid contacts in English and Telugu with a reviewed flag, plus an endpoint that ingests a law JSON file using the existing ingest logic.
- /admin/ai/settings (provider, model, rate limits, price table), POST /admin/ai/test with a fixed sample prompt and no user data, /admin/flags, /admin/settings (maintenance mode and message, retention), /admin/announcements, /admin/feedback (thumbs-down and reports showing question, answer and cited sources only, mark resolved), /admin/admins (create, disable, reset second factor).
- No admin route may return document text, clause text, chat messages or case briefs. Add a test that inspects the response models of all admin routes for such fields.

Plan first, implement in two steps (read routes, then write routes) and run the tests after each step.
```

**R5: case management API (backend)**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R5: case management API. Work only inside backend/. Every route under /lawyer uses require_verified_lawyer. A lawyer can reach only their own cases; return 404, not 403, for another lawyer's case.

- Migration 0006: cases, case_notes, hearings, case_tasks, case_evidence, case_authorities, plus documents.case_ref (nullable foreign key to cases) and messages.case_id. Data migration: for each lawyer user, create one case per distinct non-empty documents.case_id string and link those documents.
- Routes: /lawyer/profile (GET, PATCH); /lawyer/cases (create; list with search by title, case number, client and court, filters by status, stage and tag, and pagination); /lawyer/cases/{id} (GET, PATCH, DELETE with an explicit confirm parameter); and sub-resources for documents (link an existing document or upload a new one into the case by reusing the upload pipeline), notes (case level or clause level), hearings, tasks, evidence and authorities.
- GET /lawyer/hearings/upcoming (next 30 days across cases) and GET /lawyer/dashboard (open cases, hearings this week, overdue tasks, documents processing).
- Hearings store reminder offsets; the API returns the reminder times so the client can schedule local notifications (7 days, 1 day, morning of the hearing).
- GET /lawyer/cases/{id}/timeline reuses services/timeline.py and adds hearings, filings and notes.
- GET /lawyer/search/law: keyword and section search over law_chunks (full-text plus vector) returning law name, section, text and source URL.
- No new LLM features in this prompt.
- Tests: isolation between two lawyers, unverified lawyer blocked, citizen blocked, pagination and filters, deleting a case keeps its documents unless the lawyer chooses to delete them, and the data migration on a seeded SQLite database.

Plan first. Regenerate docs/API.md. Run ruff and pytest.
```

**R6: case AI features (backend)**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R6: case AI features. Work only inside backend/. Routes require a verified lawyer and case ownership.

- Case brief: POST /lawyer/cases/{id}/brief builds a brief as JSON validated by a Pydantic schema with sections header, snapshot (at most 5 lines), key_facts, chronology, claims_and_amounts, risks_and_issues, open_tasks, latest_notes, evidence, authorities and verify_points. Every statement carries sources (document ID, page, clause) taken from existing analyses and clauses; compose from stored analyses first and call the LLM only to write the text. Store each version in case_briefs with generated_at; GET returns the latest; PATCH lets the lawyer edit sections and sets edited_by_user; mark the brief stale when documents, notes or hearings change. Add prompts/brief_v1.txt that treats document text as data and ends with the AI-assisted disclaimer.
- Case chat: POST /lawyer/cases/{id}/chat retrieves across all documents of the case plus the law corpus, answers with citations containing document title, page and clause, and says so when nothing relevant is found. Save messages with case_id.
- Lawyer drafts: POST /lawyer/drafts with templates reply to notice, written statement outline and affidavit skeleton. Each output starts with "Draft for lawyer review" and uses case facts only when the lawyer selects them.
- Professional mode: GET /lawyer/documents/{id}/clauses?mode=professional returns full clause text, section references found in the clause and formal wording; mode=plain returns the citizen wording.
- Reuse the compare service for two documents of the same case.
- GET /lawyer/cases/{id}/export returns the brief, timeline, notes and hearings as structured JSON for the client to render as a PDF.
- All text sent to the LLM is masked; llm_usage rows use the feature names case_brief, case_chat and lawyer_draft.
- Tests with the fake LLM: brief schema validity, every statement has a source, stale flag, case chat citations and the not-found answer, isolation between lawyers, masked input, and prompt-injection text inside a case document being ignored.

Plan first. Regenerate docs/API.md. Run ruff and pytest.
```

**R7: design system, public home page and login flow (client)**

```text
Read AGENTS.md, docs/PRD.md, docs/V2_SPEC.md and docs/DESIGN_SYSTEM.md. Task R7: design system, public home page and login-then-continue flow. Work only inside mobile/.

1. Design system: replace the Tailwind tokens with the palette in docs/DESIGN_SYSTEM.md (page, surface, sunken, line, ink, ink-2, ink-3, citizen, lawyer, admin, admin-warn, highlight, risk colours). Install Inter, Noto Sans Telugu and Source Serif 4 through @fontsource packages and import them in main.jsx so no external font requests are made. Build shared components in src/components/ui: Button, Card, Badge, RiskBadge, Tabs, Table, Modal, Drawer, Toast, EmptyState, Stat, FormField, PageHeader. Each takes a module prop (citizen, lawyer, admin) that sets the accent colour. Add a route /dev/style that shows all components, disabled in production builds.
2. Routing: create PublicLayout, CitizenLayout, LawyerLayout and AdminLayout and a RequireRole wrapper. Read the role from the store (GET /me). Keep every existing citizen route working under CitizenLayout. Add a pending "next" path to the auth store.
3. Public home page at "/" for visitors (logged-in users are redirected to their role home) with sections H1 to H9 from docs/V2_SPEC.md section 5: header, hero with the buttons Upload a document, Ask the AI and Find legal aid, metrics from GET /public/stats (show a card only when its value is not null, otherwise show the fixed capability text), feature grid with a button on every card, how it works, languages, privacy, for lawyers, footer. Add public pages /for-lawyers, /legal-aid, /glossary, /privacy and /terms. English and Telugu strings for everything.
4. Login-then-continue: every protected button links to /login?next=<path>. Validate next (starts with one "/", not "//", matches a known route list), also keep it in sessionStorage, and after login or registration navigate to it with replace. With no next, go to the role home (citizen dashboard, /lawyer, /admin). If the role does not fit the route, show a clear message and a button to the correct home. Add /lawyer/register with its own form.
5. Move the consent screen into registration and first login so it no longer blocks public pages.
6. Keep the offline banner, server-waking banner and language switching working.

Plan first. Run lint and the build, and give me the commands to preview the web app.
```

**R8: citizen module redesign (client)**

```text
Read AGENTS.md, docs/PRD.md, docs/V2_SPEC.md and docs/DESIGN_SYSTEM.md. Task R8: citizen module redesign. Work only inside mobile/. Use the components in src/components/ui and the citizen accent; do not hard-code colours.

- New citizen dashboard as a bento grid. The largest tiles are "Explain a document" (opens /documents/add) and "Ask the AI" (opens /ask); then next deadlines, recent documents, red clause count, next steps, drafts, compare, timeline and learn. Citizen actions must be the most visible element on the page.
- Navigation: on web a top bar with Home, Documents, Ask, Learn, Settings and a More menu for tools; on phones a bottom bar with the same five items and a More sheet. Replace BottomNav accordingly and remove the left rail for citizens.
- Restyle every citizen page (Documents, AddDocument, Processing, Summary, ClauseReview, Chat, Deadlines, NextSteps, Drafts, Compare, Timeline, Ask, Learn, Settings) with the new components, 18 px reading text, risk badges with icon and word, 48 px touch targets, and consistent loading, empty, error and offline states.
- Telugu: line height 1.75, no letter spacing; check every screen with Telugu strings for overflow.
- Do not change behaviour or API calls; every existing feature must work exactly as before.
- Accessibility: contrast, focus rings, labels, text scaling to 200%, reduced motion.

Plan first, then restyle in three batches (dashboard and navigation; document flow pages; remaining pages) and run lint and the build after each. List every file changed.
```

**R9: lawyer module screens (client)**

```text
Read AGENTS.md, docs/PRD.md, docs/V2_SPEC.md and docs/DESIGN_SYSTEM.md. Task R9: lawyer module screens. Work only inside mobile/. Use LawyerLayout, the lawyer accent and the shared ui components. Routes require a verified lawyer; a pending lawyer sees a "verification pending" page that links to citizen features.

- /lawyer: dashboard with hearings this week, overdue tasks, recent cases and documents processing.
- /lawyer/cases: list with search and filters (status, stage, tag), cards on phones and a table on desktop, and a New case form.
- /lawyer/cases/:id with tabs Brief, Documents, Timeline, Hearings, Notes, Tasks, Evidence, Authorities and Chat. The header shows case number, court, parties, stage and a countdown to the next hearing.
- Brief tab: render the case brief with tappable source citations, Regenerate, section editing, a stale banner and Hearing mode (large text, one section at a time, arrow keys or swipe). Export to PDF with a print stylesheet on web and the share sheet on the APK; bundle fonts and test that Telugu text renders.
- Documents tab: upload into the case, show status, open clause review with a professional-mode toggle and a client-wording toggle, and compare two documents of the case.
- Hearings tab and /lawyer/calendar (month and list views); on save, schedule local notifications at 7 days, 1 day and the morning of the hearing using the existing notifications feature.
- Notes with voice dictation (reuse the voice feature), tasks with due dates, evidence checklist, authorities with law search at /lawyer/search.
- Case chat with citations that open the document page and clause.
- Court-room mode: a "Make available offline" button that stores the chosen cases (brief, notes, hearings, key clauses) in IndexedDB using the existing offline layer, shows an offline badge, and works with no network.
- Show the AI-assisted disclaimer on briefs and chat.

Plan first, then build in three batches (cases and case page; brief and hearings; chat, search and offline mode) and run lint and the build after each.
```

**R10: admin portal screens (client)**

```text
Read AGENTS.md, docs/PRD.md, docs/V2_SPEC.md and docs/DESIGN_SYSTEM.md. Task R10: admin portal screens. Work only inside mobile/. Use AdminLayout, the admin slate accent and an amber ADMIN bar.

- Admin routes exist only when VITE_ENABLE_ADMIN=true. The APK build sets it to false, and the admin code must be a lazy-loaded chunk that is not registered or reachable in the APK. The portal is desktop-only: below 1024 px show a message.
- /admin/login: email and password, then a second step for the authentication code or a recovery code. First-login flow for the forced password change and TOTP setup with a QR code and recovery codes shown once. Nothing in the public UI links to this page. Keep the admin token in memory only (not localStorage), log out automatically after 30 minutes and warn one minute before.
- Shell: sidebar with every module from section 4 of docs/V2_SPEC.md, and a sticky top bar with the ADMIN label, the admin's email and Log out.
- Dashboard: metric tiles and charts for users by role, new users per day, documents and questions per day, processing time, failed jobs, and LLM calls and cost. Draw charts with simple SVG components; if you want a chart library, say which one and why before adding it.
- Users: table with search, filters and a detail drawer; actions suspend, reactivate, change role, force password reset and delete, each behind a confirmation dialog that names the user; dangerous actions ask for the admin's password again.
- Lawyer verification queue with approve, reject (reason required) and revoke.
- Audit log, request log, error log, LLM log and security events: server-side pagination, filters and a CSV export button.
- Content editor for glossary, rights cards, checklists and legal aid with English and Telugu fields side by side and a reviewed toggle; law file ingestion.
- AI controls (provider, model, limits, test call), feature flags with toggles, maintenance mode with a message, announcements with a schedule, feedback review with resolve, retention settings, admin accounts.
- Every screen has loading, empty and error states, and no screen ever shows document text.

Plan first and build in four batches (login and shell; dashboard and users; logs; content, AI and settings), running lint and the build after each.
```

**R11: web deployment and CI**

```text
Read AGENTS.md, docs/PRD.md, docs/V2_SPEC.md and docs/DEPLOYMENT.md. Task R11: web deployment and CI. Mostly configuration; small client changes are allowed.

- Web hosting on a free static host. Use Vercel unless I say otherwise. Add mobile/vercel.json with the single-page-app rewrite so deep links such as /documents/add and /lawyer/cases work on refresh, security headers (X-Content-Type-Options, X-Frame-Options DENY, Referrer-Policy, and a Content-Security-Policy that allows only self and our API origin), and long cache headers for fonts and hashed assets.
- Client environment variables: VITE_API_BASE_URL, VITE_BACKUP_API_BASE_URL and VITE_ENABLE_ADMIN. Document the web and APK build commands. The APK build always forces VITE_ENABLE_ADMIN=false.
- Backend: add the deployed web origin to CORS_ORIGINS in render.yaml and .env.example (placeholder domain; I will set the real one in the dashboard). Add ADMIN_EMAIL, ADMIN_INITIAL_PASSWORD and TOTP_ENCRYPTION_KEY to render.yaml as sync:false entries. The start script must run migrations and must never create an admin automatically.
- GitHub Actions: add a web lint and build job; keep backend-ci and build-apk; make build-apk fail if the built assets contain a marker string that exists only in the admin code; make backend-ci run the audit-completeness test.
- docs/DEPLOYMENT.md: step by step for Vercel, Render and Supabase; creating the first admin once with scripts/create_admin.py (in the Render shell or locally against the production database); UptimeRobot; the backup tunnel; and rollback to the v1-final tag.
- Do not break v1 users and do not delete data.

Plan first. At the end list exactly what I must click or paste in each dashboard.
```

**R12: tests and evaluation**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R12: tests and evaluation.

Backend (work in backend/):
- A role and permission matrix test: generate the list of routes from the OpenAPI schema and compare it with an explicit expected table of allowed roles; fail on any route that is not in the table.
- Isolation tests (citizen against citizen, lawyer against lawyer), a test that admins cannot reach user data, the audit completeness test, request log and LLM usage tests, maintenance mode, lockout and TOTP tests.
- Add a coverage report to CI and fix gaps in files under 70% coverage.
- scripts/evaluate_brief.py: for three sample cases built from backend/tests/samples, measure brief source coverage (share of statements with a valid source), date accuracy against expected.json files, and latency, and print a table.

Client (work in mobile/):
- Playwright tests: a visitor clicks Upload on the home page, is sent to login, logs in and lands on /documents/add; the same for Ask the AI; a lawyer login lands on /lawyer; a citizen opening /lawyer/cases sees the role message; an unauthenticated visit to /admin redirects to /admin/login; open-redirect attempts (next=//evil.com and next=https://evil.com) are ignored.
- Accessibility checks with axe on the home page, the citizen dashboard, a lawyer case page and the admin login.

Update docs/TEST_PLAN.md and docs/COMPLIANCE.md with the new requirement IDs (L, A, H, D) and the measured results. Do not invent results: print what the scripts measure.

Plan first.
```

**R13: final hardening, demo data and review**

```text
Read AGENTS.md, docs/PRD.md and docs/V2_SPEC.md. Task R13: final hardening, demo data and review. Do not add features.

1. Audit the repository against docs/V2_SPEC.md and write docs/COMPLIANCE_V2.md with one row per L, A, H and D requirement: met, partly met or missing, with the file and the test that prove it. Fix everything missing in Must items and list the rest as known limitations.
2. Security pass: role checks on every route, ownership checks, rate limits on login, admin login and AI routes, upload validation, CORS, security headers, dependency vulnerabilities (pip-audit and npm audit), secrets in code or logs, admin token handling, open redirects and prompt injection.
3. Performance: the home page loads in under 3 seconds on a throttled connection; lawyer and admin code is lazy-loaded; report the bundle sizes.
4. Accessibility and Telugu pass on the home page, citizen dashboard, a case page and the admin login.
5. Demo data: scripts/seed_demo.py, which refuses to run unless DEMO_SEED=true, creating one demo citizen, one verified demo lawyer with a sample case containing the English and Telugu sample documents, and sample hearings and tasks. Passwords come from DEMO_PASSWORD in the environment. It must never create an admin.
6. Update README, docs/API.md and docs/DEPLOYMENT.md and make sure no secrets or large binaries are tracked.

Report findings before changing code, then make the changes in small commits.
```

### B3. Helper prompts

**When something fails**

```text
Read AGENTS.md. Do not rewrite unrelated code. This error happens when I <what I did>:
<paste the exact error, stack trace or description>
Find the root cause, explain it in two sentences, propose the smallest fix, apply it, add a test that would have caught it, and run the tests.
```

**Before accepting a prompt’s work**

```text
Review the changes from this task as a strict code reviewer. Check them against AGENTS.md, docs/V2_SPEC.md and the requirement IDs for this task. List bugs, missing tests, security problems (especially role checks, ownership checks, audit rows and logged data), coupling between backend and mobile, and requirements not met. Do not change code yet; list findings by severity.
```

**When the screen does not look right**

```text
Open the route <route> at phone width (390 px) and desktop width (1280 px) and compare it with docs/DESIGN_SYSTEM.md. List every deviation (colours, spacing, type size, touch target, contrast, Telugu overflow). Fix them using only the shared ui components and design tokens, then show me before and after screenshots if you can.
```

**When the agent drifts from the plan**

```text
Stop. Re-read AGENTS.md and docs/V2_SPEC.md. Compare what you just did with the requirement IDs for this task. List what is outside the task, revert those parts, and continue only with the original scope.
```

## Part C: Acceptance

Tick an item only after someone on the team has tried it on the deployed system, not only on a laptop.

**Public home and login flow**

- [ ] A visitor sees the home page with working buttons; metrics show real numbers or fixed capabilities, never invented figures.
- [ ] Clicking Upload a document or Ask the AI asks for login or registration, then opens exactly that screen.
- [ ] The same works after registering a new account, and after a page reload in the middle.
- [ ] `?next=//evil.com` and `?next=https://evil.com` are ignored.
- [ ] Legal aid, glossary, privacy and terms open without login.

**Citizen module**

- [ ] Every v1 citizen feature still works (upload, summary, clause review, chat, deadlines, drafts, compare, timeline, learn, voice, offline).
- [ ] The dashboard shows Upload and Ask as the largest actions in the new design, in English and Telugu.

**Lawyer module**

- [ ] A new lawyer registers, sees “verification pending”, and can use citizen features only.
- [ ] After admin approval, the lawyer opens the case list and creates a case with documents, hearings, notes and tasks.
- [ ] The case brief is generated with sources on each statement, can be edited and exported, and Hearing mode is readable.
- [ ] Case chat answers with document and clause citations and says when nothing is found.
- [ ] A saved case opens with no network (court-room mode); hearing reminders fire on the phone.
- [ ] Another lawyer or a citizen cannot open the case (404 or role message).

**Admin portal**

- [ ] Admin login needs the password and the authentication code; five wrong attempts lock the account.
- [ ] No public page links to the admin login, and the APK contains no admin screens.
- [ ] Approving a lawyer, suspending a user, changing an AI setting and toggling maintenance mode each create an audit row visible in the audit log.
- [ ] Dashboard, request log, error log, LLM log and security events load with filters and export.
- [ ] No admin screen shows document text, chat text or case briefs.
- [ ] Maintenance mode shows the message to users and keeps the admin portal reachable.

**Design and engineering**

- [ ] Colours, type and components follow `docs/DESIGN_SYSTEM.md`; no hard-coded hex values outside the token file.
- [ ] All text meets contrast 4.5:1, works at 200% text size, and Telugu does not overflow.
- [ ] `pytest`, `ruff`, `npm run lint`, the web build and the APK build pass in CI.
- [ ] `docs/API.md`, `docs/DEPLOYMENT.md`, `docs/TEST_PLAN.md`, `docs/COMPLIANCE.md` and `docs/COMPLIANCE_V2.md` are current.
- [ ] No secrets or large binaries are tracked; the first admin was created from environment variables and its password changed.
- [ ] The `v1-final` tag still builds, as a fallback for the review.
