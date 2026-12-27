# DigiLEx API Contract

> **Generated file.** Do not edit by hand.
> Regenerate with: `cd backend && python scripts/generate_api_docs.py`

- **Version:** `0.1.0`
- **Base path:** `/api/v1`
- **OpenAPI:** `/openapi.json` (interactive Swagger UI at `/docs`)

## Standard Error Shape

All error responses use one JSON envelope:

```json
{
  "error": {
    "code": "STRING_CODE",
    "message": "Human-readable error message"
  }
}
```

## Endpoints

### `GET /api/v1/admin/admins`

**Admin List Admins**

List administrator accounts (A13).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (array of `AdminAccountItem`)

### `POST /api/v1/admin/admins`

**Admin Create Admin**

Create a new admin account with forced password change & 2FA setup (A13).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminCreateRequest`
- **Responses:**
  - `201`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/admins/{user_id}/disable`

**Admin Disable Admin**

Disable another admin account; cannot disable self or the last active admin (A13).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Request body:** `application/json` → `AdminReasonRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/admins/{user_id}/reset-totp`

**Admin Reset Totp**

Reset an admin's TOTP secret and delete their recovery codes (A13).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/ai/settings`

**Admin Get Ai Settings**

Return active AI provider, model, rate limit, price table, and prompt versions (A8).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`AdminAiSettingsResponse`)

### `PATCH /api/v1/admin/ai/settings`

**Admin Update Ai Settings**

Update AI provider, model, rate limit, or price table overrides (A8).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminAiSettingsUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/ai/test`

**Admin Test Ai Provider**

Run a fixed sample prompt against the active LLM provider (zero user data) (A8).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`AdminAiTestResponse`)

### `GET /api/v1/admin/announcements`

**Admin List Announcements**

List all scheduled and historical bilingual announcements (A10).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (array of `AdminAnnouncementItem`)

### `POST /api/v1/admin/announcements`

**Admin Create Announcement**

Create a scheduled bilingual banner announcement (A10).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminAnnouncementCreateRequest`
- **Responses:**
  - `201`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/admin/announcements/{announcement_id}`

**Admin Delete Announcement**

Delete an announcement banner (A10).

- **Auth:** Bearer JWT
- **Parameters:** `announcement_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/audit-logs`

**Admin Audit Logs**

List append-only audit logs with filters, pagination, and streaming CSV export (A4).

- **Auth:** Bearer JWT
- **Parameters:** `actor_id` (query), `action` (query), `target_type` (query), `date_from` (query), `date_to` (query), `format` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminAuditLogListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/auth/change-password`

**Admin Change Password**

Change admin password using either a pre-auth token (first login) or admin access token.

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminChangePasswordRequest`
- **Responses:**
  - `200`: Successful Response (`AdminChangePasswordResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/auth/login`

**Admin Login**

Verify admin password with 3/min per-IP & per-account limits and 5-fail lockout.

- **Auth:** Public
- **Request body:** `application/json` → `AdminLoginRequest`
- **Responses:**
  - `200`: Successful Response (`AdminPreAuthResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/auth/logout`

**Admin Logout**

Revoke the current admin access token until its expiration.

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`AdminLogoutResponse`)

### `GET /api/v1/admin/auth/me`

**Admin Me**

Return minimal authenticated admin profile metadata.

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`object`)

### `POST /api/v1/admin/auth/totp/setup`

**Admin Totp Setup**

Generate and encrypt a new TOTP secret, returning otpauth URI and QR image.

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`AdminTotpSetupResponse`)

### `POST /api/v1/admin/auth/totp/verify`

**Admin Totp Verify**

Verify TOTP or single-use recovery code and issue a 30-min admin access token.

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminTotpVerifyRequest`
- **Responses:**
  - `200`: Successful Response (`AdminTokenResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/content/laws`

**Admin List Laws**

List ingested law names with section counts and source URLs (A7).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (array of `AdminLawSummaryItem`)

### `POST /api/v1/admin/content/laws/ingest`

**Admin Ingest Law Json**

Ingest and embed a law JSON payload using the shared corpus ingest service (A7).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminLawIngestRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/content/{kind}`

**Admin List Content**

List curated content items for admin editing (A7).

- **Auth:** Bearer JWT
- **Parameters:** `kind` (path, required), `lang` (query), `reviewed` (query)
- **Responses:**
  - `200`: Successful Response (array of `AdminContentItemResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/content/{kind}`

**Admin Create Content**

Create a bilingual curated content entry with a reviewed flag (A7).

- **Auth:** Bearer JWT
- **Parameters:** `kind` (path, required)
- **Request body:** `application/json` → `AdminContentCreateRequest`
- **Responses:**
  - `201`: Successful Response (`AdminContentItemResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/admin/content/{kind}/{item_id}`

**Admin Update Content**

Update a curated content entry and/or its reviewed status (A7).

- **Auth:** Bearer JWT
- **Parameters:** `kind` (path, required), `item_id` (path, required)
- **Request body:** `application/json` → `AdminContentUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`AdminContentItemResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/admin/content/{kind}/{item_id}`

**Admin Delete Content**

Delete a curated content entry (A7).

- **Auth:** Bearer JWT
- **Parameters:** `kind` (path, required), `item_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/feedback`

**Admin List Feedback**

List thumbs-down and reported answers (question, answer, cited sources only) (A11).

- **Auth:** Bearer JWT
- **Parameters:** `resolved` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminFeedbackListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/feedback/{message_id}/resolve`

**Admin Resolve Feedback**

Mark a thumbs-down or reported answer as resolved (A11).

- **Auth:** Bearer JWT
- **Parameters:** `message_id` (path, required)
- **Request body:** `application/json` → `AdminFeedbackResolveRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/flags`

**Admin List Flags**

List all runtime feature flags (A9).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (array of `AdminFeatureFlagItem`)

### `PATCH /api/v1/admin/flags/{key}`

**Admin Update Flag**

Toggle a runtime feature flag and clear the 30s cache (A9).

- **Auth:** Bearer JWT
- **Parameters:** `key` (path, required)
- **Request body:** `application/json` → `AdminFlagUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/lawyers/pending`

**Admin Pending Lawyers**

Return paginated queue of lawyer profiles for verification review (A3).

- **Auth:** Bearer JWT
- **Parameters:** `verification_status` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminPendingLawyerListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/lawyers/{user_id}/decision`

**Admin Lawyer Decision**

Approve, reject (with reason), or revoke a lawyer's verification (A3).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Request body:** `application/json` → `AdminLawyerDecisionRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/logs/errors`

**Admin Error Logs**

List HTTP >= 400 errors and failed jobs (metadata only) (A5).

- **Auth:** Bearer JWT
- **Parameters:** `format` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminErrorLogsResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/logs/llm`

**Admin Llm Logs**

List metadata-only LLM usage logs with optional CSV export (A5, A8).

- **Auth:** Bearer JWT
- **Parameters:** `feature` (query), `provider` (query), `status` (query), `format` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminLlmLogListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/logs/requests`

**Admin Request Logs**

List metadata-only HTTP request logs with optional CSV export (A5).

- **Auth:** Bearer JWT
- **Parameters:** `method` (query), `status` (query), `path_template` (query), `user_id` (query), `format` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminRequestLogListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/metrics`

**Admin Metrics**

Return SQL-aggregated platform, job, and LLM metrics with zero user content (A1).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`AdminMetricsResponse`)

### `GET /api/v1/admin/security-events`

**Admin Security Events**

List security events with filters and optional streaming CSV export (A6).

- **Auth:** Bearer JWT
- **Parameters:** `kind` (query), `user_id` (query), `format` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminSecurityEventListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/settings`

**Admin List Settings**

List runtime site settings (maintenance mode, retention, etc.) (A9, A12).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (array of `AdminSiteSettingItem`)

### `PATCH /api/v1/admin/settings`

**Admin Update Settings**

Update maintenance mode or retention settings (requires recent password) (A9, A12).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `AdminSettingsUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/users`

**Admin List Users**

List users with search, role/status filters, and server-side pagination (A2).

- **Auth:** Bearer JWT
- **Parameters:** `q` (query), `role` (query), `status` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`AdminUserListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/admin/users/{user_id}`

**Admin Get User**

Return user metadata and activity counts without exposing any user text (A2).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`AdminUserDetail`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/admin/users/{user_id}`

**Admin Delete User**

Schedule full user data removal in the background and audit initiation + result (A2).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Responses:**
  - `202`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/users/{user_id}/force-password-reset`

**Admin Force Password Reset**

Flag a user account as requiring a password reset (A2).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Request body:** `application/json` → `AdminReasonRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/users/{user_id}/reactivate`

**Admin Reactivate User**

Reactivate a suspended user account (A2).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Request body:** `application/json` → `AdminReasonRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/admin/users/{user_id}/role`

**Admin Change User Role**

Change a user's role; never change own role or remove the last admin (A2).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Request body:** `application/json` → `AdminUserRoleUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/admin/users/{user_id}/suspend`

**Admin Suspend User**

Suspend a user account (A2).

- **Auth:** Bearer JWT
- **Parameters:** `user_id` (path, required)
- **Request body:** `application/json` → `AdminReasonRequest`
- **Responses:**
  - `200`: Successful Response (`AdminActionResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/auth/forgot-password`

**Forgot Password**

Send a 6-digit password reset code via SMTP without revealing account existence.

- **Auth:** Public
- **Request body:** `application/json` → `ForgotPasswordRequest`
- **Responses:**
  - `200`: Successful Response (`ForgotPasswordResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/auth/lawyer/register`

**Register Lawyer**

Register a lawyer account starting with verification_status='pending' (L1).

- **Auth:** Public
- **Request body:** `application/json` → `LawyerRegisterRequest`
- **Responses:**
  - `201`: Successful Response (`AuthResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/auth/login`

**Login**

Authenticate an existing user with email and password (rate limited 5/min).

- **Auth:** Public
- **Request body:** `application/json` → `LoginRequest`
- **Responses:**
  - `200`: Successful Response (`AuthResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/auth/refresh`

**Refresh Tokens**

Rotate access and refresh tokens using a valid refresh token.

- **Auth:** Public
- **Request body:** `application/json` → `RefreshRequest`
- **Responses:**
  - `200`: Successful Response (`TokenResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/auth/register`

**Register**

Register a new citizen account (always role=citizen) and issue tokens.

- **Auth:** Public
- **Request body:** `application/json` → `RegisterRequest`
- **Responses:**
  - `201`: Successful Response (`AuthResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/auth/reset-password`

**Reset Password**

Verify a 6-digit email reset code and set a new password.

- **Auth:** Public
- **Request body:** `application/json` → `ResetPasswordRequest`
- **Responses:**
  - `200`: Successful Response (`ResetPasswordResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/cases/{case_id}/timeline`

**Get Case Timeline**

Return chronological documents and deadlines for one owned case tag (FR25).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`CaseTimelineResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/compare`

**Compare Two Documents**

Compare two owned documents and return added, removed, and changed clauses (FR24).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `CompareRequest`
- **Responses:**
  - `200`: Successful Response (`CompareResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/content/aid`

**Get Legal Aid Contacts**

Return searchable free legal aid bodies and helplines including DLSA and 15100 (FR21).

- **Auth:** Public
- **Parameters:** `lang` (query), `q` (query)
- **Responses:**
  - `200`: Successful Response (array of `object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/content/checklists`

**Get Checklists**

Return next-steps checklists by document type with urgent lawyer warnings (FR18).

- **Auth:** Public
- **Parameters:** `lang` (query), `doc_type` (query)
- **Responses:**
  - `200`: Successful Response (array of `object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/content/glossary`

**Get Glossary**

Return searchable legal glossary terms with definitions and examples (FR17).

- **Auth:** Public
- **Parameters:** `lang` (query), `q` (query)
- **Responses:**
  - `200`: Successful Response (array of `object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/content/rights`

**Get Rights Cards**

Return searchable Know Your Rights cards (FR23).

- **Auth:** Public
- **Parameters:** `lang` (query), `q` (query), `topic` (query)
- **Responses:**
  - `200`: Successful Response (array of `object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/deadlines`

**List Deadlines**

List deadlines owned by the authenticated user, upcoming dates first.

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (query)
- **Responses:**
  - `200`: Successful Response (array of `DeadlineResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/deadlines/{deadline_id}`

**Update Deadline**

Confirm or edit a deadline, or supply base_date to resolve a relative deadline.

- **Auth:** Bearer JWT
- **Parameters:** `deadline_id` (path, required)
- **Request body:** `application/json` → `DeadlineUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`DeadlineResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/deadlines/{deadline_id}`

**Delete Deadline**

Permanently delete a deadline owned by the authenticated user.

- **Auth:** Bearer JWT
- **Parameters:** `deadline_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/deadlines/{deadline_id}/ics`

**Export Deadline Ics**

Export a confirmed or dated deadline as an RFC 5545 .ics calendar file.

- **Auth:** Bearer JWT
- **Parameters:** `deadline_id` (path, required)
- **Responses:**
  - `200`: Successful Response (—)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/documents`

**List Documents**

List documents owned by the authenticated user, newest first.

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (array of `DocumentListItem`)

### `POST /api/v1/documents`

**Upload Document**

Validate and store a document, enqueue a processing job, and return HTTP 202.

- **Auth:** Bearer JWT
- **Request body:** `multipart/form-data` → `Body_upload_document_api_v1_documents_post`
- **Responses:**
  - `202`: Successful Response (`DocumentUploadResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/documents/{document_id}`

**Get Document**

Return metadata, latest job status, and a signed URL for an owned document.

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`DocumentDetailResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/documents/{document_id}`

**Update Document**

Update editable document metadata such as corrected language (FR5).

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required)
- **Request body:** `application/json` → `DocumentUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`DocumentListItem`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/documents/{document_id}`

**Delete Document**

Delete an owned document, its stored file, and all related database rows.

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/documents/{document_id}/analysis`

**Get Document Analysis**

Return summary, structured fields, and red-first clause risks in English or Telugu.

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required), `lang` (query), `reading_level` (query)
- **Responses:**
  - `200`: Successful Response (`AnalysisResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/documents/{document_id}/chat`

**Get Document Chat History**

Load saved chat history and sources for an owned document.

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`ChatHistoryResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/documents/{document_id}/chat`

**Ask Document**

Answer a question strictly from retrieved document and law passages with citations.

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required)
- **Request body:** `application/json` → `ChatRequest`
- **Responses:**
  - `200`: Successful Response (`ChatAnswerResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/documents/{document_id}/clauses`

**Get Document Clauses**

Return segmented clauses with risk levels and reasons (red first by default).

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required), `lang` (query), `sort` (query)
- **Responses:**
  - `200`: Successful Response (array of `ClauseResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/drafts`

**Create Draft**

Generate an editable draft from a template and user answers with disclaimer.

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `DraftRequest`
- **Responses:**
  - `200`: Successful Response (`DraftResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/drafts/templates`

**Get Draft Templates**

Return available draft templates and guided questions in English or Telugu.

- **Auth:** Public
- **Parameters:** `lang` (query)
- **Responses:**
  - `200`: Successful Response (array of `DraftTemplateInfo`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/files/{token}`

**Download Signed File**

Serve a private file for a valid, unexpired local HMAC signed token.

- **Auth:** Public
- **Parameters:** `token` (path, required)
- **Responses:**
  - `200`: Successful Response (—)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/health`

**Health Check**

Return service liveness status, version, and current UTC time.

- **Auth:** Public
- **Responses:**
  - `200`: Successful Response (`HealthResponse`)

### `GET /api/v1/lawyer/cases`

**List Cases**

List owned cases with search, status/stage/tag filters, and pagination (L2).

- **Auth:** Bearer JWT
- **Parameters:** `q` (query), `status` (query), `stage` (query), `tag` (query), `page` (query), `page_size` (query)
- **Responses:**
  - `200`: Successful Response (`CaseListResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases`

**Create Case**

Create a new case workspace owned by the authenticated verified lawyer (L2).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `CaseCreateRequest`
- **Responses:**
  - `201`: Successful Response (`CaseResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}`

**Get Case**

Return one owned case or 404 if absent/owned by another lawyer (L2).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`CaseResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/lawyer/cases/{case_id}`

**Update Case**

Update fields on an owned case (L2).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`CaseResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/lawyer/cases/{case_id}`

**Delete Case**

Delete an owned case with explicit confirm=true; keeps documents by default (L2).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `confirm` (query), `delete_documents` (query)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/authorities`

**List Authorities**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (array of `CaseAuthorityResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/authorities`

**Add Authority**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseAuthorityCreateRequest`
- **Responses:**
  - `201`: Successful Response (`CaseAuthorityResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/lawyer/cases/{case_id}/authorities/{authority_id}`

**Delete Authority**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `authority_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/brief`

**Read Latest Case Brief**

Return the latest stored brief version for an owned case (L4).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`CaseBriefResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/brief`

**Create Case Brief**

Generate and persist a new versioned pre-trial case brief (L4).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseBriefGenerateRequest` | `null`
- **Responses:**
  - `201`: Successful Response (`CaseBriefResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/lawyer/cases/{case_id}/brief`

**Edit Latest Case Brief**

Edit sections on the latest stored brief and mark edited_by_user=True (L4).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseBriefPatchRequest`
- **Responses:**
  - `200`: Successful Response (`CaseBriefResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/chat`

**Get Case Chat History**

Return saved case-scoped chat messages for an owned case (L6).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`CaseChatHistoryResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/chat`

**Chat Across Case**

Ask a question across all documents in a case plus the law corpus (L6).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseChatRequest`
- **Responses:**
  - `200`: Successful Response (`CaseChatAnswerResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/compare`

**Compare Case Documents**

Compare two documents belonging to the same owned case (L13).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseCompareRequest`
- **Responses:**
  - `200`: Successful Response (`CompareResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/documents`

**List Case Documents**

List documents linked to an owned case (L3).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (array of `DocumentListItem`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/documents`

**Upload Case Document**

Upload a new document directly into a case reusing the citizen pipeline (L3).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `multipart/form-data` → `Body_upload_case_document_api_v1_lawyer_cases__case_id__documents_post`
- **Responses:**
  - `202`: Successful Response (`DocumentUploadResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/documents/link`

**Link Existing Document To Case**

Link an existing owned document into a case (L3).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `LinkDocumentRequest`
- **Responses:**
  - `200`: Successful Response (`object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/evidence`

**List Evidence**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (array of `CaseEvidenceResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/evidence`

**Create Evidence**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseEvidenceCreateRequest`
- **Responses:**
  - `201`: Successful Response (`CaseEvidenceResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/lawyer/cases/{case_id}/evidence/{evidence_id}`

**Update Evidence**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `evidence_id` (path, required)
- **Request body:** `application/json` → `CaseEvidenceUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`CaseEvidenceResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/lawyer/cases/{case_id}/evidence/{evidence_id}`

**Delete Evidence**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `evidence_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/export`

**Export Case Json**

Export brief, timeline, notes, hearings, tasks, evidence, and authorities as JSON (L15).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`CaseExportResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/hearings`

**List Hearings**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (array of `HearingResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/hearings`

**Create Hearing**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `HearingCreateRequest`
- **Responses:**
  - `201`: Successful Response (`HearingResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/lawyer/cases/{case_id}/hearings/{hearing_id}`

**Update Hearing**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `hearing_id` (path, required)
- **Request body:** `application/json` → `HearingUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`HearingResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/lawyer/cases/{case_id}/hearings/{hearing_id}`

**Delete Hearing**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `hearing_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/notes`

**List Notes**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (array of `CaseNoteResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/notes`

**Create Note**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseNoteCreateRequest`
- **Responses:**
  - `201`: Successful Response (`CaseNoteResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/lawyer/cases/{case_id}/notes/{note_id}`

**Update Note**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `note_id` (path, required)
- **Request body:** `application/json` → `CaseNoteUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`CaseNoteResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/lawyer/cases/{case_id}/notes/{note_id}`

**Delete Note**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `note_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/tasks`

**List Tasks**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (array of `CaseTaskResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/cases/{case_id}/tasks`

**Create Task**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Request body:** `application/json` → `CaseTaskCreateRequest`
- **Responses:**
  - `201`: Successful Response (`CaseTaskResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `PATCH /api/v1/lawyer/cases/{case_id}/tasks/{task_id}`

**Update Task**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `task_id` (path, required)
- **Request body:** `application/json` → `CaseTaskUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`CaseTaskResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/lawyer/cases/{case_id}/tasks/{task_id}`

**Delete Task**

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required), `task_id` (path, required)
- **Responses:**
  - `204`: Successful Response
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/cases/{case_id}/timeline`

**Get Lawyer Case Timeline**

Reuse services/timeline.py and add hearings, filings, and case notes (L7).

- **Auth:** Bearer JWT
- **Parameters:** `case_id` (path, required)
- **Responses:**
  - `200`: Successful Response (`LawyerTimelineResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/dashboard`

**Lawyer Dashboard**

Return operational counts for the verified lawyer's dashboard (L2, L5, L9).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`LawyerDashboardResponse`)

### `GET /api/v1/lawyer/documents/{document_id}/clauses`

**Get Lawyer Document Clauses**

Return clauses with section references/formal wording or plain citizen wording (L11).

- **Auth:** Bearer JWT
- **Parameters:** `document_id` (path, required), `mode` (query)
- **Responses:**
  - `200`: Successful Response (`LawyerClausesResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `POST /api/v1/lawyer/drafts`

**Create Lawyer Draft**

Generate a lawyer draft using case facts only when explicitly selected (L12).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `LawyerDraftRequest`
- **Responses:**
  - `200`: Successful Response (`LawyerDraftResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/hearings/upcoming`

**Upcoming Hearings**

List upcoming hearings across all owned cases for the next N days (default 30) (L5).

- **Auth:** Bearer JWT
- **Parameters:** `days` (query)
- **Responses:**
  - `200`: Successful Response (array of `HearingResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/profile`

**Get Lawyer Profile**

Return the verified lawyer's Bar Council profile (L1).

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`LawyerProfileResponse`)

### `PATCH /api/v1/lawyer/profile`

**Update Lawyer Profile**

Update editable lawyer profile fields without changing verification status (L1).

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `LawyerProfileUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`LawyerProfileResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/lawyer/search/law`

**Search Law Corpus**

Hybrid keyword + section + vector search over the shared law corpus (L10).

- **Auth:** Bearer JWT
- **Parameters:** `q` (query, required), `section` (query), `limit` (query)
- **Responses:**
  - `200`: Successful Response (array of `LawSearchResultItem`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/me`

**Get Me**

Return the authenticated user's profile, role, status, and preferences.

- **Auth:** Bearer JWT
- **Responses:**
  - `200`: Successful Response (`UserResponse`)

### `PATCH /api/v1/me`

**Update Me**

Update the authenticated user's preferred language or text size.

- **Auth:** Bearer JWT
- **Request body:** `application/json` → `UserUpdateRequest`
- **Responses:**
  - `200`: Successful Response (`UserResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `DELETE /api/v1/me`

**Delete Me**

Permanently delete the authenticated user's account, files, and all data.

- **Auth:** Bearer JWT
- **Responses:**
  - `204`: Successful Response

### `POST /api/v1/messages/{message_id}/feedback`

**Submit Message Feedback**

Record thumbs up, thumbs down, or report feedback for an owned message.

- **Auth:** Bearer JWT
- **Parameters:** `message_id` (path, required)
- **Request body:** `application/json` → `FeedbackRequest`
- **Responses:**
  - `200`: Successful Response (`FeedbackResponse`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/public/announcements/active`

**Get Active Announcements**

Return announcements whose active window includes the current UTC time.

- **Auth:** Public
- **Parameters:** `lang` (query)
- **Responses:**
  - `200`: Successful Response (array of `PublicAnnouncementItem`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/public/glossary`

**Get Public Glossary**

Public searchable glossary terms in English or Telugu.

- **Auth:** Public
- **Parameters:** `lang` (query), `q` (query)
- **Responses:**
  - `200`: Successful Response (array of `object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/public/legal-aid`

**Get Public Legal Aid**

Public searchable directory of free legal aid bodies and helplines.

- **Auth:** Public
- **Parameters:** `lang` (query), `q` (query)
- **Responses:**
  - `200`: Successful Response (array of `object`)
  - `422`: Validation Error (`HTTPValidationError`)

### `GET /api/v1/public/stats`

**Get Public Stats**

Return cached (10 min) anonymous aggregate metrics; counts < 50 return null.

- **Auth:** Public
- **Responses:**
  - `200`: Successful Response (`PublicStatsResponse`)

## Schemas

### `AdminAccountItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `email` | `string` | yes |
| `status` | `string` | yes |
| `totp_enabled` | `boolean` | yes |
| `must_change_password` | `boolean` | yes |
| `last_login_at` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminActionResponse`

| Field | Type | Required |
| --- | --- | --- |
| `status` | `string` | no |
| `id` | `string` | `null` | no |
| `detail` | `string` | `null` | no |

### `AdminAiSettingsResponse`

| Field | Type | Required |
| --- | --- | --- |
| `provider` | `string` | yes |
| `model` | `string` | yes |
| `fallback_provider` | `string` | yes |
| `fallback_model` | `string` | yes |
| `rpm_limit` | `integer` | yes |
| `price_table_per_1m` | `object` | yes |
| `prompt_versions` | `object` | yes |

### `AdminAiSettingsUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `provider` | `string` | `null` | no |
| `model` | `string` | `null` | no |
| `rpm_limit` | `integer` | `null` | no |
| `price_table_per_1m` | `object` | `null` | no |

### `AdminAiTestResponse`

| Field | Type | Required |
| --- | --- | --- |
| `ok` | `boolean` | yes |
| `provider` | `string` | yes |
| `model` | `string` | yes |
| `latency_ms` | `number` | yes |
| `sample_output_preview` | `string` | yes |

### `AdminAnnouncementCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `text_en` | `string` | yes |
| `text_te` | `string` | yes |
| `starts_at` | `string` | yes |
| `ends_at` | `string` | yes |

### `AdminAnnouncementItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `text_en` | `string` | yes |
| `text_te` | `string` | yes |
| `starts_at` | `string` | yes |
| `ends_at` | `string` | yes |
| `created_by` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminAuditLogItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `actor_id` | `string` | `null` | no |
| `actor_role` | `string` | yes |
| `action` | `string` | yes |
| `target_type` | `string` | yes |
| `target_id` | `string` | `null` | no |
| `before_json` | `object` | `null` | no |
| `after_json` | `object` | `null` | no |
| `ip` | `string` | `null` | no |
| `user_agent` | `string` | `null` | no |
| `request_id` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminAuditLogListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminAuditLogItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminChangePasswordRequest`

| Field | Type | Required |
| --- | --- | --- |
| `current_password` | `string` | yes |
| `new_password` | `string` | yes |

### `AdminChangePasswordResponse`

| Field | Type | Required |
| --- | --- | --- |
| `status` | `string` | no |
| `pre_auth_token` | `string` | `null` | no |
| `admin_access_token` | `string` | `null` | no |

### `AdminContentCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `language` | `string` | no |
| `data_json` | `object` | yes |
| `reviewed` | `boolean` | no |

### `AdminContentItemResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `kind` | `string` | yes |
| `language` | `string` | yes |
| `data_json` | `object` | yes |

### `AdminContentUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `data_json` | `object` | `null` | no |
| `reviewed` | `boolean` | `null` | no |

### `AdminCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `initial_password` | `string` | yes |

### `AdminErrorLogsResponse`

| Field | Type | Required |
| --- | --- | --- |
| `request_errors` | array of `AdminRequestLogItem` | yes |
| `failed_jobs` | array of `AdminFailedJobItem` | yes |
| `total_request_errors` | `integer` | yes |
| `total_failed_jobs` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminFailedJobItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `document_id` | `string` | yes |
| `step` | `string` | yes |
| `status` | `string` | yes |
| `error` | `string` | `null` | no |
| `updated_at` | `string` | yes |

### `AdminFeatureFlagItem`

| Field | Type | Required |
| --- | --- | --- |
| `key` | `string` | yes |
| `enabled` | `boolean` | yes |
| `description` | `string` | yes |
| `updated_by` | `string` | `null` | no |
| `updated_at` | `string` | yes |

### `AdminFeedbackItem`

| Field | Type | Required |
| --- | --- | --- |
| `message_id` | `string` | yes |
| `feedback` | `string` | yes |
| `question` | `string` | yes |
| `answer` | `string` | yes |
| `cited_sources` | array of `object` | yes |
| `language` | `string` | yes |
| `resolved` | `boolean` | yes |
| `resolution_note` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminFeedbackListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminFeedbackItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminFeedbackResolveRequest`

| Field | Type | Required |
| --- | --- | --- |
| `note` | `string` | no |

### `AdminFlagUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `enabled` | `boolean` | yes |

### `AdminLawIngestRequest`

| Field | Type | Required |
| --- | --- | --- |
| `law_name` | `string` | yes |
| `source_url` | `string` | no |
| `sections` | array of `object` | yes |

### `AdminLawSummaryItem`

| Field | Type | Required |
| --- | --- | --- |
| `law_name` | `string` | yes |
| `section_count` | `integer` | yes |
| `source_url` | `string` | yes |

### `AdminLawyerDecisionRequest`

| Field | Type | Required |
| --- | --- | --- |
| `decision` | `string` | yes |
| `reason` | `string` | no |

### `AdminLlmLogItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `feature` | `string` | yes |
| `provider` | `string` | yes |
| `model` | `string` | yes |
| `tokens_in` | `integer` | yes |
| `tokens_out` | `integer` | yes |
| `latency_ms` | `number` | yes |
| `status` | `string` | yes |
| `estimated_cost` | `number` | yes |
| `user_id` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminLlmLogListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminLlmLogItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminLoginRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `password` | `string` | yes |

### `AdminLogoutResponse`

| Field | Type | Required |
| --- | --- | --- |
| `status` | `string` | no |

### `AdminMetricsResponse`

| Field | Type | Required |
| --- | --- | --- |
| `users_by_role` | `object` | yes |
| `users_by_status` | `object` | yes |
| `new_users_per_day` | array of `DailyCountPoint` | yes |
| `documents_processed_per_day` | array of `DailyCountPoint` | yes |
| `questions_per_day` | array of `DailyCountPoint` | yes |
| `median_processing_seconds` | `number` | `null` | no |
| `p95_processing_seconds` | `number` | `null` | no |
| `failed_jobs_total` | `integer` | yes |
| `queue_depth` | `integer` | yes |
| `llm_calls_total` | `integer` | yes |
| `llm_tokens_in_total` | `integer` | yes |
| `llm_tokens_out_total` | `integer` | yes |
| `llm_estimated_cost_total` | `number` | yes |
| `llm_per_day` | array of `DailyLlmPoint` | yes |

### `AdminPendingLawyerItem`

| Field | Type | Required |
| --- | --- | --- |
| `user_id` | `string` | yes |
| `email` | `string` | yes |
| `full_name` | `string` | yes |
| `enrolment_no` | `string` | yes |
| `state_bar_council` | `string` | yes |
| `practice_areas` | array of `string` | yes |
| `courts` | array of `string` | yes |
| `languages` | array of `string` | yes |
| `verification_status` | `string` | yes |
| `rejection_reason` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminPendingLawyerListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminPendingLawyerItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminPreAuthResponse`

| Field | Type | Required |
| --- | --- | --- |
| `pre_auth_token` | `string` | yes |
| `token_type` | `string` | no |
| `expires_in` | `integer` | yes |
| `must_change_password` | `boolean` | yes |
| `totp_enabled` | `boolean` | yes |

### `AdminReasonRequest`

| Field | Type | Required |
| --- | --- | --- |
| `reason` | `string` | no |

### `AdminRequestLogItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `request_id` | `string` | `null` | no |
| `method` | `string` | yes |
| `path_template` | `string` | yes |
| `status` | `integer` | yes |
| `latency_ms` | `number` | yes |
| `user_id` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminRequestLogListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminRequestLogItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminSecurityEventItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `kind` | `string` | yes |
| `user_id` | `string` | `null` | no |
| `ip` | `string` | `null` | no |
| `user_agent` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminSecurityEventListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminSecurityEventItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminSettingsUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `maintenance_mode` | `object` | `null` | no |
| `log_retention_days` | `object` | `null` | no |

### `AdminSiteSettingItem`

| Field | Type | Required |
| --- | --- | --- |
| `key` | `string` | yes |
| `value_json` | `object` | yes |
| `updated_by` | `string` | `null` | no |
| `updated_at` | `string` | yes |

### `AdminTokenResponse`

| Field | Type | Required |
| --- | --- | --- |
| `access_token` | `string` | yes |
| `token_type` | `string` | no |
| `expires_in` | `integer` | yes |
| `email` | `string` | yes |
| `role` | `string` | no |
| `recovery_codes` | array of `string` | `null` | no |

### `AdminTotpSetupResponse`

| Field | Type | Required |
| --- | --- | --- |
| `provisioning_uri` | `string` | yes |
| `qr_code_data_url` | `string` | yes |

### `AdminTotpVerifyRequest`

| Field | Type | Required |
| --- | --- | --- |
| `code` | `string` | `null` | no |
| `recovery_code` | `string` | `null` | no |

### `AdminUserDetail`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `email` | `string` | yes |
| `role` | `string` | yes |
| `status` | `string` | yes |
| `verification_status` | `string` | `null` | no |
| `last_login_at` | `string` | `null` | no |
| `created_at` | `string` | yes |
| `document_count` | `integer` | yes |
| `chat_count` | `integer` | yes |
| `must_change_password` | `boolean` | yes |
| `totp_enabled` | `boolean` | yes |

### `AdminUserItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `email` | `string` | yes |
| `role` | `string` | yes |
| `status` | `string` | yes |
| `verification_status` | `string` | `null` | no |
| `last_login_at` | `string` | `null` | no |
| `created_at` | `string` | yes |

### `AdminUserListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `AdminUserItem` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `AdminUserRoleUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `role` | `string` | yes |
| `reason` | `string` | no |

### `AnalysisResponse`

| Field | Type | Required |
| --- | --- | --- |
| `document_id` | `string` | yes |
| `language` | `string` | yes |
| `model` | `string` | yes |
| `created_at` | `string` | yes |
| `summary_status` | `string` | no |
| `fields_status` | `string` | no |
| `risks_status` | `string` | no |
| `summary` | `DocumentSummary` | yes |
| `fields` | `StructuredFields` | yes |
| `clauses` | array of `ClauseResponse` | no |
| `red_clause_count` | `integer` | no |
| `yellow_clause_count` | `integer` | no |
| `green_clause_count` | `integer` | no |
| `disclaimer` | `string` | yes |

### `AuthResponse`

| Field | Type | Required |
| --- | --- | --- |
| `access_token` | `string` | yes |
| `refresh_token` | `string` | yes |
| `token_type` | `string` | no |
| `expires_in` | `integer` | yes |
| `user` | `UserResponse` | yes |

### `Body_upload_case_document_api_v1_lawyer_cases__case_id__documents_post`

| Field | Type | Required |
| --- | --- | --- |
| `file` | `string` | yes |
| `title` | `string` | `null` | no |
| `doc_type` | `string` | `null` | no |
| `language` | `string` | `null` | no |

### `Body_upload_document_api_v1_documents_post`

| Field | Type | Required |
| --- | --- | --- |
| `file` | `string` | yes |
| `title` | `string` | `null` | no |
| `doc_type` | `string` | `null` | no |
| `case_id` | `string` | `null` | no |
| `language` | `string` | `null` | no |

### `BriefAuthorityItem`

| Field | Type | Required |
| --- | --- | --- |
| `authority_id` | `string` | yes |
| `law_name` | `string` | yes |
| `section` | `string` | yes |
| `source_url` | `string` | yes |
| `note` | `string` | `null` | no |
| `sources` | array of `BriefSource` | yes |

### `BriefEvidenceItem`

| Field | Type | Required |
| --- | --- | --- |
| `evidence_id` | `string` | yes |
| `kind` | `string` | yes |
| `title` | `string` | yes |
| `status` | `string` | yes |
| `sources` | array of `BriefSource` | yes |

### `BriefNoteItem`

| Field | Type | Required |
| --- | --- | --- |
| `note_id` | `string` | yes |
| `body` | `string` | yes |
| `clause_id` | `string` | `null` | no |
| `created_at` | `string` | yes |
| `sources` | array of `BriefSource` | yes |

### `BriefSource`

| Field | Type | Required |
| --- | --- | --- |
| `source_id` | `string` | `null` | no |
| `source_kind` | `string` | no |
| `document_id` | `string` | `null` | no |
| `document_title` | `string` | `null` | no |
| `page_no` | `integer` | `null` | no |
| `clause_no` | `string` | `null` | no |
| `ref_id` | `string` | `null` | no |

### `BriefTaskItem`

| Field | Type | Required |
| --- | --- | --- |
| `task_id` | `string` | yes |
| `title` | `string` | yes |
| `due_date` | `string` | `null` | no |
| `priority` | `string` | yes |
| `sources` | array of `BriefSource` | yes |

### `CaseAuthorityCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `law_chunk_id` | `string` | yes |
| `note` | `string` | `null` | no |

### `CaseAuthorityResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `case_id` | `string` | yes |
| `law_chunk_id` | `string` | yes |
| `law_name` | `string` | yes |
| `section` | `string` | yes |
| `text` | `string` | yes |
| `source_url` | `string` | yes |
| `note` | `string` | `null` | no |

### `CaseBriefData`

| Field | Type | Required |
| --- | --- | --- |
| `header` | `CaseBriefHeader` | yes |
| `snapshot` | array of `SourcedStatement` | no |
| `key_facts` | array of `SourcedStatement` | no |
| `chronology` | array of `ChronologyItem` | no |
| `claims_and_amounts` | array of `SourcedStatement` | no |
| `risks_and_issues` | array of `RiskIssueItem` | no |
| `open_tasks` | array of `BriefTaskItem` | no |
| `latest_notes` | array of `BriefNoteItem` | no |
| `evidence` | array of `BriefEvidenceItem` | no |
| `authorities` | array of `BriefAuthorityItem` | no |
| `verify_points` | array of `SourcedStatement` | no |
| `disclaimer` | `string` | no |

### `CaseBriefGenerateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `lang` | `string` | `null` | no |

### `CaseBriefHeader`

| Field | Type | Required |
| --- | --- | --- |
| `case_id` | `string` | yes |
| `title` | `string` | yes |
| `case_number` | `string` | `null` | no |
| `court` | `string` | `null` | no |
| `client_name` | `string` | `null` | no |
| `opposite_party` | `string` | `null` | no |
| `stage` | `string` | `null` | no |
| `status` | `string` | yes |
| `next_hearing_date` | `string` | `null` | no |
| `days_to_next_hearing` | `integer` | `null` | no |

### `CaseBriefPatchRequest`

| Field | Type | Required |
| --- | --- | --- |
| `snapshot` | array of `SourcedStatement` | `null` | no |
| `key_facts` | array of `SourcedStatement` | `null` | no |
| `chronology` | array of `ChronologyItem` | `null` | no |
| `claims_and_amounts` | array of `SourcedStatement` | `null` | no |
| `risks_and_issues` | array of `RiskIssueItem` | `null` | no |
| `verify_points` | array of `SourcedStatement` | `null` | no |

### `CaseBriefResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `case_id` | `string` | yes |
| `version` | `integer` | yes |
| `generated_at` | `string` | yes |
| `edited_by_user` | `boolean` | yes |
| `is_stale` | `boolean` | yes |
| `brief` | `CaseBriefData` | yes |

### `CaseChatAnswerResponse`

| Field | Type | Required |
| --- | --- | --- |
| `chat_id` | `string` | `null` | no |
| `case_id` | `string` | yes |
| `message_id` | `string` | `null` | no |
| `question_message_id` | `string` | `null` | no |
| `answer` | `string` | yes |
| `found` | `boolean` | yes |
| `weak_retrieval` | `boolean` | no |
| `unverified_citations_dropped` | `boolean` | no |
| `language` | `string` | yes |
| `citations` | array of `CitationSource` | no |
| `disclaimer` | `string` | yes |

### `CaseChatHistoryResponse`

| Field | Type | Required |
| --- | --- | --- |
| `case_id` | `string` | yes |
| `messages` | array of `CaseChatMessageItem` | no |

### `CaseChatMessageItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `role` | `string` | yes |
| `text` | `string` | yes |
| `language` | `string` | yes |
| `sources` | array of `CitationSource` | no |
| `created_at` | `string` | yes |

### `CaseChatRequest`

| Field | Type | Required |
| --- | --- | --- |
| `question` | `string` | yes |
| `lang` | `string` | `null` | no |

### `CaseCompareRequest`

| Field | Type | Required |
| --- | --- | --- |
| `document_a_id` | `string` | yes |
| `document_b_id` | `string` | yes |
| `lang` | `string` | `null` | no |

### `CaseCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `title` | `string` | yes |
| `case_number` | `string` | `null` | no |
| `court` | `string` | `null` | no |
| `case_type` | `string` | `null` | no |
| `stage` | `string` | `null` | no |
| `client_name` | `string` | `null` | no |
| `opposite_party` | `string` | `null` | no |
| `status` | `string` | no |
| `tags` | array of `string` | no |

### `CaseEvidenceCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `kind` | `string` | no |
| `title` | `string` | yes |
| `status` | `string` | no |

### `CaseEvidenceResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `case_id` | `string` | yes |
| `kind` | `string` | yes |
| `title` | `string` | yes |
| `status` | `string` | yes |

### `CaseEvidenceUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `kind` | `string` | `null` | no |
| `title` | `string` | `null` | no |
| `status` | `string` | `null` | no |

### `CaseExportResponse`

| Field | Type | Required |
| --- | --- | --- |
| `case` | `CaseResponse` | yes |
| `brief` | `CaseBriefResponse` | `null` | no |
| `timeline` | `LawyerTimelineResponse` | yes |
| `notes` | array of `CaseNoteResponse` | no |
| `hearings` | array of `HearingResponse` | no |
| `tasks` | array of `CaseTaskResponse` | no |
| `evidence` | array of `CaseEvidenceResponse` | no |
| `authorities` | array of `CaseAuthorityResponse` | no |
| `exported_at` | `string` | yes |
| `disclaimer` | `string` | yes |

### `CaseListResponse`

| Field | Type | Required |
| --- | --- | --- |
| `items` | array of `CaseResponse` | yes |
| `total` | `integer` | yes |
| `page` | `integer` | yes |
| `page_size` | `integer` | yes |

### `CaseNoteCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `body` | `string` | yes |
| `clause_id` | `string` | `null` | no |

### `CaseNoteResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `case_id` | `string` | yes |
| `clause_id` | `string` | `null` | no |
| `body` | `string` | yes |
| `created_at` | `string` | yes |
| `updated_at` | `string` | yes |

### `CaseNoteUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `body` | `string` | yes |

### `CaseResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `owner_id` | `string` | yes |
| `title` | `string` | yes |
| `case_number` | `string` | `null` | no |
| `court` | `string` | `null` | no |
| `case_type` | `string` | `null` | no |
| `stage` | `string` | `null` | no |
| `client_name` | `string` | `null` | no |
| `opposite_party` | `string` | `null` | no |
| `status` | `string` | yes |
| `tags` | array of `string` | yes |
| `created_at` | `string` | yes |
| `document_count` | `integer` | no |
| `next_hearing_date` | `string` | `null` | no |

### `CaseTaskCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `title` | `string` | yes |
| `due_date` | `string` | `null` | no |
| `priority` | `string` | no |

### `CaseTaskResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `case_id` | `string` | yes |
| `title` | `string` | yes |
| `due_date` | `string` | `null` | no |
| `priority` | `string` | yes |
| `done` | `boolean` | yes |

### `CaseTaskUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `title` | `string` | `null` | no |
| `due_date` | `string` | `null` | no |
| `priority` | `string` | `null` | no |
| `done` | `boolean` | `null` | no |

### `CaseTimelineResponse`

| Field | Type | Required |
| --- | --- | --- |
| `case_id` | `string` | yes |
| `document_count` | `integer` | yes |
| `events` | array of `TimelineEvent` | no |
| `undated_events` | array of `TimelineEvent` | no |

### `CaseUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `title` | `string` | `null` | no |
| `case_number` | `string` | `null` | no |
| `court` | `string` | `null` | no |
| `case_type` | `string` | `null` | no |
| `stage` | `string` | `null` | no |
| `client_name` | `string` | `null` | no |
| `opposite_party` | `string` | `null` | no |
| `status` | `string` | `null` | no |
| `tags` | array of `string` | `null` | no |

### `ChatAnswerResponse`

| Field | Type | Required |
| --- | --- | --- |
| `chat_id` | `string` | yes |
| `message_id` | `string` | yes |
| `question_message_id` | `string` | yes |
| `answer` | `string` | yes |
| `found` | `boolean` | yes |
| `weak_retrieval` | `boolean` | no |
| `unverified_citations_dropped` | `boolean` | no |
| `language` | `string` | yes |
| `citations` | array of `CitationSource` | no |
| `disclaimer` | `string` | yes |

### `ChatHistoryResponse`

| Field | Type | Required |
| --- | --- | --- |
| `chat_id` | `string` | `null` | no |
| `document_id` | `string` | yes |
| `created_at` | `string` | `null` | no |
| `messages` | array of `ChatMessageResponse` | no |

### `ChatMessageResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `role` | `string` | yes |
| `text` | `string` | yes |
| `language` | `string` | yes |
| `sources` | array of `CitationSource` | no |
| `feedback` | `string` | `null` | no |

### `ChatRequest`

| Field | Type | Required |
| --- | --- | --- |
| `question` | `string` | yes |
| `lang` | `string` | `null` | no |

### `ChronologyItem`

| Field | Type | Required |
| --- | --- | --- |
| `date` | `string` | `null` | no |
| `text` | `string` | yes |
| `sources` | array of `BriefSource` | yes |

### `CitationSource`

| Field | Type | Required |
| --- | --- | --- |
| `source_id` | `string` | yes |
| `kind` | `string` | yes |
| `document_id` | `string` | `null` | no |
| `document_title` | `string` | `null` | no |
| `page_no` | `integer` | `null` | no |
| `clause_no` | `string` | `null` | no |
| `law_name` | `string` | `null` | no |
| `section` | `string` | `null` | no |
| `source_url` | `string` | `null` | no |
| `excerpt` | `string` | yes |
| `score` | `number` | no |

### `ClauseResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `page_no` | `integer` | yes |
| `clause_no` | `string` | yes |
| `text` | `string` | yes |
| `risk_level` | `string` | `null` | no |
| `risk_reason` | `string` | `null` | no |
| `summary` | `string` | `null` | no |

### `CompareRequest`

| Field | Type | Required |
| --- | --- | --- |
| `document_a_id` | `string` | yes |
| `document_b_id` | `string` | yes |
| `lang` | `string` | `null` | no |

### `CompareResponse`

| Field | Type | Required |
| --- | --- | --- |
| `document_a_id` | `string` | yes |
| `document_a_title` | `string` | yes |
| `document_b_id` | `string` | yes |
| `document_b_title` | `string` | yes |
| `language` | `string` | yes |
| `added_count` | `integer` | no |
| `removed_count` | `integer` | no |
| `changed_count` | `integer` | no |
| `changes` | array of `ComparedClause` | no |
| `model` | `string` | yes |
| `disclaimer` | `string` | yes |

### `ComparedClause`

| Field | Type | Required |
| --- | --- | --- |
| `change_type` | `string` | yes |
| `clause_no_a` | `string` | `null` | no |
| `clause_no_b` | `string` | `null` | no |
| `text_a` | `string` | `null` | no |
| `text_b` | `string` | `null` | no |
| `summary` | `string` | yes |
| `risk_level` | `string` | `null` | no |

### `DailyCountPoint`

| Field | Type | Required |
| --- | --- | --- |
| `day` | `string` | yes |
| `count` | `integer` | yes |

### `DailyLlmPoint`

| Field | Type | Required |
| --- | --- | --- |
| `day` | `string` | yes |
| `calls` | `integer` | yes |
| `tokens_in` | `integer` | yes |
| `tokens_out` | `integer` | yes |
| `estimated_cost` | `number` | yes |

### `DeadlineResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `document_id` | `string` | yes |
| `document_title` | `string` | `null` | no |
| `title` | `string` | yes |
| `due_date` | `string` | `null` | no |
| `base_text` | `string` | yes |
| `confirmed` | `boolean` | yes |
| `reminder_sent` | `boolean` | yes |
| `needs_base_date` | `boolean` | no |
| `relative_days` | `integer` | `null` | no |

### `DeadlineUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `title` | `string` | `null` | no |
| `due_date` | `string` | `null` | no |
| `clear_due_date` | `boolean` | no |
| `base_date` | `string` | `null` | no |
| `confirmed` | `boolean` | `null` | no |

### `DocumentDetailResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `title` | `string` | yes |
| `doc_type` | `string` | `null` | no |
| `language` | `string` | yes |
| `case_id` | `string` | `null` | no |
| `status` | `string` | yes |
| `ocr_confidence` | `number` | `null` | no |
| `ocr_warning` | `boolean` | no |
| `created_at` | `string` | yes |
| `latest_job` | `JobSummary` | `null` | no |
| `download_url` | `string` | yes |

### `DocumentListItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `title` | `string` | yes |
| `doc_type` | `string` | `null` | no |
| `language` | `string` | yes |
| `case_id` | `string` | `null` | no |
| `status` | `string` | yes |
| `ocr_confidence` | `number` | `null` | no |
| `ocr_warning` | `boolean` | no |
| `created_at` | `string` | yes |
| `latest_job` | `JobSummary` | `null` | no |

### `DocumentSummary`

| Field | Type | Required |
| --- | --- | --- |
| `overview` | `string` | no |
| `purpose` | `string` | no |
| `parties` | array of `string` | no |
| `rights` | array of `string` | no |
| `obligations` | array of `string` | no |
| `amounts` | array of `string` | no |
| `penalties` | array of `string` | no |
| `dates` | array of `string` | no |
| `confidence_note` | `string` | no |
| `disclaimer` | `string` | no |

### `DocumentUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `title` | `string` | `null` | no |
| `language` | `string` | `null` | no |
| `doc_type` | `string` | `null` | no |

### `DocumentUploadResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `document_id` | `string` | yes |
| `job_id` | `string` | yes |
| `title` | `string` | yes |
| `status` | `string` | yes |

### `DraftQuestion`

| Field | Type | Required |
| --- | --- | --- |
| `key` | `string` | yes |
| `label` | `string` | yes |
| `required` | `boolean` | no |

### `DraftRequest`

| Field | Type | Required |
| --- | --- | --- |
| `template` | `string` | yes |
| `answers` | `object` | no |
| `lang` | `string` | `null` | no |

### `DraftResponse`

| Field | Type | Required |
| --- | --- | --- |
| `template` | `string` | yes |
| `language` | `string` | yes |
| `title` | `string` | yes |
| `draft_text` | `string` | yes |
| `disclaimer` | `string` | yes |
| `needs_lawyer_review` | `boolean` | no |
| `model` | `string` | yes |

### `DraftTemplateInfo`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `title` | `string` | yes |
| `description` | `string` | yes |
| `questions` | array of `DraftQuestion` | yes |

### `FeedbackRequest`

| Field | Type | Required |
| --- | --- | --- |
| `rating` | `string` | yes |
| `reason` | `string` | `null` | no |

### `FeedbackResponse`

| Field | Type | Required |
| --- | --- | --- |
| `message_id` | `string` | yes |
| `feedback` | `string` | yes |

### `ForgotPasswordRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |

### `ForgotPasswordResponse`

| Field | Type | Required |
| --- | --- | --- |
| `message` | `string` | yes |

### `HTTPValidationError`

| Field | Type | Required |
| --- | --- | --- |
| `detail` | array of `ValidationError` | no |

### `HealthResponse`

| Field | Type | Required |
| --- | --- | --- |
| `status` | `string` | yes |
| `version` | `string` | yes |
| `time` | `string` | yes |

### `HearingCreateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `hearing_date` | `string` | yes |
| `stage` | `string` | `null` | no |
| `outcome` | `string` | `null` | no |
| `next_date` | `string` | `null` | no |
| `notes` | `string` | `null` | no |
| `reminder_offsets_days` | array of `integer` | no |

### `HearingResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `case_id` | `string` | yes |
| `case_title` | `string` | `null` | no |
| `hearing_date` | `string` | yes |
| `stage` | `string` | `null` | no |
| `outcome` | `string` | `null` | no |
| `next_date` | `string` | `null` | no |
| `notes` | `string` | `null` | no |
| `reminder_offsets_days` | array of `integer` | yes |
| `reminder_times` | array of `string` | yes |

### `HearingUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `hearing_date` | `string` | `null` | no |
| `stage` | `string` | `null` | no |
| `outcome` | `string` | `null` | no |
| `next_date` | `string` | `null` | no |
| `notes` | `string` | `null` | no |
| `reminder_offsets_days` | array of `integer` | `null` | no |

### `JobSummary`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `step` | `string` | yes |
| `status` | `string` | yes |
| `error` | `string` | `null` | no |
| `updated_at` | `string` | yes |

### `LawSearchResultItem`

| Field | Type | Required |
| --- | --- | --- |
| `law_chunk_id` | `string` | yes |
| `law_name` | `string` | yes |
| `section` | `string` | yes |
| `text` | `string` | yes |
| `source_url` | `string` | yes |
| `score` | `number` | yes |

### `LawyerClauseItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `document_id` | `string` | yes |
| `page_no` | `integer` | yes |
| `clause_no` | `string` | yes |
| `text` | `string` | yes |
| `risk_level` | `string` | `null` | no |
| `risk_reason` | `string` | `null` | no |
| `summary` | `string` | `null` | no |
| `section_references` | array of `string` | no |
| `wording` | `string` | no |
| `mode` | `string` | yes |

### `LawyerClausesResponse`

| Field | Type | Required |
| --- | --- | --- |
| `document_id` | `string` | yes |
| `document_title` | `string` | yes |
| `mode` | `string` | yes |
| `clauses` | array of `LawyerClauseItem` | no |

### `LawyerDashboardResponse`

| Field | Type | Required |
| --- | --- | --- |
| `open_cases` | `integer` | yes |
| `hearings_this_week` | `integer` | yes |
| `overdue_tasks` | `integer` | yes |
| `documents_processing` | `integer` | yes |

### `LawyerDraftRequest`

| Field | Type | Required |
| --- | --- | --- |
| `template` | `string` | yes |
| `answers` | `object` | no |
| `lang` | `string` | `null` | no |
| `case_id` | `string` | `null` | no |
| `selected_clause_ids` | array of `string` | no |
| `selected_note_ids` | array of `string` | no |

### `LawyerDraftResponse`

| Field | Type | Required |
| --- | --- | --- |
| `template` | `string` | yes |
| `language` | `string` | yes |
| `title` | `string` | yes |
| `draft_text` | `string` | yes |
| `case_id` | `string` | `null` | no |
| `used_case_facts_count` | `integer` | no |
| `disclaimer` | `string` | yes |
| `model` | `string` | yes |

### `LawyerProfileResponse`

| Field | Type | Required |
| --- | --- | --- |
| `user_id` | `string` | yes |
| `full_name` | `string` | yes |
| `enrolment_no` | `string` | yes |
| `state_bar_council` | `string` | yes |
| `practice_areas` | array of `string` | yes |
| `courts` | array of `string` | yes |
| `languages` | array of `string` | yes |
| `verification_status` | `string` | yes |
| `verified_at` | `string` | `null` | no |
| `rejection_reason` | `string` | `null` | no |

### `LawyerProfileUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `full_name` | `string` | `null` | no |
| `state_bar_council` | `string` | `null` | no |
| `practice_areas` | array of `string` | `null` | no |
| `courts` | array of `string` | `null` | no |
| `languages` | array of `string` | `null` | no |

### `LawyerRegisterRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `password` | `string` | yes |
| `full_name` | `string` | yes |
| `enrolment_no` | `string` | yes |
| `state_bar_council` | `string` | yes |
| `practice_areas` | array of `string` | no |
| `courts` | array of `string` | no |
| `languages` | array of `string` | no |
| `language` | `string` | no |
| `text_size` | `string` | no |

### `LawyerTimelineEvent`

| Field | Type | Required |
| --- | --- | --- |
| `event_type` | `string` | yes |
| `date` | `string` | `null` | no |
| `title` | `string` | yes |
| `context` | `string` | no |
| `document_id` | `string` | `null` | no |
| `document_title` | `string` | `null` | no |
| `confirmed` | `boolean` | `null` | no |

### `LawyerTimelineResponse`

| Field | Type | Required |
| --- | --- | --- |
| `case_id` | `string` | yes |
| `title` | `string` | yes |
| `document_count` | `integer` | yes |
| `events` | array of `LawyerTimelineEvent` | yes |
| `undated_events` | array of `LawyerTimelineEvent` | yes |

### `LinkDocumentRequest`

| Field | Type | Required |
| --- | --- | --- |
| `document_id` | `string` | yes |

### `LoginRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `password` | `string` | yes |

### `PublicAnnouncementItem`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `text` | `string` | yes |
| `language` | `string` | yes |
| `starts_at` | `string` | yes |
| `ends_at` | `string` | yes |

### `PublicStatsResponse`

| Field | Type | Required |
| --- | --- | --- |
| `documents_processed` | `integer` | `null` | no |
| `questions_answered` | `integer` | `null` | no |
| `clauses_flagged` | `integer` | `null` | no |
| `median_processing_seconds` | `number` | `null` | no |
| `languages_supported` | `integer` | no |
| `document_types_supported` | `integer` | no |
| `window_days` | `integer` | no |

### `RefreshRequest`

| Field | Type | Required |
| --- | --- | --- |
| `refresh_token` | `string` | yes |

### `RegisterRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `password` | `string` | yes |
| `language` | `string` | no |
| `text_size` | `string` | no |

### `ResetPasswordRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `code` | `string` | yes |
| `new_password` | `string` | yes |

### `ResetPasswordResponse`

| Field | Type | Required |
| --- | --- | --- |
| `message` | `string` | yes |

### `RiskIssueItem`

| Field | Type | Required |
| --- | --- | --- |
| `risk_level` | `string` | no |
| `text` | `string` | yes |
| `sources` | array of `BriefSource` | yes |

### `SourcedStatement`

| Field | Type | Required |
| --- | --- | --- |
| `text` | `string` | yes |
| `sources` | array of `BriefSource` | yes |

### `StructuredFields`

| Field | Type | Required |
| --- | --- | --- |
| `document_type` | `string` | no |
| `parties` | array of `string` | no |
| `dates` | array of `string` | no |
| `amounts` | array of `string` | no |
| `jurisdiction` | `string` | `null` | no |

### `TimelineEvent`

| Field | Type | Required |
| --- | --- | --- |
| `event_type` | `string` | yes |
| `date` | `string` | `null` | no |
| `title` | `string` | yes |
| `document_id` | `string` | yes |
| `document_title` | `string` | yes |
| `doc_type` | `string` | `null` | no |
| `confirmed` | `boolean` | `null` | no |
| `needs_base_date` | `boolean` | `null` | no |
| `context` | `string` | `null` | no |

### `TokenResponse`

| Field | Type | Required |
| --- | --- | --- |
| `access_token` | `string` | yes |
| `refresh_token` | `string` | yes |
| `token_type` | `string` | no |
| `expires_in` | `integer` | yes |

### `UserResponse`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `email` | `string` | yes |
| `role` | `string` | no |
| `status` | `string` | no |
| `verification_status` | `string` | `null` | no |
| `language` | `string` | yes |
| `text_size` | `string` | yes |
| `created_at` | `string` | yes |

### `UserUpdateRequest`

| Field | Type | Required |
| --- | --- | --- |
| `language` | `string` | `null` | no |
| `text_size` | `string` | `null` | no |

### `ValidationError`

| Field | Type | Required |
| --- | --- | --- |
| `loc` | array of `string` | `integer` | yes |
| `msg` | `string` | yes |
| `type` | `string` | yes |

## Raw OpenAPI Schema

<details>
<summary>Click to expand OpenAPI JSON</summary>

```json
{
  "components": {
    "schemas": {
      "AdminAccountItem": {
        "description": "Administrator account summary (A13).",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "email": {
            "title": "Email",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "last_login_at": {
            "anyOf": [
              {
                "format": "date-time",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Last Login At"
          },
          "must_change_password": {
            "title": "Must Change Password",
            "type": "boolean"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "totp_enabled": {
            "title": "Totp Enabled",
            "type": "boolean"
          }
        },
        "required": [
          "id",
          "email",
          "status",
          "totp_enabled",
          "must_change_password",
          "created_at"
        ],
        "title": "AdminAccountItem",
        "type": "object"
      },
      "AdminActionResponse": {
        "properties": {
          "detail": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Detail"
          },
          "id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Id"
          },
          "status": {
            "default": "ok",
            "title": "Status",
            "type": "string"
          }
        },
        "title": "AdminActionResponse",
        "type": "object"
      },
      "AdminAiSettingsResponse": {
        "description": "Current AI provider, model, rate limit, price table, and prompt versions (A8).",
        "properties": {
          "fallback_model": {
            "title": "Fallback Model",
            "type": "string"
          },
          "fallback_provider": {
            "title": "Fallback Provider",
            "type": "string"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "price_table_per_1m": {
            "additionalProperties": {
              "items": {
                "type": "number"
              },
              "type": "array"
            },
            "title": "Price Table Per 1M",
            "type": "object"
          },
          "prompt_versions": {
            "additionalProperties": {
              "type": "string"
            },
            "title": "Prompt Versions",
            "type": "object"
          },
          "provider": {
            "title": "Provider",
            "type": "string"
          },
          "rpm_limit": {
            "title": "Rpm Limit",
            "type": "integer"
          }
        },
        "required": [
          "provider",
          "model",
          "fallback_provider",
          "fallback_model",
          "rpm_limit",
          "price_table_per_1m",
          "prompt_versions"
        ],
        "title": "AdminAiSettingsResponse",
        "type": "object"
      },
      "AdminAiSettingsUpdateRequest": {
        "properties": {
          "model": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Model"
          },
          "price_table_per_1m": {
            "anyOf": [
              {
                "additionalProperties": {
                  "items": {
                    "type": "number"
                  },
                  "type": "array"
                },
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "Price Table Per 1M"
          },
          "provider": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Provider"
          },
          "rpm_limit": {
            "anyOf": [
              {
                "maximum": 120.0,
                "minimum": 1.0,
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Rpm Limit"
          }
        },
        "title": "AdminAiSettingsUpdateRequest",
        "type": "object"
      },
      "AdminAiTestResponse": {
        "properties": {
          "latency_ms": {
            "title": "Latency Ms",
            "type": "number"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "ok": {
            "title": "Ok",
            "type": "boolean"
          },
          "provider": {
            "title": "Provider",
            "type": "string"
          },
          "sample_output_preview": {
            "title": "Sample Output Preview",
            "type": "string"
          }
        },
        "required": [
          "ok",
          "provider",
          "model",
          "latency_ms",
          "sample_output_preview"
        ],
        "title": "AdminAiTestResponse",
        "type": "object"
      },
      "AdminAnnouncementCreateRequest": {
        "properties": {
          "ends_at": {
            "format": "date-time",
            "title": "Ends At",
            "type": "string"
          },
          "starts_at": {
            "format": "date-time",
            "title": "Starts At",
            "type": "string"
          },
          "text_en": {
            "maxLength": 500,
            "minLength": 1,
            "title": "Text En",
            "type": "string"
          },
          "text_te": {
            "maxLength": 500,
            "minLength": 1,
            "title": "Text Te",
            "type": "string"
          }
        },
        "required": [
          "text_en",
          "text_te",
          "starts_at",
          "ends_at"
        ],
        "title": "AdminAnnouncementCreateRequest",
        "type": "object"
      },
      "AdminAnnouncementItem": {
        "description": "Bilingual announcement banner record (A10).",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "created_by": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Created By"
          },
          "ends_at": {
            "format": "date-time",
            "title": "Ends At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "starts_at": {
            "format": "date-time",
            "title": "Starts At",
            "type": "string"
          },
          "text_en": {
            "title": "Text En",
            "type": "string"
          },
          "text_te": {
            "title": "Text Te",
            "type": "string"
          }
        },
        "required": [
          "id",
          "text_en",
          "text_te",
          "starts_at",
          "ends_at",
          "created_at"
        ],
        "title": "AdminAnnouncementItem",
        "type": "object"
      },
      "AdminAuditLogItem": {
        "description": "Read-only view of an append-only audit log row (A4).",
        "properties": {
          "action": {
            "title": "Action",
            "type": "string"
          },
          "actor_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Actor Id"
          },
          "actor_role": {
            "title": "Actor Role",
            "type": "string"
          },
          "after_json": {
            "anyOf": [
              {
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "After Json"
          },
          "before_json": {
            "anyOf": [
              {
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "Before Json"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "ip": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Ip"
          },
          "request_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Request Id"
          },
          "target_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Target Id"
          },
          "target_type": {
            "title": "Target Type",
            "type": "string"
          },
          "user_agent": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "User Agent"
          }
        },
        "required": [
          "id",
          "actor_role",
          "action",
          "target_type",
          "created_at"
        ],
        "title": "AdminAuditLogItem",
        "type": "object"
      },
      "AdminAuditLogListResponse": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminAuditLogItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminAuditLogListResponse",
        "type": "object"
      },
      "AdminChangePasswordRequest": {
        "description": "Payload to change an admin's password (enforces >= 12 chars).",
        "properties": {
          "current_password": {
            "maxLength": 128,
            "minLength": 1,
            "title": "Current Password",
            "type": "string"
          },
          "new_password": {
            "maxLength": 128,
            "minLength": 12,
            "title": "New Password",
            "type": "string"
          }
        },
        "required": [
          "current_password",
          "new_password"
        ],
        "title": "AdminChangePasswordRequest",
        "type": "object"
      },
      "AdminChangePasswordResponse": {
        "description": "Response confirming password change and refreshing pre-auth / pwd_at timestamp.",
        "properties": {
          "admin_access_token": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Admin Access Token"
          },
          "pre_auth_token": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Pre Auth Token"
          },
          "status": {
            "const": "ok",
            "default": "ok",
            "title": "Status",
            "type": "string"
          }
        },
        "title": "AdminChangePasswordResponse",
        "type": "object"
      },
      "AdminContentCreateRequest": {
        "properties": {
          "data_json": {
            "title": "Data Json",
            "type": "object"
          },
          "language": {
            "default": "en",
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "reviewed": {
            "default": false,
            "title": "Reviewed",
            "type": "boolean"
          }
        },
        "required": [
          "data_json"
        ],
        "title": "AdminContentCreateRequest",
        "type": "object"
      },
      "AdminContentItemResponse": {
        "description": "Curated bilingual content record with reviewed flag (A7).",
        "properties": {
          "data_json": {
            "title": "Data Json",
            "type": "object"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "kind": {
            "title": "Kind",
            "type": "string"
          },
          "language": {
            "title": "Language",
            "type": "string"
          }
        },
        "required": [
          "id",
          "kind",
          "language",
          "data_json"
        ],
        "title": "AdminContentItemResponse",
        "type": "object"
      },
      "AdminContentUpdateRequest": {
        "properties": {
          "data_json": {
            "anyOf": [
              {
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "Data Json"
          },
          "reviewed": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Reviewed"
          }
        },
        "title": "AdminContentUpdateRequest",
        "type": "object"
      },
      "AdminCreateRequest": {
        "properties": {
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "initial_password": {
            "maxLength": 128,
            "minLength": 12,
            "title": "Initial Password",
            "type": "string"
          }
        },
        "required": [
          "email",
          "initial_password"
        ],
        "title": "AdminCreateRequest",
        "type": "object"
      },
      "AdminErrorLogsResponse": {
        "description": "Combined HTTP error logs (>= 400) and failed background jobs (A5).",
        "properties": {
          "failed_jobs": {
            "items": {
              "$ref": "#/components/schemas/AdminFailedJobItem"
            },
            "title": "Failed Jobs",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "request_errors": {
            "items": {
              "$ref": "#/components/schemas/AdminRequestLogItem"
            },
            "title": "Request Errors",
            "type": "array"
          },
          "total_failed_jobs": {
            "title": "Total Failed Jobs",
            "type": "integer"
          },
          "total_request_errors": {
            "title": "Total Request Errors",
            "type": "integer"
          }
        },
        "required": [
          "request_errors",
          "failed_jobs",
          "total_request_errors",
          "total_failed_jobs",
          "page",
          "page_size"
        ],
        "title": "AdminErrorLogsResponse",
        "type": "object"
      },
      "AdminFailedJobItem": {
        "description": "Metadata-only failed processing job summary (A5).",
        "properties": {
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "error": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Error"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "step": {
            "title": "Step",
            "type": "string"
          },
          "updated_at": {
            "format": "date-time",
            "title": "Updated At",
            "type": "string"
          }
        },
        "required": [
          "id",
          "document_id",
          "step",
          "status",
          "updated_at"
        ],
        "title": "AdminFailedJobItem",
        "type": "object"
      },
      "AdminFeatureFlagItem": {
        "description": "Single runtime feature flag state (A9).",
        "properties": {
          "description": {
            "title": "Description",
            "type": "string"
          },
          "enabled": {
            "title": "Enabled",
            "type": "boolean"
          },
          "key": {
            "title": "Key",
            "type": "string"
          },
          "updated_at": {
            "format": "date-time",
            "title": "Updated At",
            "type": "string"
          },
          "updated_by": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Updated By"
          }
        },
        "required": [
          "key",
          "enabled",
          "description",
          "updated_at"
        ],
        "title": "AdminFeatureFlagItem",
        "type": "object"
      },
      "AdminFeedbackItem": {
        "description": "Flagged answer feedback entry showing question, answer, and cited sources only (A11).",
        "properties": {
          "answer": {
            "title": "Answer",
            "type": "string"
          },
          "cited_sources": {
            "items": {
              "type": "object"
            },
            "title": "Cited Sources",
            "type": "array"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "feedback": {
            "title": "Feedback",
            "type": "string"
          },
          "language": {
            "title": "Language",
            "type": "string"
          },
          "message_id": {
            "title": "Message Id",
            "type": "string"
          },
          "question": {
            "title": "Question",
            "type": "string"
          },
          "resolution_note": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Resolution Note"
          },
          "resolved": {
            "title": "Resolved",
            "type": "boolean"
          }
        },
        "required": [
          "message_id",
          "feedback",
          "question",
          "answer",
          "cited_sources",
          "language",
          "resolved",
          "created_at"
        ],
        "title": "AdminFeedbackItem",
        "type": "object"
      },
      "AdminFeedbackListResponse": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminFeedbackItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminFeedbackListResponse",
        "type": "object"
      },
      "AdminFeedbackResolveRequest": {
        "properties": {
          "note": {
            "default": "",
            "maxLength": 500,
            "title": "Note",
            "type": "string"
          }
        },
        "title": "AdminFeedbackResolveRequest",
        "type": "object"
      },
      "AdminFlagUpdateRequest": {
        "properties": {
          "enabled": {
            "title": "Enabled",
            "type": "boolean"
          }
        },
        "required": [
          "enabled"
        ],
        "title": "AdminFlagUpdateRequest",
        "type": "object"
      },
      "AdminLawIngestRequest": {
        "properties": {
          "law_name": {
            "maxLength": 255,
            "minLength": 2,
            "title": "Law Name",
            "type": "string"
          },
          "sections": {
            "items": {
              "additionalProperties": {
                "type": "string"
              },
              "type": "object"
            },
            "title": "Sections",
            "type": "array"
          },
          "source_url": {
            "default": "",
            "maxLength": 512,
            "title": "Source Url",
            "type": "string"
          }
        },
        "required": [
          "law_name",
          "sections"
        ],
        "title": "AdminLawIngestRequest",
        "type": "object"
      },
      "AdminLawSummaryItem": {
        "description": "Aggregated law corpus summary (no user content) (A7).",
        "properties": {
          "law_name": {
            "title": "Law Name",
            "type": "string"
          },
          "section_count": {
            "title": "Section Count",
            "type": "integer"
          },
          "source_url": {
            "title": "Source Url",
            "type": "string"
          }
        },
        "required": [
          "law_name",
          "section_count",
          "source_url"
        ],
        "title": "AdminLawSummaryItem",
        "type": "object"
      },
      "AdminLawyerDecisionRequest": {
        "properties": {
          "decision": {
            "enum": [
              "approve",
              "reject",
              "revoke"
            ],
            "title": "Decision",
            "type": "string"
          },
          "reason": {
            "default": "",
            "maxLength": 500,
            "title": "Reason",
            "type": "string"
          }
        },
        "required": [
          "decision"
        ],
        "title": "AdminLawyerDecisionRequest",
        "type": "object"
      },
      "AdminLlmLogItem": {
        "description": "Metadata-only LLM call log entry (A5, A8).",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "estimated_cost": {
            "title": "Estimated Cost",
            "type": "number"
          },
          "feature": {
            "title": "Feature",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "latency_ms": {
            "title": "Latency Ms",
            "type": "number"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "provider": {
            "title": "Provider",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "tokens_in": {
            "title": "Tokens In",
            "type": "integer"
          },
          "tokens_out": {
            "title": "Tokens Out",
            "type": "integer"
          },
          "user_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "User Id"
          }
        },
        "required": [
          "id",
          "feature",
          "provider",
          "model",
          "tokens_in",
          "tokens_out",
          "latency_ms",
          "status",
          "estimated_cost",
          "created_at"
        ],
        "title": "AdminLlmLogItem",
        "type": "object"
      },
      "AdminLlmLogListResponse": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminLlmLogItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminLlmLogListResponse",
        "type": "object"
      },
      "AdminLoginRequest": {
        "description": "Initial password-based login request for admins.",
        "properties": {
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "password": {
            "maxLength": 128,
            "minLength": 1,
            "title": "Password",
            "type": "string"
          }
        },
        "required": [
          "email",
          "password"
        ],
        "title": "AdminLoginRequest",
        "type": "object"
      },
      "AdminLogoutResponse": {
        "description": "Logout acknowledgement after revoking the admin token.",
        "properties": {
          "status": {
            "const": "logged_out",
            "default": "logged_out",
            "title": "Status",
            "type": "string"
          }
        },
        "title": "AdminLogoutResponse",
        "type": "object"
      },
      "AdminMetricsResponse": {
        "description": "Aggregated operational and cost metrics with zero user content (A1).",
        "properties": {
          "documents_processed_per_day": {
            "items": {
              "$ref": "#/components/schemas/DailyCountPoint"
            },
            "title": "Documents Processed Per Day",
            "type": "array"
          },
          "failed_jobs_total": {
            "title": "Failed Jobs Total",
            "type": "integer"
          },
          "llm_calls_total": {
            "title": "Llm Calls Total",
            "type": "integer"
          },
          "llm_estimated_cost_total": {
            "title": "Llm Estimated Cost Total",
            "type": "number"
          },
          "llm_per_day": {
            "items": {
              "$ref": "#/components/schemas/DailyLlmPoint"
            },
            "title": "Llm Per Day",
            "type": "array"
          },
          "llm_tokens_in_total": {
            "title": "Llm Tokens In Total",
            "type": "integer"
          },
          "llm_tokens_out_total": {
            "title": "Llm Tokens Out Total",
            "type": "integer"
          },
          "median_processing_seconds": {
            "anyOf": [
              {
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "title": "Median Processing Seconds"
          },
          "new_users_per_day": {
            "items": {
              "$ref": "#/components/schemas/DailyCountPoint"
            },
            "title": "New Users Per Day",
            "type": "array"
          },
          "p95_processing_seconds": {
            "anyOf": [
              {
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "title": "P95 Processing Seconds"
          },
          "questions_per_day": {
            "items": {
              "$ref": "#/components/schemas/DailyCountPoint"
            },
            "title": "Questions Per Day",
            "type": "array"
          },
          "queue_depth": {
            "title": "Queue Depth",
            "type": "integer"
          },
          "users_by_role": {
            "additionalProperties": {
              "type": "integer"
            },
            "title": "Users By Role",
            "type": "object"
          },
          "users_by_status": {
            "additionalProperties": {
              "type": "integer"
            },
            "title": "Users By Status",
            "type": "object"
          }
        },
        "required": [
          "users_by_role",
          "users_by_status",
          "new_users_per_day",
          "documents_processed_per_day",
          "questions_per_day",
          "failed_jobs_total",
          "queue_depth",
          "llm_calls_total",
          "llm_tokens_in_total",
          "llm_tokens_out_total",
          "llm_estimated_cost_total",
          "llm_per_day"
        ],
        "title": "AdminMetricsResponse",
        "type": "object"
      },
      "AdminPendingLawyerItem": {
        "description": "Pending lawyer verification queue record (A3).",
        "properties": {
          "courts": {
            "items": {
              "type": "string"
            },
            "title": "Courts",
            "type": "array"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "email": {
            "title": "Email",
            "type": "string"
          },
          "enrolment_no": {
            "title": "Enrolment No",
            "type": "string"
          },
          "full_name": {
            "title": "Full Name",
            "type": "string"
          },
          "languages": {
            "items": {
              "type": "string"
            },
            "title": "Languages",
            "type": "array"
          },
          "practice_areas": {
            "items": {
              "type": "string"
            },
            "title": "Practice Areas",
            "type": "array"
          },
          "rejection_reason": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Rejection Reason"
          },
          "state_bar_council": {
            "title": "State Bar Council",
            "type": "string"
          },
          "user_id": {
            "title": "User Id",
            "type": "string"
          },
          "verification_status": {
            "title": "Verification Status",
            "type": "string"
          }
        },
        "required": [
          "user_id",
          "email",
          "full_name",
          "enrolment_no",
          "state_bar_council",
          "practice_areas",
          "courts",
          "languages",
          "verification_status",
          "created_at"
        ],
        "title": "AdminPendingLawyerItem",
        "type": "object"
      },
      "AdminPendingLawyerListResponse": {
        "description": "Paginated list of lawyers awaiting verification.",
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminPendingLawyerItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminPendingLawyerListResponse",
        "type": "object"
      },
      "AdminPreAuthResponse": {
        "description": "Short-lived pre-auth token returned after verifying an admin's password.",
        "properties": {
          "expires_in": {
            "title": "Expires In",
            "type": "integer"
          },
          "must_change_password": {
            "title": "Must Change Password",
            "type": "boolean"
          },
          "pre_auth_token": {
            "title": "Pre Auth Token",
            "type": "string"
          },
          "token_type": {
            "const": "bearer",
            "default": "bearer",
            "title": "Token Type",
            "type": "string"
          },
          "totp_enabled": {
            "title": "Totp Enabled",
            "type": "boolean"
          }
        },
        "required": [
          "pre_auth_token",
          "expires_in",
          "must_change_password",
          "totp_enabled"
        ],
        "title": "AdminPreAuthResponse",
        "type": "object"
      },
      "AdminReasonRequest": {
        "properties": {
          "reason": {
            "default": "",
            "maxLength": 255,
            "title": "Reason",
            "type": "string"
          }
        },
        "title": "AdminReasonRequest",
        "type": "object"
      },
      "AdminRequestLogItem": {
        "description": "Metadata-only request log entry (A5).",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "latency_ms": {
            "title": "Latency Ms",
            "type": "number"
          },
          "method": {
            "title": "Method",
            "type": "string"
          },
          "path_template": {
            "title": "Path Template",
            "type": "string"
          },
          "request_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Request Id"
          },
          "status": {
            "title": "Status",
            "type": "integer"
          },
          "user_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "User Id"
          }
        },
        "required": [
          "id",
          "method",
          "path_template",
          "status",
          "latency_ms",
          "created_at"
        ],
        "title": "AdminRequestLogItem",
        "type": "object"
      },
      "AdminRequestLogListResponse": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminRequestLogItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminRequestLogListResponse",
        "type": "object"
      },
      "AdminSecurityEventItem": {
        "description": "Security event metadata entry (A6).",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "ip": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Ip"
          },
          "kind": {
            "title": "Kind",
            "type": "string"
          },
          "user_agent": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "User Agent"
          },
          "user_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "User Id"
          }
        },
        "required": [
          "id",
          "kind",
          "created_at"
        ],
        "title": "AdminSecurityEventItem",
        "type": "object"
      },
      "AdminSecurityEventListResponse": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminSecurityEventItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminSecurityEventListResponse",
        "type": "object"
      },
      "AdminSettingsUpdateRequest": {
        "properties": {
          "log_retention_days": {
            "anyOf": [
              {
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "Log Retention Days"
          },
          "maintenance_mode": {
            "anyOf": [
              {
                "type": "object"
              },
              {
                "type": "null"
              }
            ],
            "title": "Maintenance Mode"
          }
        },
        "title": "AdminSettingsUpdateRequest",
        "type": "object"
      },
      "AdminSiteSettingItem": {
        "description": "Runtime site setting row (A9, A12).",
        "properties": {
          "key": {
            "title": "Key",
            "type": "string"
          },
          "updated_at": {
            "format": "date-time",
            "title": "Updated At",
            "type": "string"
          },
          "updated_by": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Updated By"
          },
          "value_json": {
            "title": "Value Json",
            "type": "object"
          }
        },
        "required": [
          "key",
          "value_json",
          "updated_at"
        ],
        "title": "AdminSiteSettingItem",
        "type": "object"
      },
      "AdminTokenResponse": {
        "description": "30-minute admin access token with no refresh token and optional one-time recovery codes.",
        "properties": {
          "access_token": {
            "title": "Access Token",
            "type": "string"
          },
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "expires_in": {
            "title": "Expires In",
            "type": "integer"
          },
          "recovery_codes": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Recovery Codes"
          },
          "role": {
            "const": "admin",
            "default": "admin",
            "title": "Role",
            "type": "string"
          },
          "token_type": {
            "const": "bearer",
            "default": "bearer",
            "title": "Token Type",
            "type": "string"
          }
        },
        "required": [
          "access_token",
          "expires_in",
          "email"
        ],
        "title": "AdminTokenResponse",
        "type": "object"
      },
      "AdminTotpSetupResponse": {
        "description": "Provisioning URI and base64 PNG QR image for authenticator setup.",
        "properties": {
          "provisioning_uri": {
            "title": "Provisioning Uri",
            "type": "string"
          },
          "qr_code_data_url": {
            "title": "Qr Code Data Url",
            "type": "string"
          }
        },
        "required": [
          "provisioning_uri",
          "qr_code_data_url"
        ],
        "title": "AdminTotpSetupResponse",
        "type": "object"
      },
      "AdminTotpVerifyRequest": {
        "description": "6-digit TOTP code or single-use recovery code to finish admin login.",
        "properties": {
          "code": {
            "anyOf": [
              {
                "maxLength": 12,
                "minLength": 6,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Code"
          },
          "recovery_code": {
            "anyOf": [
              {
                "maxLength": 32,
                "minLength": 6,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Recovery Code"
          }
        },
        "title": "AdminTotpVerifyRequest",
        "type": "object"
      },
      "AdminUserDetail": {
        "description": "Detailed user metadata with activity counts only (no document/chat content) (A2).",
        "properties": {
          "chat_count": {
            "title": "Chat Count",
            "type": "integer"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "document_count": {
            "title": "Document Count",
            "type": "integer"
          },
          "email": {
            "title": "Email",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "last_login_at": {
            "anyOf": [
              {
                "format": "date-time",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Last Login At"
          },
          "must_change_password": {
            "title": "Must Change Password",
            "type": "boolean"
          },
          "role": {
            "title": "Role",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "totp_enabled": {
            "title": "Totp Enabled",
            "type": "boolean"
          },
          "verification_status": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verification Status"
          }
        },
        "required": [
          "id",
          "email",
          "role",
          "status",
          "created_at",
          "document_count",
          "chat_count",
          "must_change_password",
          "totp_enabled"
        ],
        "title": "AdminUserDetail",
        "type": "object"
      },
      "AdminUserItem": {
        "description": "Summary user record for paginated admin tables (A2).",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "email": {
            "title": "Email",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "last_login_at": {
            "anyOf": [
              {
                "format": "date-time",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Last Login At"
          },
          "role": {
            "title": "Role",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "verification_status": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verification Status"
          }
        },
        "required": [
          "id",
          "email",
          "role",
          "status",
          "created_at"
        ],
        "title": "AdminUserItem",
        "type": "object"
      },
      "AdminUserListResponse": {
        "description": "Paginated list of users.",
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/AdminUserItem"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "AdminUserListResponse",
        "type": "object"
      },
      "AdminUserRoleUpdateRequest": {
        "properties": {
          "reason": {
            "default": "",
            "maxLength": 255,
            "title": "Reason",
            "type": "string"
          },
          "role": {
            "enum": [
              "citizen",
              "lawyer",
              "admin"
            ],
            "title": "Role",
            "type": "string"
          }
        },
        "required": [
          "role"
        ],
        "title": "AdminUserRoleUpdateRequest",
        "type": "object"
      },
      "AnalysisResponse": {
        "description": "API response for GET /api/v1/documents/{id}/analysis?lang=.",
        "properties": {
          "clauses": {
            "items": {
              "$ref": "#/components/schemas/ClauseResponse"
            },
            "title": "Clauses",
            "type": "array"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "fields": {
            "$ref": "#/components/schemas/StructuredFields"
          },
          "fields_status": {
            "default": "ok",
            "enum": [
              "ok",
              "partial"
            ],
            "title": "Fields Status",
            "type": "string"
          },
          "green_clause_count": {
            "default": 0,
            "title": "Green Clause Count",
            "type": "integer"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "red_clause_count": {
            "default": 0,
            "title": "Red Clause Count",
            "type": "integer"
          },
          "risks_status": {
            "default": "ok",
            "enum": [
              "ok",
              "partial"
            ],
            "title": "Risks Status",
            "type": "string"
          },
          "summary": {
            "$ref": "#/components/schemas/DocumentSummary"
          },
          "summary_status": {
            "default": "ok",
            "enum": [
              "ok",
              "partial"
            ],
            "title": "Summary Status",
            "type": "string"
          },
          "yellow_clause_count": {
            "default": 0,
            "title": "Yellow Clause Count",
            "type": "integer"
          }
        },
        "required": [
          "document_id",
          "language",
          "model",
          "created_at",
          "summary",
          "fields",
          "disclaimer"
        ],
        "title": "AnalysisResponse",
        "type": "object"
      },
      "AuthResponse": {
        "description": "Authentication response including the user profile.",
        "properties": {
          "access_token": {
            "title": "Access Token",
            "type": "string"
          },
          "expires_in": {
            "title": "Expires In",
            "type": "integer"
          },
          "refresh_token": {
            "title": "Refresh Token",
            "type": "string"
          },
          "token_type": {
            "const": "bearer",
            "default": "bearer",
            "title": "Token Type",
            "type": "string"
          },
          "user": {
            "$ref": "#/components/schemas/UserResponse"
          }
        },
        "required": [
          "access_token",
          "refresh_token",
          "expires_in",
          "user"
        ],
        "title": "AuthResponse",
        "type": "object"
      },
      "Body_upload_case_document_api_v1_lawyer_cases__case_id__documents_post": {
        "properties": {
          "doc_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Doc Type"
          },
          "file": {
            "format": "binary",
            "title": "File",
            "type": "string"
          },
          "language": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Language"
          },
          "title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "required": [
          "file"
        ],
        "title": "Body_upload_case_document_api_v1_lawyer_cases__case_id__documents_post",
        "type": "object"
      },
      "Body_upload_document_api_v1_documents_post": {
        "properties": {
          "case_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Id"
          },
          "doc_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Doc Type"
          },
          "file": {
            "format": "binary",
            "title": "File",
            "type": "string"
          },
          "language": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Language"
          },
          "title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "required": [
          "file"
        ],
        "title": "Body_upload_document_api_v1_documents_post",
        "type": "object"
      },
      "BriefAuthorityItem": {
        "description": "Saved authority item included in the case brief.",
        "properties": {
          "authority_id": {
            "title": "Authority Id",
            "type": "string"
          },
          "law_name": {
            "title": "Law Name",
            "type": "string"
          },
          "note": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Note"
          },
          "section": {
            "title": "Section",
            "type": "string"
          },
          "source_url": {
            "title": "Source Url",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          }
        },
        "required": [
          "authority_id",
          "law_name",
          "section",
          "source_url",
          "sources"
        ],
        "title": "BriefAuthorityItem",
        "type": "object"
      },
      "BriefEvidenceItem": {
        "description": "Evidence/witness checklist item included in the case brief.",
        "properties": {
          "evidence_id": {
            "title": "Evidence Id",
            "type": "string"
          },
          "kind": {
            "title": "Kind",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "evidence_id",
          "kind",
          "title",
          "status",
          "sources"
        ],
        "title": "BriefEvidenceItem",
        "type": "object"
      },
      "BriefNoteItem": {
        "description": "Recent lawyer note included in the case brief.",
        "properties": {
          "body": {
            "title": "Body",
            "type": "string"
          },
          "clause_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause Id"
          },
          "created_at": {
            "title": "Created At",
            "type": "string"
          },
          "note_id": {
            "title": "Note Id",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          }
        },
        "required": [
          "note_id",
          "body",
          "created_at",
          "sources"
        ],
        "title": "BriefNoteItem",
        "type": "object"
      },
      "BriefSource": {
        "description": "Source pointer attached to every statement in a case brief (L4).",
        "properties": {
          "clause_no": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause No"
          },
          "document_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Id"
          },
          "document_title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Title"
          },
          "page_no": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Page No"
          },
          "ref_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Ref Id"
          },
          "source_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Id"
          },
          "source_kind": {
            "default": "clause",
            "enum": [
              "clause",
              "analysis",
              "deadline",
              "hearing",
              "note",
              "task",
              "evidence",
              "authority",
              "case"
            ],
            "title": "Source Kind",
            "type": "string"
          }
        },
        "title": "BriefSource",
        "type": "object"
      },
      "BriefTaskItem": {
        "description": "Open task included in the case brief.",
        "properties": {
          "due_date": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Due Date"
          },
          "priority": {
            "title": "Priority",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          },
          "task_id": {
            "title": "Task Id",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "task_id",
          "title",
          "priority",
          "sources"
        ],
        "title": "BriefTaskItem",
        "type": "object"
      },
      "CaseAuthorityCreateRequest": {
        "properties": {
          "law_chunk_id": {
            "maxLength": 36,
            "minLength": 1,
            "title": "Law Chunk Id",
            "type": "string"
          },
          "note": {
            "anyOf": [
              {
                "maxLength": 2000,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Note"
          }
        },
        "required": [
          "law_chunk_id"
        ],
        "title": "CaseAuthorityCreateRequest",
        "type": "object"
      },
      "CaseAuthorityResponse": {
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "law_chunk_id": {
            "title": "Law Chunk Id",
            "type": "string"
          },
          "law_name": {
            "title": "Law Name",
            "type": "string"
          },
          "note": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Note"
          },
          "section": {
            "title": "Section",
            "type": "string"
          },
          "source_url": {
            "title": "Source Url",
            "type": "string"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "id",
          "case_id",
          "law_chunk_id",
          "law_name",
          "section",
          "text",
          "source_url"
        ],
        "title": "CaseAuthorityResponse",
        "type": "object"
      },
      "CaseBriefData": {
        "description": "Validated JSON structure stored in case_briefs.brief_json (L4).",
        "properties": {
          "authorities": {
            "items": {
              "$ref": "#/components/schemas/BriefAuthorityItem"
            },
            "title": "Authorities",
            "type": "array"
          },
          "chronology": {
            "items": {
              "$ref": "#/components/schemas/ChronologyItem"
            },
            "title": "Chronology",
            "type": "array"
          },
          "claims_and_amounts": {
            "items": {
              "$ref": "#/components/schemas/SourcedStatement"
            },
            "title": "Claims And Amounts",
            "type": "array"
          },
          "disclaimer": {
            "default": "AI-assisted summary. Verify against the original documents before relying on it.",
            "title": "Disclaimer",
            "type": "string"
          },
          "evidence": {
            "items": {
              "$ref": "#/components/schemas/BriefEvidenceItem"
            },
            "title": "Evidence",
            "type": "array"
          },
          "header": {
            "$ref": "#/components/schemas/CaseBriefHeader"
          },
          "key_facts": {
            "items": {
              "$ref": "#/components/schemas/SourcedStatement"
            },
            "title": "Key Facts",
            "type": "array"
          },
          "latest_notes": {
            "items": {
              "$ref": "#/components/schemas/BriefNoteItem"
            },
            "title": "Latest Notes",
            "type": "array"
          },
          "open_tasks": {
            "items": {
              "$ref": "#/components/schemas/BriefTaskItem"
            },
            "title": "Open Tasks",
            "type": "array"
          },
          "risks_and_issues": {
            "items": {
              "$ref": "#/components/schemas/RiskIssueItem"
            },
            "title": "Risks And Issues",
            "type": "array"
          },
          "snapshot": {
            "items": {
              "$ref": "#/components/schemas/SourcedStatement"
            },
            "maxItems": 5,
            "title": "Snapshot",
            "type": "array"
          },
          "verify_points": {
            "items": {
              "$ref": "#/components/schemas/SourcedStatement"
            },
            "title": "Verify Points",
            "type": "array"
          }
        },
        "required": [
          "header"
        ],
        "title": "CaseBriefData",
        "type": "object"
      },
      "CaseBriefGenerateRequest": {
        "properties": {
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          }
        },
        "title": "CaseBriefGenerateRequest",
        "type": "object"
      },
      "CaseBriefHeader": {
        "description": "Header metadata shown at the top of the pre-trial brief.",
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "case_number": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Number"
          },
          "client_name": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Client Name"
          },
          "court": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Court"
          },
          "days_to_next_hearing": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Days To Next Hearing"
          },
          "next_hearing_date": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Next Hearing Date"
          },
          "opposite_party": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Opposite Party"
          },
          "stage": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "case_id",
          "title",
          "status"
        ],
        "title": "CaseBriefHeader",
        "type": "object"
      },
      "CaseBriefPatchRequest": {
        "description": "Editable sections on the latest stored brief (sets edited_by_user=True).",
        "properties": {
          "chronology": {
            "anyOf": [
              {
                "items": {
                  "$ref": "#/components/schemas/ChronologyItem"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Chronology"
          },
          "claims_and_amounts": {
            "anyOf": [
              {
                "items": {
                  "$ref": "#/components/schemas/SourcedStatement"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Claims And Amounts"
          },
          "key_facts": {
            "anyOf": [
              {
                "items": {
                  "$ref": "#/components/schemas/SourcedStatement"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Key Facts"
          },
          "risks_and_issues": {
            "anyOf": [
              {
                "items": {
                  "$ref": "#/components/schemas/RiskIssueItem"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Risks And Issues"
          },
          "snapshot": {
            "anyOf": [
              {
                "items": {
                  "$ref": "#/components/schemas/SourcedStatement"
                },
                "maxItems": 5,
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Snapshot"
          },
          "verify_points": {
            "anyOf": [
              {
                "items": {
                  "$ref": "#/components/schemas/SourcedStatement"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verify Points"
          }
        },
        "title": "CaseBriefPatchRequest",
        "type": "object"
      },
      "CaseBriefResponse": {
        "properties": {
          "brief": {
            "$ref": "#/components/schemas/CaseBriefData"
          },
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "edited_by_user": {
            "title": "Edited By User",
            "type": "boolean"
          },
          "generated_at": {
            "format": "date-time",
            "title": "Generated At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "is_stale": {
            "title": "Is Stale",
            "type": "boolean"
          },
          "version": {
            "title": "Version",
            "type": "integer"
          }
        },
        "required": [
          "id",
          "case_id",
          "version",
          "generated_at",
          "edited_by_user",
          "is_stale",
          "brief"
        ],
        "title": "CaseBriefResponse",
        "type": "object"
      },
      "CaseChatAnswerResponse": {
        "properties": {
          "answer": {
            "title": "Answer",
            "type": "string"
          },
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "chat_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Chat Id"
          },
          "citations": {
            "items": {
              "$ref": "#/components/schemas/CitationSource"
            },
            "title": "Citations",
            "type": "array"
          },
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "found": {
            "title": "Found",
            "type": "boolean"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "message_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Message Id"
          },
          "question_message_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Question Message Id"
          },
          "unverified_citations_dropped": {
            "default": false,
            "title": "Unverified Citations Dropped",
            "type": "boolean"
          },
          "weak_retrieval": {
            "default": false,
            "title": "Weak Retrieval",
            "type": "boolean"
          }
        },
        "required": [
          "case_id",
          "answer",
          "found",
          "language",
          "disclaimer"
        ],
        "title": "CaseChatAnswerResponse",
        "type": "object"
      },
      "CaseChatHistoryResponse": {
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "messages": {
            "items": {
              "$ref": "#/components/schemas/CaseChatMessageItem"
            },
            "title": "Messages",
            "type": "array"
          }
        },
        "required": [
          "case_id"
        ],
        "title": "CaseChatHistoryResponse",
        "type": "object"
      },
      "CaseChatMessageItem": {
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "language": {
            "title": "Language",
            "type": "string"
          },
          "role": {
            "enum": [
              "user",
              "assistant"
            ],
            "title": "Role",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/CitationSource"
            },
            "title": "Sources",
            "type": "array"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "id",
          "role",
          "text",
          "language",
          "created_at"
        ],
        "title": "CaseChatMessageItem",
        "type": "object"
      },
      "CaseChatRequest": {
        "properties": {
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          },
          "question": {
            "maxLength": 1000,
            "minLength": 2,
            "title": "Question",
            "type": "string"
          }
        },
        "required": [
          "question"
        ],
        "title": "CaseChatRequest",
        "type": "object"
      },
      "CaseCompareRequest": {
        "properties": {
          "document_a_id": {
            "minLength": 1,
            "title": "Document A Id",
            "type": "string"
          },
          "document_b_id": {
            "minLength": 1,
            "title": "Document B Id",
            "type": "string"
          },
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          }
        },
        "required": [
          "document_a_id",
          "document_b_id"
        ],
        "title": "CaseCompareRequest",
        "type": "object"
      },
      "CaseCreateRequest": {
        "properties": {
          "case_number": {
            "anyOf": [
              {
                "maxLength": 128,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Number"
          },
          "case_type": {
            "anyOf": [
              {
                "maxLength": 64,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Type"
          },
          "client_name": {
            "anyOf": [
              {
                "maxLength": 255,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Client Name"
          },
          "court": {
            "anyOf": [
              {
                "maxLength": 255,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Court"
          },
          "opposite_party": {
            "anyOf": [
              {
                "maxLength": 255,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Opposite Party"
          },
          "stage": {
            "anyOf": [
              {
                "maxLength": 64,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          },
          "status": {
            "default": "open",
            "enum": [
              "open",
              "closed",
              "archived"
            ],
            "title": "Status",
            "type": "string"
          },
          "tags": {
            "items": {
              "type": "string"
            },
            "title": "Tags",
            "type": "array"
          },
          "title": {
            "maxLength": 255,
            "minLength": 1,
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "title"
        ],
        "title": "CaseCreateRequest",
        "type": "object"
      },
      "CaseEvidenceCreateRequest": {
        "properties": {
          "kind": {
            "default": "exhibit",
            "enum": [
              "exhibit",
              "witness"
            ],
            "title": "Kind",
            "type": "string"
          },
          "status": {
            "default": "pending",
            "maxLength": 32,
            "title": "Status",
            "type": "string"
          },
          "title": {
            "maxLength": 255,
            "minLength": 1,
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "title"
        ],
        "title": "CaseEvidenceCreateRequest",
        "type": "object"
      },
      "CaseEvidenceResponse": {
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "kind": {
            "title": "Kind",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "case_id",
          "kind",
          "title",
          "status"
        ],
        "title": "CaseEvidenceResponse",
        "type": "object"
      },
      "CaseEvidenceUpdateRequest": {
        "properties": {
          "kind": {
            "anyOf": [
              {
                "enum": [
                  "exhibit",
                  "witness"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Kind"
          },
          "status": {
            "anyOf": [
              {
                "maxLength": 32,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Status"
          },
          "title": {
            "anyOf": [
              {
                "maxLength": 255,
                "minLength": 1,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "title": "CaseEvidenceUpdateRequest",
        "type": "object"
      },
      "CaseExportResponse": {
        "properties": {
          "authorities": {
            "items": {
              "$ref": "#/components/schemas/CaseAuthorityResponse"
            },
            "title": "Authorities",
            "type": "array"
          },
          "brief": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/CaseBriefResponse"
              },
              {
                "type": "null"
              }
            ]
          },
          "case": {
            "$ref": "#/components/schemas/CaseResponse"
          },
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "evidence": {
            "items": {
              "$ref": "#/components/schemas/CaseEvidenceResponse"
            },
            "title": "Evidence",
            "type": "array"
          },
          "exported_at": {
            "format": "date-time",
            "title": "Exported At",
            "type": "string"
          },
          "hearings": {
            "items": {
              "$ref": "#/components/schemas/HearingResponse"
            },
            "title": "Hearings",
            "type": "array"
          },
          "notes": {
            "items": {
              "$ref": "#/components/schemas/CaseNoteResponse"
            },
            "title": "Notes",
            "type": "array"
          },
          "tasks": {
            "items": {
              "$ref": "#/components/schemas/CaseTaskResponse"
            },
            "title": "Tasks",
            "type": "array"
          },
          "timeline": {
            "$ref": "#/components/schemas/LawyerTimelineResponse"
          }
        },
        "required": [
          "case",
          "timeline",
          "exported_at",
          "disclaimer"
        ],
        "title": "CaseExportResponse",
        "type": "object"
      },
      "CaseListResponse": {
        "properties": {
          "items": {
            "items": {
              "$ref": "#/components/schemas/CaseResponse"
            },
            "title": "Items",
            "type": "array"
          },
          "page": {
            "title": "Page",
            "type": "integer"
          },
          "page_size": {
            "title": "Page Size",
            "type": "integer"
          },
          "total": {
            "title": "Total",
            "type": "integer"
          }
        },
        "required": [
          "items",
          "total",
          "page",
          "page_size"
        ],
        "title": "CaseListResponse",
        "type": "object"
      },
      "CaseNoteCreateRequest": {
        "properties": {
          "body": {
            "maxLength": 10000,
            "minLength": 1,
            "title": "Body",
            "type": "string"
          },
          "clause_id": {
            "anyOf": [
              {
                "maxLength": 36,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause Id"
          }
        },
        "required": [
          "body"
        ],
        "title": "CaseNoteCreateRequest",
        "type": "object"
      },
      "CaseNoteResponse": {
        "properties": {
          "body": {
            "title": "Body",
            "type": "string"
          },
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "clause_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause Id"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "updated_at": {
            "format": "date-time",
            "title": "Updated At",
            "type": "string"
          }
        },
        "required": [
          "id",
          "case_id",
          "body",
          "created_at",
          "updated_at"
        ],
        "title": "CaseNoteResponse",
        "type": "object"
      },
      "CaseNoteUpdateRequest": {
        "properties": {
          "body": {
            "maxLength": 10000,
            "minLength": 1,
            "title": "Body",
            "type": "string"
          }
        },
        "required": [
          "body"
        ],
        "title": "CaseNoteUpdateRequest",
        "type": "object"
      },
      "CaseResponse": {
        "properties": {
          "case_number": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Number"
          },
          "case_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Type"
          },
          "client_name": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Client Name"
          },
          "court": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Court"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "document_count": {
            "default": 0,
            "title": "Document Count",
            "type": "integer"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "next_hearing_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Next Hearing Date"
          },
          "opposite_party": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Opposite Party"
          },
          "owner_id": {
            "title": "Owner Id",
            "type": "string"
          },
          "stage": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "tags": {
            "items": {
              "type": "string"
            },
            "title": "Tags",
            "type": "array"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "owner_id",
          "title",
          "status",
          "tags",
          "created_at"
        ],
        "title": "CaseResponse",
        "type": "object"
      },
      "CaseTaskCreateRequest": {
        "properties": {
          "due_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Due Date"
          },
          "priority": {
            "default": "medium",
            "enum": [
              "low",
              "medium",
              "high"
            ],
            "title": "Priority",
            "type": "string"
          },
          "title": {
            "maxLength": 255,
            "minLength": 1,
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "title"
        ],
        "title": "CaseTaskCreateRequest",
        "type": "object"
      },
      "CaseTaskResponse": {
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "done": {
            "title": "Done",
            "type": "boolean"
          },
          "due_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Due Date"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "priority": {
            "title": "Priority",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "case_id",
          "title",
          "priority",
          "done"
        ],
        "title": "CaseTaskResponse",
        "type": "object"
      },
      "CaseTaskUpdateRequest": {
        "properties": {
          "done": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Done"
          },
          "due_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Due Date"
          },
          "priority": {
            "anyOf": [
              {
                "enum": [
                  "low",
                  "medium",
                  "high"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Priority"
          },
          "title": {
            "anyOf": [
              {
                "maxLength": 255,
                "minLength": 1,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "title": "CaseTaskUpdateRequest",
        "type": "object"
      },
      "CaseTimelineResponse": {
        "description": "Response body for GET /api/v1/cases/{case_id}/timeline.",
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "document_count": {
            "title": "Document Count",
            "type": "integer"
          },
          "events": {
            "items": {
              "$ref": "#/components/schemas/TimelineEvent"
            },
            "title": "Events",
            "type": "array"
          },
          "undated_events": {
            "items": {
              "$ref": "#/components/schemas/TimelineEvent"
            },
            "title": "Undated Events",
            "type": "array"
          }
        },
        "required": [
          "case_id",
          "document_count"
        ],
        "title": "CaseTimelineResponse",
        "type": "object"
      },
      "CaseUpdateRequest": {
        "properties": {
          "case_number": {
            "anyOf": [
              {
                "maxLength": 128,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Number"
          },
          "case_type": {
            "anyOf": [
              {
                "maxLength": 64,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Type"
          },
          "client_name": {
            "anyOf": [
              {
                "maxLength": 255,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Client Name"
          },
          "court": {
            "anyOf": [
              {
                "maxLength": 255,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Court"
          },
          "opposite_party": {
            "anyOf": [
              {
                "maxLength": 255,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Opposite Party"
          },
          "stage": {
            "anyOf": [
              {
                "maxLength": 64,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          },
          "status": {
            "anyOf": [
              {
                "enum": [
                  "open",
                  "closed",
                  "archived"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Status"
          },
          "tags": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Tags"
          },
          "title": {
            "anyOf": [
              {
                "maxLength": 255,
                "minLength": 1,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "title": "CaseUpdateRequest",
        "type": "object"
      },
      "ChatAnswerResponse": {
        "description": "Cited chat answer returned and saved to history.",
        "properties": {
          "answer": {
            "title": "Answer",
            "type": "string"
          },
          "chat_id": {
            "title": "Chat Id",
            "type": "string"
          },
          "citations": {
            "items": {
              "$ref": "#/components/schemas/CitationSource"
            },
            "title": "Citations",
            "type": "array"
          },
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "found": {
            "title": "Found",
            "type": "boolean"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "message_id": {
            "title": "Message Id",
            "type": "string"
          },
          "question_message_id": {
            "title": "Question Message Id",
            "type": "string"
          },
          "unverified_citations_dropped": {
            "default": false,
            "title": "Unverified Citations Dropped",
            "type": "boolean"
          },
          "weak_retrieval": {
            "default": false,
            "title": "Weak Retrieval",
            "type": "boolean"
          }
        },
        "required": [
          "chat_id",
          "message_id",
          "question_message_id",
          "answer",
          "found",
          "language",
          "disclaimer"
        ],
        "title": "ChatAnswerResponse",
        "type": "object"
      },
      "ChatHistoryResponse": {
        "description": "Saved conversation history for one document.",
        "properties": {
          "chat_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Chat Id"
          },
          "created_at": {
            "anyOf": [
              {
                "format": "date-time",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Created At"
          },
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "messages": {
            "items": {
              "$ref": "#/components/schemas/ChatMessageResponse"
            },
            "title": "Messages",
            "type": "array"
          }
        },
        "required": [
          "document_id"
        ],
        "title": "ChatHistoryResponse",
        "type": "object"
      },
      "ChatMessageResponse": {
        "description": "Saved message row returned by GET /api/v1/documents/{document_id}/chat.",
        "properties": {
          "feedback": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Feedback"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "language": {
            "title": "Language",
            "type": "string"
          },
          "role": {
            "enum": [
              "user",
              "assistant"
            ],
            "title": "Role",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/CitationSource"
            },
            "title": "Sources",
            "type": "array"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "id",
          "role",
          "text",
          "language"
        ],
        "title": "ChatMessageResponse",
        "type": "object"
      },
      "ChatRequest": {
        "description": "Question submitted to POST /api/v1/documents/{document_id}/chat.",
        "properties": {
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          },
          "question": {
            "maxLength": 1000,
            "minLength": 2,
            "title": "Question",
            "type": "string"
          }
        },
        "required": [
          "question"
        ],
        "title": "ChatRequest",
        "type": "object"
      },
      "ChronologyItem": {
        "description": "Dated chronology entry in a case brief.",
        "properties": {
          "date": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Date"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          },
          "text": {
            "minLength": 1,
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "text",
          "sources"
        ],
        "title": "ChronologyItem",
        "type": "object"
      },
      "CitationSource": {
        "description": "Verified source passage cited by a chat answer.",
        "properties": {
          "clause_no": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause No"
          },
          "document_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Id"
          },
          "document_title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Title"
          },
          "excerpt": {
            "title": "Excerpt",
            "type": "string"
          },
          "kind": {
            "enum": [
              "document_clause",
              "law_chunk"
            ],
            "title": "Kind",
            "type": "string"
          },
          "law_name": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Law Name"
          },
          "page_no": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Page No"
          },
          "score": {
            "default": 0.0,
            "title": "Score",
            "type": "number"
          },
          "section": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Section"
          },
          "source_id": {
            "title": "Source Id",
            "type": "string"
          },
          "source_url": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Source Url"
          }
        },
        "required": [
          "source_id",
          "kind",
          "excerpt"
        ],
        "title": "CitationSource",
        "type": "object"
      },
      "ClauseResponse": {
        "description": "API response item for GET /api/v1/documents/{id}/clauses.",
        "properties": {
          "clause_no": {
            "title": "Clause No",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "page_no": {
            "title": "Page No",
            "type": "integer"
          },
          "risk_level": {
            "anyOf": [
              {
                "enum": [
                  "green",
                  "yellow",
                  "red"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Risk Level"
          },
          "risk_reason": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Risk Reason"
          },
          "summary": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Summary"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "id",
          "page_no",
          "clause_no",
          "text"
        ],
        "title": "ClauseResponse",
        "type": "object"
      },
      "CompareRequest": {
        "description": "Request body for POST /api/v1/compare.",
        "properties": {
          "document_a_id": {
            "minLength": 1,
            "title": "Document A Id",
            "type": "string"
          },
          "document_b_id": {
            "minLength": 1,
            "title": "Document B Id",
            "type": "string"
          },
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          }
        },
        "required": [
          "document_a_id",
          "document_b_id"
        ],
        "title": "CompareRequest",
        "type": "object"
      },
      "CompareResponse": {
        "description": "Response body for POST /api/v1/compare.",
        "properties": {
          "added_count": {
            "default": 0,
            "title": "Added Count",
            "type": "integer"
          },
          "changed_count": {
            "default": 0,
            "title": "Changed Count",
            "type": "integer"
          },
          "changes": {
            "items": {
              "$ref": "#/components/schemas/ComparedClause"
            },
            "title": "Changes",
            "type": "array"
          },
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "document_a_id": {
            "title": "Document A Id",
            "type": "string"
          },
          "document_a_title": {
            "title": "Document A Title",
            "type": "string"
          },
          "document_b_id": {
            "title": "Document B Id",
            "type": "string"
          },
          "document_b_title": {
            "title": "Document B Title",
            "type": "string"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "removed_count": {
            "default": 0,
            "title": "Removed Count",
            "type": "integer"
          }
        },
        "required": [
          "document_a_id",
          "document_a_title",
          "document_b_id",
          "document_b_title",
          "language",
          "model",
          "disclaimer"
        ],
        "title": "CompareResponse",
        "type": "object"
      },
      "ComparedClause": {
        "description": "Single added, removed, or changed clause between two document versions.",
        "properties": {
          "change_type": {
            "enum": [
              "added",
              "removed",
              "changed"
            ],
            "title": "Change Type",
            "type": "string"
          },
          "clause_no_a": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause No A"
          },
          "clause_no_b": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clause No B"
          },
          "risk_level": {
            "anyOf": [
              {
                "enum": [
                  "green",
                  "yellow",
                  "red"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Risk Level"
          },
          "summary": {
            "title": "Summary",
            "type": "string"
          },
          "text_a": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Text A"
          },
          "text_b": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Text B"
          }
        },
        "required": [
          "change_type",
          "summary"
        ],
        "title": "ComparedClause",
        "type": "object"
      },
      "DailyCountPoint": {
        "description": "Single day bucket for aggregate time-series charts.",
        "properties": {
          "count": {
            "title": "Count",
            "type": "integer"
          },
          "day": {
            "title": "Day",
            "type": "string"
          }
        },
        "required": [
          "day",
          "count"
        ],
        "title": "DailyCountPoint",
        "type": "object"
      },
      "DailyLlmPoint": {
        "description": "Single day bucket for LLM calls, tokens, and estimated cost.",
        "properties": {
          "calls": {
            "title": "Calls",
            "type": "integer"
          },
          "day": {
            "title": "Day",
            "type": "string"
          },
          "estimated_cost": {
            "title": "Estimated Cost",
            "type": "number"
          },
          "tokens_in": {
            "title": "Tokens In",
            "type": "integer"
          },
          "tokens_out": {
            "title": "Tokens Out",
            "type": "integer"
          }
        },
        "required": [
          "day",
          "calls",
          "tokens_in",
          "tokens_out",
          "estimated_cost"
        ],
        "title": "DailyLlmPoint",
        "type": "object"
      },
      "DeadlineResponse": {
        "description": "Deadline item returned by GET/PATCH /api/v1/deadlines.",
        "properties": {
          "base_text": {
            "title": "Base Text",
            "type": "string"
          },
          "confirmed": {
            "title": "Confirmed",
            "type": "boolean"
          },
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "document_title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Title"
          },
          "due_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Due Date"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "needs_base_date": {
            "default": false,
            "title": "Needs Base Date",
            "type": "boolean"
          },
          "relative_days": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Relative Days"
          },
          "reminder_sent": {
            "title": "Reminder Sent",
            "type": "boolean"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "document_id",
          "title",
          "base_text",
          "confirmed",
          "reminder_sent"
        ],
        "title": "DeadlineResponse",
        "type": "object"
      },
      "DeadlineUpdateRequest": {
        "description": "Editable fields to confirm, update, or resolve a relative deadline.",
        "properties": {
          "base_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Base Date"
          },
          "clear_due_date": {
            "default": false,
            "title": "Clear Due Date",
            "type": "boolean"
          },
          "confirmed": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Confirmed"
          },
          "due_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Due Date"
          },
          "title": {
            "anyOf": [
              {
                "maxLength": 255,
                "minLength": 1,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "title": "DeadlineUpdateRequest",
        "type": "object"
      },
      "DocumentDetailResponse": {
        "description": "Full document metadata including a short-lived signed file URL.",
        "properties": {
          "case_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Id"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "doc_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Doc Type"
          },
          "download_url": {
            "title": "Download Url",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "language": {
            "title": "Language",
            "type": "string"
          },
          "latest_job": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/JobSummary"
              },
              {
                "type": "null"
              }
            ]
          },
          "ocr_confidence": {
            "anyOf": [
              {
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "title": "Ocr Confidence"
          },
          "ocr_warning": {
            "default": false,
            "title": "Ocr Warning",
            "type": "boolean"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "title",
          "language",
          "status",
          "created_at",
          "download_url"
        ],
        "title": "DocumentDetailResponse",
        "type": "object"
      },
      "DocumentListItem": {
        "description": "Document summary item returned by GET /api/v1/documents.",
        "properties": {
          "case_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Id"
          },
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "doc_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Doc Type"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "language": {
            "title": "Language",
            "type": "string"
          },
          "latest_job": {
            "anyOf": [
              {
                "$ref": "#/components/schemas/JobSummary"
              },
              {
                "type": "null"
              }
            ]
          },
          "ocr_confidence": {
            "anyOf": [
              {
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "title": "Ocr Confidence"
          },
          "ocr_warning": {
            "default": false,
            "title": "Ocr Warning",
            "type": "boolean"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "title",
          "language",
          "status",
          "created_at"
        ],
        "title": "DocumentListItem",
        "type": "object"
      },
      "DocumentSummary": {
        "description": "Plain-language summary schema validated against LLM output (FR6).",
        "properties": {
          "amounts": {
            "items": {
              "type": "string"
            },
            "title": "Amounts",
            "type": "array"
          },
          "confidence_note": {
            "default": "",
            "title": "Confidence Note",
            "type": "string"
          },
          "dates": {
            "items": {
              "type": "string"
            },
            "title": "Dates",
            "type": "array"
          },
          "disclaimer": {
            "default": "This is information, not legal advice.",
            "title": "Disclaimer",
            "type": "string"
          },
          "obligations": {
            "items": {
              "type": "string"
            },
            "title": "Obligations",
            "type": "array"
          },
          "overview": {
            "default": "",
            "title": "Overview",
            "type": "string"
          },
          "parties": {
            "items": {
              "type": "string"
            },
            "title": "Parties",
            "type": "array"
          },
          "penalties": {
            "items": {
              "type": "string"
            },
            "title": "Penalties",
            "type": "array"
          },
          "purpose": {
            "default": "",
            "title": "Purpose",
            "type": "string"
          },
          "rights": {
            "items": {
              "type": "string"
            },
            "title": "Rights",
            "type": "array"
          }
        },
        "title": "DocumentSummary",
        "type": "object"
      },
      "DocumentUpdateRequest": {
        "description": "User corrections allowed on document metadata (FR5 language override).",
        "properties": {
          "doc_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Doc Type"
          },
          "language": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te",
                  "hi",
                  "sa"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Language"
          },
          "title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Title"
          }
        },
        "title": "DocumentUpdateRequest",
        "type": "object"
      },
      "DocumentUploadResponse": {
        "description": "HTTP 202 response returned after uploading a document.",
        "properties": {
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "job_id": {
            "title": "Job Id",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "document_id",
          "job_id",
          "title",
          "status"
        ],
        "title": "DocumentUploadResponse",
        "type": "object"
      },
      "DraftQuestion": {
        "description": "Guided prompt question shown for a draft template.",
        "properties": {
          "key": {
            "title": "Key",
            "type": "string"
          },
          "label": {
            "title": "Label",
            "type": "string"
          },
          "required": {
            "default": true,
            "title": "Required",
            "type": "boolean"
          }
        },
        "required": [
          "key",
          "label"
        ],
        "title": "DraftQuestion",
        "type": "object"
      },
      "DraftRequest": {
        "description": "Input payload for POST /api/v1/drafts.",
        "properties": {
          "answers": {
            "additionalProperties": {
              "type": "string"
            },
            "title": "Answers",
            "type": "object"
          },
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          },
          "template": {
            "enum": [
              "reply_to_notice",
              "rti_application",
              "complaint_letter"
            ],
            "title": "Template",
            "type": "string"
          }
        },
        "required": [
          "template"
        ],
        "title": "DraftRequest",
        "type": "object"
      },
      "DraftResponse": {
        "description": "Editable generated draft with mandatory disclaimer.",
        "properties": {
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "draft_text": {
            "title": "Draft Text",
            "type": "string"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "needs_lawyer_review": {
            "default": true,
            "title": "Needs Lawyer Review",
            "type": "boolean"
          },
          "template": {
            "enum": [
              "reply_to_notice",
              "rti_application",
              "complaint_letter"
            ],
            "title": "Template",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "template",
          "language",
          "title",
          "draft_text",
          "disclaimer",
          "model"
        ],
        "title": "DraftResponse",
        "type": "object"
      },
      "DraftTemplateInfo": {
        "description": "Metadata and guided questions for one draft template.",
        "properties": {
          "description": {
            "title": "Description",
            "type": "string"
          },
          "id": {
            "enum": [
              "reply_to_notice",
              "rti_application",
              "complaint_letter"
            ],
            "title": "Id",
            "type": "string"
          },
          "questions": {
            "items": {
              "$ref": "#/components/schemas/DraftQuestion"
            },
            "title": "Questions",
            "type": "array"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "id",
          "title",
          "description",
          "questions"
        ],
        "title": "DraftTemplateInfo",
        "type": "object"
      },
      "FeedbackRequest": {
        "description": "Thumbs up, thumbs down, or report submission for an assistant message.",
        "properties": {
          "rating": {
            "enum": [
              "up",
              "down",
              "report"
            ],
            "title": "Rating",
            "type": "string"
          },
          "reason": {
            "anyOf": [
              {
                "maxLength": 24,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Reason"
          }
        },
        "required": [
          "rating"
        ],
        "title": "FeedbackRequest",
        "type": "object"
      },
      "FeedbackResponse": {
        "description": "Confirmation returned by POST /api/v1/messages/{message_id}/feedback.",
        "properties": {
          "feedback": {
            "title": "Feedback",
            "type": "string"
          },
          "message_id": {
            "title": "Message Id",
            "type": "string"
          }
        },
        "required": [
          "message_id",
          "feedback"
        ],
        "title": "FeedbackResponse",
        "type": "object"
      },
      "ForgotPasswordRequest": {
        "description": "Payload to request a 6-digit password reset code via email.",
        "properties": {
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          }
        },
        "required": [
          "email"
        ],
        "title": "ForgotPasswordRequest",
        "type": "object"
      },
      "ForgotPasswordResponse": {
        "description": "Generic response returned regardless of whether the email exists.",
        "properties": {
          "message": {
            "title": "Message",
            "type": "string"
          }
        },
        "required": [
          "message"
        ],
        "title": "ForgotPasswordResponse",
        "type": "object"
      },
      "HTTPValidationError": {
        "properties": {
          "detail": {
            "items": {
              "$ref": "#/components/schemas/ValidationError"
            },
            "title": "Detail",
            "type": "array"
          }
        },
        "title": "HTTPValidationError",
        "type": "object"
      },
      "HealthResponse": {
        "description": "Response returned by GET /api/v1/health.",
        "properties": {
          "status": {
            "const": "ok",
            "title": "Status",
            "type": "string"
          },
          "time": {
            "format": "date-time",
            "title": "Time",
            "type": "string"
          },
          "version": {
            "title": "Version",
            "type": "string"
          }
        },
        "required": [
          "status",
          "version",
          "time"
        ],
        "title": "HealthResponse",
        "type": "object"
      },
      "HearingCreateRequest": {
        "properties": {
          "hearing_date": {
            "format": "date",
            "title": "Hearing Date",
            "type": "string"
          },
          "next_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Next Date"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          },
          "outcome": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Outcome"
          },
          "reminder_offsets_days": {
            "items": {
              "type": "integer"
            },
            "title": "Reminder Offsets Days",
            "type": "array"
          },
          "stage": {
            "anyOf": [
              {
                "maxLength": 128,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          }
        },
        "required": [
          "hearing_date"
        ],
        "title": "HearingCreateRequest",
        "type": "object"
      },
      "HearingResponse": {
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "case_title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Title"
          },
          "hearing_date": {
            "format": "date",
            "title": "Hearing Date",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "next_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Next Date"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          },
          "outcome": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Outcome"
          },
          "reminder_offsets_days": {
            "items": {
              "type": "integer"
            },
            "title": "Reminder Offsets Days",
            "type": "array"
          },
          "reminder_times": {
            "items": {
              "format": "date-time",
              "type": "string"
            },
            "title": "Reminder Times",
            "type": "array"
          },
          "stage": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          }
        },
        "required": [
          "id",
          "case_id",
          "hearing_date",
          "reminder_offsets_days",
          "reminder_times"
        ],
        "title": "HearingResponse",
        "type": "object"
      },
      "HearingUpdateRequest": {
        "properties": {
          "hearing_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Hearing Date"
          },
          "next_date": {
            "anyOf": [
              {
                "format": "date",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Next Date"
          },
          "notes": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Notes"
          },
          "outcome": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Outcome"
          },
          "reminder_offsets_days": {
            "anyOf": [
              {
                "items": {
                  "type": "integer"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Reminder Offsets Days"
          },
          "stage": {
            "anyOf": [
              {
                "maxLength": 128,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Stage"
          }
        },
        "title": "HearingUpdateRequest",
        "type": "object"
      },
      "JobSummary": {
        "description": "Status snapshot for a document processing job.",
        "properties": {
          "error": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Error"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "status": {
            "title": "Status",
            "type": "string"
          },
          "step": {
            "title": "Step",
            "type": "string"
          },
          "updated_at": {
            "format": "date-time",
            "title": "Updated At",
            "type": "string"
          }
        },
        "required": [
          "id",
          "step",
          "status",
          "updated_at"
        ],
        "title": "JobSummary",
        "type": "object"
      },
      "LawSearchResultItem": {
        "properties": {
          "law_chunk_id": {
            "title": "Law Chunk Id",
            "type": "string"
          },
          "law_name": {
            "title": "Law Name",
            "type": "string"
          },
          "score": {
            "title": "Score",
            "type": "number"
          },
          "section": {
            "title": "Section",
            "type": "string"
          },
          "source_url": {
            "title": "Source Url",
            "type": "string"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "law_chunk_id",
          "law_name",
          "section",
          "text",
          "source_url",
          "score"
        ],
        "title": "LawSearchResultItem",
        "type": "object"
      },
      "LawyerClauseItem": {
        "properties": {
          "clause_no": {
            "title": "Clause No",
            "type": "string"
          },
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "mode": {
            "enum": [
              "professional",
              "plain"
            ],
            "title": "Mode",
            "type": "string"
          },
          "page_no": {
            "title": "Page No",
            "type": "integer"
          },
          "risk_level": {
            "anyOf": [
              {
                "enum": [
                  "green",
                  "yellow",
                  "red"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Risk Level"
          },
          "risk_reason": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Risk Reason"
          },
          "section_references": {
            "items": {
              "type": "string"
            },
            "title": "Section References",
            "type": "array"
          },
          "summary": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Summary"
          },
          "text": {
            "title": "Text",
            "type": "string"
          },
          "wording": {
            "default": "",
            "title": "Wording",
            "type": "string"
          }
        },
        "required": [
          "id",
          "document_id",
          "page_no",
          "clause_no",
          "text",
          "mode"
        ],
        "title": "LawyerClauseItem",
        "type": "object"
      },
      "LawyerClausesResponse": {
        "properties": {
          "clauses": {
            "items": {
              "$ref": "#/components/schemas/LawyerClauseItem"
            },
            "title": "Clauses",
            "type": "array"
          },
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "document_title": {
            "title": "Document Title",
            "type": "string"
          },
          "mode": {
            "enum": [
              "professional",
              "plain"
            ],
            "title": "Mode",
            "type": "string"
          }
        },
        "required": [
          "document_id",
          "document_title",
          "mode"
        ],
        "title": "LawyerClausesResponse",
        "type": "object"
      },
      "LawyerDashboardResponse": {
        "properties": {
          "documents_processing": {
            "title": "Documents Processing",
            "type": "integer"
          },
          "hearings_this_week": {
            "title": "Hearings This Week",
            "type": "integer"
          },
          "open_cases": {
            "title": "Open Cases",
            "type": "integer"
          },
          "overdue_tasks": {
            "title": "Overdue Tasks",
            "type": "integer"
          }
        },
        "required": [
          "open_cases",
          "hearings_this_week",
          "overdue_tasks",
          "documents_processing"
        ],
        "title": "LawyerDashboardResponse",
        "type": "object"
      },
      "LawyerDraftRequest": {
        "properties": {
          "answers": {
            "additionalProperties": {
              "type": "string"
            },
            "title": "Answers",
            "type": "object"
          },
          "case_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Id"
          },
          "lang": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Lang"
          },
          "selected_clause_ids": {
            "items": {
              "type": "string"
            },
            "title": "Selected Clause Ids",
            "type": "array"
          },
          "selected_note_ids": {
            "items": {
              "type": "string"
            },
            "title": "Selected Note Ids",
            "type": "array"
          },
          "template": {
            "enum": [
              "reply_to_notice",
              "written_statement_outline",
              "affidavit_skeleton"
            ],
            "title": "Template",
            "type": "string"
          }
        },
        "required": [
          "template"
        ],
        "title": "LawyerDraftRequest",
        "type": "object"
      },
      "LawyerDraftResponse": {
        "properties": {
          "case_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Case Id"
          },
          "disclaimer": {
            "title": "Disclaimer",
            "type": "string"
          },
          "draft_text": {
            "title": "Draft Text",
            "type": "string"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "model": {
            "title": "Model",
            "type": "string"
          },
          "template": {
            "enum": [
              "reply_to_notice",
              "written_statement_outline",
              "affidavit_skeleton"
            ],
            "title": "Template",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          },
          "used_case_facts_count": {
            "default": 0,
            "title": "Used Case Facts Count",
            "type": "integer"
          }
        },
        "required": [
          "template",
          "language",
          "title",
          "draft_text",
          "disclaimer",
          "model"
        ],
        "title": "LawyerDraftResponse",
        "type": "object"
      },
      "LawyerProfileResponse": {
        "description": "Authenticated lawyer's Bar Council profile and verification status.",
        "properties": {
          "courts": {
            "items": {
              "type": "string"
            },
            "title": "Courts",
            "type": "array"
          },
          "enrolment_no": {
            "title": "Enrolment No",
            "type": "string"
          },
          "full_name": {
            "title": "Full Name",
            "type": "string"
          },
          "languages": {
            "items": {
              "type": "string"
            },
            "title": "Languages",
            "type": "array"
          },
          "practice_areas": {
            "items": {
              "type": "string"
            },
            "title": "Practice Areas",
            "type": "array"
          },
          "rejection_reason": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Rejection Reason"
          },
          "state_bar_council": {
            "title": "State Bar Council",
            "type": "string"
          },
          "user_id": {
            "title": "User Id",
            "type": "string"
          },
          "verification_status": {
            "title": "Verification Status",
            "type": "string"
          },
          "verified_at": {
            "anyOf": [
              {
                "format": "date-time",
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verified At"
          }
        },
        "required": [
          "user_id",
          "full_name",
          "enrolment_no",
          "state_bar_council",
          "practice_areas",
          "courts",
          "languages",
          "verification_status"
        ],
        "title": "LawyerProfileResponse",
        "type": "object"
      },
      "LawyerProfileUpdateRequest": {
        "description": "Editable fields on a lawyer profile (cannot change verification_status).",
        "properties": {
          "courts": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Courts"
          },
          "full_name": {
            "anyOf": [
              {
                "maxLength": 255,
                "minLength": 2,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Full Name"
          },
          "languages": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Languages"
          },
          "practice_areas": {
            "anyOf": [
              {
                "items": {
                  "type": "string"
                },
                "type": "array"
              },
              {
                "type": "null"
              }
            ],
            "title": "Practice Areas"
          },
          "state_bar_council": {
            "anyOf": [
              {
                "maxLength": 128,
                "minLength": 2,
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "State Bar Council"
          }
        },
        "title": "LawyerProfileUpdateRequest",
        "type": "object"
      },
      "LawyerRegisterRequest": {
        "description": "Payload to register a lawyer account starting in pending verification (L1).",
        "properties": {
          "courts": {
            "items": {
              "type": "string"
            },
            "title": "Courts",
            "type": "array"
          },
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "enrolment_no": {
            "maxLength": 64,
            "minLength": 3,
            "title": "Enrolment No",
            "type": "string"
          },
          "full_name": {
            "maxLength": 255,
            "minLength": 2,
            "title": "Full Name",
            "type": "string"
          },
          "language": {
            "default": "en",
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "languages": {
            "items": {
              "type": "string"
            },
            "title": "Languages",
            "type": "array"
          },
          "password": {
            "maxLength": 128,
            "minLength": 8,
            "title": "Password",
            "type": "string"
          },
          "practice_areas": {
            "items": {
              "type": "string"
            },
            "title": "Practice Areas",
            "type": "array"
          },
          "state_bar_council": {
            "maxLength": 128,
            "minLength": 2,
            "title": "State Bar Council",
            "type": "string"
          },
          "text_size": {
            "default": "normal",
            "enum": [
              "normal",
              "large",
              "xlarge"
            ],
            "title": "Text Size",
            "type": "string"
          }
        },
        "required": [
          "email",
          "password",
          "full_name",
          "enrolment_no",
          "state_bar_council"
        ],
        "title": "LawyerRegisterRequest",
        "type": "object"
      },
      "LawyerTimelineEvent": {
        "properties": {
          "confirmed": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Confirmed"
          },
          "context": {
            "default": "",
            "title": "Context",
            "type": "string"
          },
          "date": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Date"
          },
          "document_id": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Id"
          },
          "document_title": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Document Title"
          },
          "event_type": {
            "enum": [
              "document",
              "filing",
              "deadline",
              "hearing",
              "note"
            ],
            "title": "Event Type",
            "type": "string"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "event_type",
          "title"
        ],
        "title": "LawyerTimelineEvent",
        "type": "object"
      },
      "LawyerTimelineResponse": {
        "properties": {
          "case_id": {
            "title": "Case Id",
            "type": "string"
          },
          "document_count": {
            "title": "Document Count",
            "type": "integer"
          },
          "events": {
            "items": {
              "$ref": "#/components/schemas/LawyerTimelineEvent"
            },
            "title": "Events",
            "type": "array"
          },
          "title": {
            "title": "Title",
            "type": "string"
          },
          "undated_events": {
            "items": {
              "$ref": "#/components/schemas/LawyerTimelineEvent"
            },
            "title": "Undated Events",
            "type": "array"
          }
        },
        "required": [
          "case_id",
          "title",
          "document_count",
          "events",
          "undated_events"
        ],
        "title": "LawyerTimelineResponse",
        "type": "object"
      },
      "LinkDocumentRequest": {
        "properties": {
          "document_id": {
            "maxLength": 64,
            "minLength": 1,
            "title": "Document Id",
            "type": "string"
          }
        },
        "required": [
          "document_id"
        ],
        "title": "LinkDocumentRequest",
        "type": "object"
      },
      "LoginRequest": {
        "description": "Payload to authenticate with email and password.",
        "properties": {
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "password": {
            "maxLength": 128,
            "minLength": 1,
            "title": "Password",
            "type": "string"
          }
        },
        "required": [
          "email",
          "password"
        ],
        "title": "LoginRequest",
        "type": "object"
      },
      "PublicAnnouncementItem": {
        "description": "Active banner announcement item localized to the requested language.",
        "properties": {
          "ends_at": {
            "format": "date-time",
            "title": "Ends At",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "starts_at": {
            "format": "date-time",
            "title": "Starts At",
            "type": "string"
          },
          "text": {
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "id",
          "text",
          "language",
          "starts_at",
          "ends_at"
        ],
        "title": "PublicAnnouncementItem",
        "type": "object"
      },
      "PublicStatsResponse": {
        "description": "Anonymous aggregate stats; any count below 50 is returned as null.",
        "properties": {
          "clauses_flagged": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Clauses Flagged"
          },
          "document_types_supported": {
            "default": 6,
            "title": "Document Types Supported",
            "type": "integer"
          },
          "documents_processed": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Documents Processed"
          },
          "languages_supported": {
            "default": 2,
            "title": "Languages Supported",
            "type": "integer"
          },
          "median_processing_seconds": {
            "anyOf": [
              {
                "type": "number"
              },
              {
                "type": "null"
              }
            ],
            "title": "Median Processing Seconds"
          },
          "questions_answered": {
            "anyOf": [
              {
                "type": "integer"
              },
              {
                "type": "null"
              }
            ],
            "title": "Questions Answered"
          },
          "window_days": {
            "default": 30,
            "title": "Window Days",
            "type": "integer"
          }
        },
        "title": "PublicStatsResponse",
        "type": "object"
      },
      "RefreshRequest": {
        "description": "Payload to exchange a refresh token for new tokens.",
        "properties": {
          "refresh_token": {
            "minLength": 1,
            "title": "Refresh Token",
            "type": "string"
          }
        },
        "required": [
          "refresh_token"
        ],
        "title": "RefreshRequest",
        "type": "object"
      },
      "RegisterRequest": {
        "description": "Payload to register a new citizen account (ignores any supplied role).",
        "properties": {
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "language": {
            "default": "en",
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "password": {
            "maxLength": 128,
            "minLength": 8,
            "title": "Password",
            "type": "string"
          },
          "text_size": {
            "default": "normal",
            "enum": [
              "normal",
              "large",
              "xlarge"
            ],
            "title": "Text Size",
            "type": "string"
          }
        },
        "required": [
          "email",
          "password"
        ],
        "title": "RegisterRequest",
        "type": "object"
      },
      "ResetPasswordRequest": {
        "description": "Payload to reset a user password using a 6-digit email code.",
        "properties": {
          "code": {
            "maxLength": 6,
            "minLength": 6,
            "title": "Code",
            "type": "string"
          },
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "new_password": {
            "maxLength": 128,
            "minLength": 8,
            "title": "New Password",
            "type": "string"
          }
        },
        "required": [
          "email",
          "code",
          "new_password"
        ],
        "title": "ResetPasswordRequest",
        "type": "object"
      },
      "ResetPasswordResponse": {
        "description": "Confirmation message returned after a password reset succeeds.",
        "properties": {
          "message": {
            "title": "Message",
            "type": "string"
          }
        },
        "required": [
          "message"
        ],
        "title": "ResetPasswordResponse",
        "type": "object"
      },
      "RiskIssueItem": {
        "description": "Risk or contested issue item in a case brief.",
        "properties": {
          "risk_level": {
            "default": "yellow",
            "enum": [
              "green",
              "yellow",
              "red"
            ],
            "title": "Risk Level",
            "type": "string"
          },
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          },
          "text": {
            "minLength": 1,
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "text",
          "sources"
        ],
        "title": "RiskIssueItem",
        "type": "object"
      },
      "SourcedStatement": {
        "description": "Brief statement backed by at least one verified source reference.",
        "properties": {
          "sources": {
            "items": {
              "$ref": "#/components/schemas/BriefSource"
            },
            "minItems": 1,
            "title": "Sources",
            "type": "array"
          },
          "text": {
            "minLength": 1,
            "title": "Text",
            "type": "string"
          }
        },
        "required": [
          "text",
          "sources"
        ],
        "title": "SourcedStatement",
        "type": "object"
      },
      "StructuredFields": {
        "description": "Structured legal document metadata validated against LLM output (FR7).",
        "properties": {
          "amounts": {
            "items": {
              "type": "string"
            },
            "title": "Amounts",
            "type": "array"
          },
          "dates": {
            "items": {
              "type": "string"
            },
            "title": "Dates",
            "type": "array"
          },
          "document_type": {
            "default": "other",
            "title": "Document Type",
            "type": "string"
          },
          "jurisdiction": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Jurisdiction"
          },
          "parties": {
            "items": {
              "type": "string"
            },
            "title": "Parties",
            "type": "array"
          }
        },
        "title": "StructuredFields",
        "type": "object"
      },
      "TimelineEvent": {
        "description": "Single chronological event on a case timeline (FR25).",
        "properties": {
          "confirmed": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Confirmed"
          },
          "context": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Context"
          },
          "date": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Date"
          },
          "doc_type": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Doc Type"
          },
          "document_id": {
            "title": "Document Id",
            "type": "string"
          },
          "document_title": {
            "title": "Document Title",
            "type": "string"
          },
          "event_type": {
            "enum": [
              "document",
              "deadline"
            ],
            "title": "Event Type",
            "type": "string"
          },
          "needs_base_date": {
            "anyOf": [
              {
                "type": "boolean"
              },
              {
                "type": "null"
              }
            ],
            "title": "Needs Base Date"
          },
          "title": {
            "title": "Title",
            "type": "string"
          }
        },
        "required": [
          "event_type",
          "title",
          "document_id",
          "document_title"
        ],
        "title": "TimelineEvent",
        "type": "object"
      },
      "TokenResponse": {
        "description": "JWT access and refresh token pair.",
        "properties": {
          "access_token": {
            "title": "Access Token",
            "type": "string"
          },
          "expires_in": {
            "title": "Expires In",
            "type": "integer"
          },
          "refresh_token": {
            "title": "Refresh Token",
            "type": "string"
          },
          "token_type": {
            "const": "bearer",
            "default": "bearer",
            "title": "Token Type",
            "type": "string"
          }
        },
        "required": [
          "access_token",
          "refresh_token",
          "expires_in"
        ],
        "title": "TokenResponse",
        "type": "object"
      },
      "UserResponse": {
        "description": "Public profile representation returned to the authenticated user.",
        "properties": {
          "created_at": {
            "format": "date-time",
            "title": "Created At",
            "type": "string"
          },
          "email": {
            "format": "email",
            "title": "Email",
            "type": "string"
          },
          "id": {
            "title": "Id",
            "type": "string"
          },
          "language": {
            "enum": [
              "en",
              "te"
            ],
            "title": "Language",
            "type": "string"
          },
          "role": {
            "default": "citizen",
            "enum": [
              "citizen",
              "lawyer",
              "admin"
            ],
            "title": "Role",
            "type": "string"
          },
          "status": {
            "default": "active",
            "enum": [
              "active",
              "suspended"
            ],
            "title": "Status",
            "type": "string"
          },
          "text_size": {
            "enum": [
              "normal",
              "large",
              "xlarge"
            ],
            "title": "Text Size",
            "type": "string"
          },
          "verification_status": {
            "anyOf": [
              {
                "enum": [
                  "pending",
                  "verified",
                  "rejected"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Verification Status"
          }
        },
        "required": [
          "id",
          "email",
          "language",
          "text_size",
          "created_at"
        ],
        "title": "UserResponse",
        "type": "object"
      },
      "UserUpdateRequest": {
        "description": "Editable user profile preferences.",
        "properties": {
          "language": {
            "anyOf": [
              {
                "enum": [
                  "en",
                  "te"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Language"
          },
          "text_size": {
            "anyOf": [
              {
                "enum": [
                  "normal",
                  "large",
                  "xlarge"
                ],
                "type": "string"
              },
              {
                "type": "null"
              }
            ],
            "title": "Text Size"
          }
        },
        "title": "UserUpdateRequest",
        "type": "object"
      },
      "ValidationError": {
        "properties": {
          "loc": {
            "items": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "integer"
                }
              ]
            },
            "title": "Location",
            "type": "array"
          },
          "msg": {
            "title": "Message",
            "type": "string"
          },
          "type": {
            "title": "Error Type",
            "type": "string"
          }
        },
        "required": [
          "loc",
          "msg",
          "type"
        ],
        "title": "ValidationError",
        "type": "object"
      }
    },
    "securitySchemes": {
      "HTTPBearer": {
        "scheme": "bearer",
        "type": "http"
      }
    }
  },
  "info": {
    "title": "DigiLEx API",
    "version": "0.1.0"
  },
  "openapi": "3.1.0",
  "paths": {
    "/api/v1/admin/admins": {
      "get": {
        "description": "List administrator accounts (A13).",
        "operationId": "admin_list_admins_api_v1_admin_admins_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/AdminAccountItem"
                  },
                  "title": "Response Admin List Admins Api V1 Admin Admins Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Admins",
        "tags": [
          "admin"
        ]
      },
      "post": {
        "description": "Create a new admin account with forced password change & 2FA setup (A13).",
        "operationId": "admin_create_admin_api_v1_admin_admins_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Create Admin",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/admins/{user_id}/disable": {
      "post": {
        "description": "Disable another admin account; cannot disable self or the last active admin (A13).",
        "operationId": "admin_disable_admin_api_v1_admin_admins__user_id__disable_post",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminReasonRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Disable Admin",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/admins/{user_id}/reset-totp": {
      "post": {
        "description": "Reset an admin's TOTP secret and delete their recovery codes (A13).",
        "operationId": "admin_reset_totp_api_v1_admin_admins__user_id__reset_totp_post",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Reset Totp",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/ai/settings": {
      "get": {
        "description": "Return active AI provider, model, rate limit, price table, and prompt versions (A8).",
        "operationId": "admin_get_ai_settings_api_v1_admin_ai_settings_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminAiSettingsResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Get Ai Settings",
        "tags": [
          "admin"
        ]
      },
      "patch": {
        "description": "Update AI provider, model, rate limit, or price table overrides (A8).",
        "operationId": "admin_update_ai_settings_api_v1_admin_ai_settings_patch",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminAiSettingsUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Update Ai Settings",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/ai/test": {
      "post": {
        "description": "Run a fixed sample prompt against the active LLM provider (zero user data) (A8).",
        "operationId": "admin_test_ai_provider_api_v1_admin_ai_test_post",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminAiTestResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Test Ai Provider",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/announcements": {
      "get": {
        "description": "List all scheduled and historical bilingual announcements (A10).",
        "operationId": "admin_list_announcements_api_v1_admin_announcements_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/AdminAnnouncementItem"
                  },
                  "title": "Response Admin List Announcements Api V1 Admin Announcements Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Announcements",
        "tags": [
          "admin"
        ]
      },
      "post": {
        "description": "Create a scheduled bilingual banner announcement (A10).",
        "operationId": "admin_create_announcement_api_v1_admin_announcements_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminAnnouncementCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Create Announcement",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/announcements/{announcement_id}": {
      "delete": {
        "description": "Delete an announcement banner (A10).",
        "operationId": "admin_delete_announcement_api_v1_admin_announcements__announcement_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "announcement_id",
            "required": true,
            "schema": {
              "title": "Announcement Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Delete Announcement",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/audit-logs": {
      "get": {
        "description": "List append-only audit logs with filters, pagination, and streaming CSV export (A4).",
        "operationId": "admin_audit_logs_api_v1_admin_audit_logs_get",
        "parameters": [
          {
            "in": "query",
            "name": "actor_id",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Actor Id"
            }
          },
          {
            "in": "query",
            "name": "action",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Action"
            }
          },
          {
            "in": "query",
            "name": "target_type",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Target Type"
            }
          },
          {
            "in": "query",
            "name": "date_from",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Date From"
            }
          },
          {
            "in": "query",
            "name": "date_to",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Date To"
            }
          },
          {
            "in": "query",
            "name": "format",
            "required": false,
            "schema": {
              "default": "json",
              "enum": [
                "json",
                "csv"
              ],
              "title": "Format",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 50,
              "maximum": 200,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminAuditLogListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Audit Logs",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/auth/change-password": {
      "post": {
        "description": "Change admin password using either a pre-auth token (first login) or admin access token.",
        "operationId": "admin_change_password_api_v1_admin_auth_change_password_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminChangePasswordRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminChangePasswordResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Change Password",
        "tags": [
          "admin-auth"
        ]
      }
    },
    "/api/v1/admin/auth/login": {
      "post": {
        "description": "Verify admin password with 3/min per-IP & per-account limits and 5-fail lockout.",
        "operationId": "admin_login_api_v1_admin_auth_login_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminLoginRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminPreAuthResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Admin Login",
        "tags": [
          "admin-auth"
        ]
      }
    },
    "/api/v1/admin/auth/logout": {
      "post": {
        "description": "Revoke the current admin access token until its expiration.",
        "operationId": "admin_logout_api_v1_admin_auth_logout_post",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminLogoutResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Logout",
        "tags": [
          "admin-auth"
        ]
      }
    },
    "/api/v1/admin/auth/me": {
      "get": {
        "description": "Return minimal authenticated admin profile metadata.",
        "operationId": "admin_me_api_v1_admin_auth_me_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "title": "Response Admin Me Api V1 Admin Auth Me Get",
                  "type": "object"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Me",
        "tags": [
          "admin-auth"
        ]
      }
    },
    "/api/v1/admin/auth/totp/setup": {
      "post": {
        "description": "Generate and encrypt a new TOTP secret, returning otpauth URI and QR image.",
        "operationId": "admin_totp_setup_api_v1_admin_auth_totp_setup_post",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminTotpSetupResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Totp Setup",
        "tags": [
          "admin-auth"
        ]
      }
    },
    "/api/v1/admin/auth/totp/verify": {
      "post": {
        "description": "Verify TOTP or single-use recovery code and issue a 30-min admin access token.",
        "operationId": "admin_totp_verify_api_v1_admin_auth_totp_verify_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminTotpVerifyRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminTokenResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Totp Verify",
        "tags": [
          "admin-auth"
        ]
      }
    },
    "/api/v1/admin/content/laws": {
      "get": {
        "description": "List ingested law names with section counts and source URLs (A7).",
        "operationId": "admin_list_laws_api_v1_admin_content_laws_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/AdminLawSummaryItem"
                  },
                  "title": "Response Admin List Laws Api V1 Admin Content Laws Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Laws",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/content/laws/ingest": {
      "post": {
        "description": "Ingest and embed a law JSON payload using the shared corpus ingest service (A7).",
        "operationId": "admin_ingest_law_json_api_v1_admin_content_laws_ingest_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminLawIngestRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Ingest Law Json",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/content/{kind}": {
      "get": {
        "description": "List curated content items for admin editing (A7).",
        "operationId": "admin_list_content_api_v1_admin_content__kind__get",
        "parameters": [
          {
            "in": "path",
            "name": "kind",
            "required": true,
            "schema": {
              "enum": [
                "glossary",
                "rights_card",
                "checklist",
                "aid_contact"
              ],
              "title": "Kind",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "enum": [
                    "en",
                    "te"
                  ],
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Lang"
            }
          },
          {
            "in": "query",
            "name": "reviewed",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Reviewed"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/AdminContentItemResponse"
                  },
                  "title": "Response Admin List Content Api V1 Admin Content  Kind  Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Content",
        "tags": [
          "admin"
        ]
      },
      "post": {
        "description": "Create a bilingual curated content entry with a reviewed flag (A7).",
        "operationId": "admin_create_content_api_v1_admin_content__kind__post",
        "parameters": [
          {
            "in": "path",
            "name": "kind",
            "required": true,
            "schema": {
              "enum": [
                "glossary",
                "rights_card",
                "checklist",
                "aid_contact"
              ],
              "title": "Kind",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminContentCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminContentItemResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Create Content",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/content/{kind}/{item_id}": {
      "delete": {
        "description": "Delete a curated content entry (A7).",
        "operationId": "admin_delete_content_api_v1_admin_content__kind___item_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "kind",
            "required": true,
            "schema": {
              "enum": [
                "glossary",
                "rights_card",
                "checklist",
                "aid_contact"
              ],
              "title": "Kind",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "item_id",
            "required": true,
            "schema": {
              "title": "Item Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Delete Content",
        "tags": [
          "admin"
        ]
      },
      "patch": {
        "description": "Update a curated content entry and/or its reviewed status (A7).",
        "operationId": "admin_update_content_api_v1_admin_content__kind___item_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "kind",
            "required": true,
            "schema": {
              "enum": [
                "glossary",
                "rights_card",
                "checklist",
                "aid_contact"
              ],
              "title": "Kind",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "item_id",
            "required": true,
            "schema": {
              "title": "Item Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminContentUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminContentItemResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Update Content",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/feedback": {
      "get": {
        "description": "List thumbs-down and reported answers (question, answer, cited sources only) (A11).",
        "operationId": "admin_list_feedback_api_v1_admin_feedback_get",
        "parameters": [
          {
            "in": "query",
            "name": "resolved",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "boolean"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Resolved"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 20,
              "maximum": 100,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminFeedbackListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Feedback",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/feedback/{message_id}/resolve": {
      "post": {
        "description": "Mark a thumbs-down or reported answer as resolved (A11).",
        "operationId": "admin_resolve_feedback_api_v1_admin_feedback__message_id__resolve_post",
        "parameters": [
          {
            "in": "path",
            "name": "message_id",
            "required": true,
            "schema": {
              "title": "Message Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminFeedbackResolveRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Resolve Feedback",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/flags": {
      "get": {
        "description": "List all runtime feature flags (A9).",
        "operationId": "admin_list_flags_api_v1_admin_flags_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/AdminFeatureFlagItem"
                  },
                  "title": "Response Admin List Flags Api V1 Admin Flags Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Flags",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/flags/{key}": {
      "patch": {
        "description": "Toggle a runtime feature flag and clear the 30s cache (A9).",
        "operationId": "admin_update_flag_api_v1_admin_flags__key__patch",
        "parameters": [
          {
            "in": "path",
            "name": "key",
            "required": true,
            "schema": {
              "title": "Key",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminFlagUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Update Flag",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/lawyers/pending": {
      "get": {
        "description": "Return paginated queue of lawyer profiles for verification review (A3).",
        "operationId": "admin_pending_lawyers_api_v1_admin_lawyers_pending_get",
        "parameters": [
          {
            "in": "query",
            "name": "verification_status",
            "required": false,
            "schema": {
              "default": "pending",
              "title": "Verification Status",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 20,
              "maximum": 100,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminPendingLawyerListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Pending Lawyers",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/lawyers/{user_id}/decision": {
      "post": {
        "description": "Approve, reject (with reason), or revoke a lawyer's verification (A3).",
        "operationId": "admin_lawyer_decision_api_v1_admin_lawyers__user_id__decision_post",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminLawyerDecisionRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Lawyer Decision",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/logs/errors": {
      "get": {
        "description": "List HTTP >= 400 errors and failed jobs (metadata only) (A5).",
        "operationId": "admin_error_logs_api_v1_admin_logs_errors_get",
        "parameters": [
          {
            "in": "query",
            "name": "format",
            "required": false,
            "schema": {
              "default": "json",
              "enum": [
                "json",
                "csv"
              ],
              "title": "Format",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 50,
              "maximum": 200,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminErrorLogsResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Error Logs",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/logs/llm": {
      "get": {
        "description": "List metadata-only LLM usage logs with optional CSV export (A5, A8).",
        "operationId": "admin_llm_logs_api_v1_admin_logs_llm_get",
        "parameters": [
          {
            "in": "query",
            "name": "feature",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Feature"
            }
          },
          {
            "in": "query",
            "name": "provider",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Provider"
            }
          },
          {
            "in": "query",
            "name": "status",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Status"
            }
          },
          {
            "in": "query",
            "name": "format",
            "required": false,
            "schema": {
              "default": "json",
              "enum": [
                "json",
                "csv"
              ],
              "title": "Format",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 50,
              "maximum": 200,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminLlmLogListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Llm Logs",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/logs/requests": {
      "get": {
        "description": "List metadata-only HTTP request logs with optional CSV export (A5).",
        "operationId": "admin_request_logs_api_v1_admin_logs_requests_get",
        "parameters": [
          {
            "in": "query",
            "name": "method",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Method"
            }
          },
          {
            "in": "query",
            "name": "status",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "integer"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Status"
            }
          },
          {
            "in": "query",
            "name": "path_template",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Path Template"
            }
          },
          {
            "in": "query",
            "name": "user_id",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "User Id"
            }
          },
          {
            "in": "query",
            "name": "format",
            "required": false,
            "schema": {
              "default": "json",
              "enum": [
                "json",
                "csv"
              ],
              "title": "Format",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 50,
              "maximum": 200,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminRequestLogListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Request Logs",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/metrics": {
      "get": {
        "description": "Return SQL-aggregated platform, job, and LLM metrics with zero user content (A1).",
        "operationId": "admin_metrics_api_v1_admin_metrics_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminMetricsResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Metrics",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/security-events": {
      "get": {
        "description": "List security events with filters and optional streaming CSV export (A6).",
        "operationId": "admin_security_events_api_v1_admin_security_events_get",
        "parameters": [
          {
            "in": "query",
            "name": "kind",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Kind"
            }
          },
          {
            "in": "query",
            "name": "user_id",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "User Id"
            }
          },
          {
            "in": "query",
            "name": "format",
            "required": false,
            "schema": {
              "default": "json",
              "enum": [
                "json",
                "csv"
              ],
              "title": "Format",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 50,
              "maximum": 200,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminSecurityEventListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Security Events",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/settings": {
      "get": {
        "description": "List runtime site settings (maintenance mode, retention, etc.) (A9, A12).",
        "operationId": "admin_list_settings_api_v1_admin_settings_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/AdminSiteSettingItem"
                  },
                  "title": "Response Admin List Settings Api V1 Admin Settings Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Settings",
        "tags": [
          "admin"
        ]
      },
      "patch": {
        "description": "Update maintenance mode or retention settings (requires recent password) (A9, A12).",
        "operationId": "admin_update_settings_api_v1_admin_settings_patch",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminSettingsUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Update Settings",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/users": {
      "get": {
        "description": "List users with search, role/status filters, and server-side pagination (A2).",
        "operationId": "admin_list_users_api_v1_admin_users_get",
        "parameters": [
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          },
          {
            "in": "query",
            "name": "role",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Role"
            }
          },
          {
            "in": "query",
            "name": "status",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Status"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 20,
              "maximum": 100,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminUserListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin List Users",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/users/{user_id}": {
      "delete": {
        "description": "Schedule full user data removal in the background and audit initiation + result (A2).",
        "operationId": "admin_delete_user_api_v1_admin_users__user_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "202": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Delete User",
        "tags": [
          "admin"
        ]
      },
      "get": {
        "description": "Return user metadata and activity counts without exposing any user text (A2).",
        "operationId": "admin_get_user_api_v1_admin_users__user_id__get",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminUserDetail"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Get User",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/users/{user_id}/force-password-reset": {
      "post": {
        "description": "Flag a user account as requiring a password reset (A2).",
        "operationId": "admin_force_password_reset_api_v1_admin_users__user_id__force_password_reset_post",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminReasonRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Force Password Reset",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/users/{user_id}/reactivate": {
      "post": {
        "description": "Reactivate a suspended user account (A2).",
        "operationId": "admin_reactivate_user_api_v1_admin_users__user_id__reactivate_post",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminReasonRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Reactivate User",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/users/{user_id}/role": {
      "patch": {
        "description": "Change a user's role; never change own role or remove the last admin (A2).",
        "operationId": "admin_change_user_role_api_v1_admin_users__user_id__role_patch",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminUserRoleUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Change User Role",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/admin/users/{user_id}/suspend": {
      "post": {
        "description": "Suspend a user account (A2).",
        "operationId": "admin_suspend_user_api_v1_admin_users__user_id__suspend_post",
        "parameters": [
          {
            "in": "path",
            "name": "user_id",
            "required": true,
            "schema": {
              "title": "User Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/AdminReasonRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AdminActionResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Admin Suspend User",
        "tags": [
          "admin"
        ]
      }
    },
    "/api/v1/auth/forgot-password": {
      "post": {
        "description": "Send a 6-digit password reset code via SMTP without revealing account existence.",
        "operationId": "forgot_password_api_v1_auth_forgot_password_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/ForgotPasswordRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ForgotPasswordResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Forgot Password",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/auth/lawyer/register": {
      "post": {
        "description": "Register a lawyer account starting with verification_status='pending' (L1).",
        "operationId": "register_lawyer_api_v1_auth_lawyer_register_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LawyerRegisterRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Register Lawyer",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/auth/login": {
      "post": {
        "description": "Authenticate an existing user with email and password (rate limited 5/min).",
        "operationId": "login_api_v1_auth_login_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LoginRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Login",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/auth/refresh": {
      "post": {
        "description": "Rotate access and refresh tokens using a valid refresh token.",
        "operationId": "refresh_tokens_api_v1_auth_refresh_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/RefreshRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/TokenResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Refresh Tokens",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/auth/register": {
      "post": {
        "description": "Register a new citizen account (always role=citizen) and issue tokens.",
        "operationId": "register_api_v1_auth_register_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/RegisterRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AuthResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Register",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/auth/reset-password": {
      "post": {
        "description": "Verify a 6-digit email reset code and set a new password.",
        "operationId": "reset_password_api_v1_auth_reset_password_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/ResetPasswordRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ResetPasswordResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Reset Password",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/cases/{case_id}/timeline": {
      "get": {
        "description": "Return chronological documents and deadlines for one owned case tag (FR25).",
        "operationId": "get_case_timeline_api_v1_cases__case_id__timeline_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseTimelineResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Case Timeline",
        "tags": [
          "compare-timeline"
        ]
      }
    },
    "/api/v1/compare": {
      "post": {
        "description": "Compare two owned documents and return added, removed, and changed clauses (FR24).",
        "operationId": "compare_two_documents_api_v1_compare_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CompareRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CompareResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Compare Two Documents",
        "tags": [
          "compare-timeline"
        ]
      }
    },
    "/api/v1/content/aid": {
      "get": {
        "description": "Return searchable free legal aid bodies and helplines including DLSA and 15100 (FR21).",
        "operationId": "get_legal_aid_contacts_api_v1_content_aid_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "type": "object"
                  },
                  "title": "Response Get Legal Aid Contacts Api V1 Content Aid Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Legal Aid Contacts",
        "tags": [
          "content"
        ]
      }
    },
    "/api/v1/content/checklists": {
      "get": {
        "description": "Return next-steps checklists by document type with urgent lawyer warnings (FR18).",
        "operationId": "get_checklists_api_v1_content_checklists_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "doc_type",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Doc Type"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "type": "object"
                  },
                  "title": "Response Get Checklists Api V1 Content Checklists Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Checklists",
        "tags": [
          "content"
        ]
      }
    },
    "/api/v1/content/glossary": {
      "get": {
        "description": "Return searchable legal glossary terms with definitions and examples (FR17).",
        "operationId": "get_glossary_api_v1_content_glossary_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "type": "object"
                  },
                  "title": "Response Get Glossary Api V1 Content Glossary Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Glossary",
        "tags": [
          "content"
        ]
      }
    },
    "/api/v1/content/rights": {
      "get": {
        "description": "Return searchable Know Your Rights cards (FR23).",
        "operationId": "get_rights_cards_api_v1_content_rights_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          },
          {
            "in": "query",
            "name": "topic",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Topic"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "type": "object"
                  },
                  "title": "Response Get Rights Cards Api V1 Content Rights Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Rights Cards",
        "tags": [
          "content"
        ]
      }
    },
    "/api/v1/deadlines": {
      "get": {
        "description": "List deadlines owned by the authenticated user, upcoming dates first.",
        "operationId": "list_deadlines_api_v1_deadlines_get",
        "parameters": [
          {
            "in": "query",
            "name": "document_id",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Document Id"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/DeadlineResponse"
                  },
                  "title": "Response List Deadlines Api V1 Deadlines Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Deadlines",
        "tags": [
          "deadlines"
        ]
      }
    },
    "/api/v1/deadlines/{deadline_id}": {
      "delete": {
        "description": "Permanently delete a deadline owned by the authenticated user.",
        "operationId": "delete_deadline_api_v1_deadlines__deadline_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "deadline_id",
            "required": true,
            "schema": {
              "title": "Deadline Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Deadline",
        "tags": [
          "deadlines"
        ]
      },
      "patch": {
        "description": "Confirm or edit a deadline, or supply base_date to resolve a relative deadline.",
        "operationId": "update_deadline_api_v1_deadlines__deadline_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "deadline_id",
            "required": true,
            "schema": {
              "title": "Deadline Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/DeadlineUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/DeadlineResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Deadline",
        "tags": [
          "deadlines"
        ]
      }
    },
    "/api/v1/deadlines/{deadline_id}/ics": {
      "get": {
        "description": "Export a confirmed or dated deadline as an RFC 5545 .ics calendar file.",
        "operationId": "export_deadline_ics_api_v1_deadlines__deadline_id__ics_get",
        "parameters": [
          {
            "in": "path",
            "name": "deadline_id",
            "required": true,
            "schema": {
              "title": "Deadline Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {}
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Export Deadline Ics",
        "tags": [
          "deadlines"
        ]
      }
    },
    "/api/v1/documents": {
      "get": {
        "description": "List documents owned by the authenticated user, newest first.",
        "operationId": "list_documents_api_v1_documents_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/DocumentListItem"
                  },
                  "title": "Response List Documents Api V1 Documents Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Documents",
        "tags": [
          "documents"
        ]
      },
      "post": {
        "description": "Validate and store a document, enqueue a processing job, and return HTTP 202.",
        "operationId": "upload_document_api_v1_documents_post",
        "requestBody": {
          "content": {
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/Body_upload_document_api_v1_documents_post"
              }
            }
          },
          "required": true
        },
        "responses": {
          "202": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/DocumentUploadResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Upload Document",
        "tags": [
          "documents"
        ]
      }
    },
    "/api/v1/documents/{document_id}": {
      "delete": {
        "description": "Delete an owned document, its stored file, and all related database rows.",
        "operationId": "delete_document_api_v1_documents__document_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Document",
        "tags": [
          "documents"
        ]
      },
      "get": {
        "description": "Return metadata, latest job status, and a signed URL for an owned document.",
        "operationId": "get_document_api_v1_documents__document_id__get",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/DocumentDetailResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Document",
        "tags": [
          "documents"
        ]
      },
      "patch": {
        "description": "Update editable document metadata such as corrected language (FR5).",
        "operationId": "update_document_api_v1_documents__document_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/DocumentUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/DocumentListItem"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Document",
        "tags": [
          "documents"
        ]
      }
    },
    "/api/v1/documents/{document_id}/analysis": {
      "get": {
        "description": "Return summary, structured fields, and red-first clause risks in English or Telugu.",
        "operationId": "get_document_analysis_api_v1_documents__document_id__analysis_get",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "enum": [
                    "en",
                    "te"
                  ],
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Lang"
            }
          },
          {
            "in": "query",
            "name": "reading_level",
            "required": false,
            "schema": {
              "default": "simple",
              "enum": [
                "simple",
                "detailed"
              ],
              "title": "Reading Level",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/AnalysisResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Document Analysis",
        "tags": [
          "documents"
        ]
      }
    },
    "/api/v1/documents/{document_id}/chat": {
      "get": {
        "description": "Load saved chat history and sources for an owned document.",
        "operationId": "get_document_chat_history_api_v1_documents__document_id__chat_get",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ChatHistoryResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Document Chat History",
        "tags": [
          "chat"
        ]
      },
      "post": {
        "description": "Answer a question strictly from retrieved document and law passages with citations.",
        "operationId": "ask_document_api_v1_documents__document_id__chat_post",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/ChatRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/ChatAnswerResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Ask Document",
        "tags": [
          "chat"
        ]
      }
    },
    "/api/v1/documents/{document_id}/clauses": {
      "get": {
        "description": "Return segmented clauses with risk levels and reasons (red first by default).",
        "operationId": "get_document_clauses_api_v1_documents__document_id__clauses_get",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "enum": [
                    "en",
                    "te"
                  ],
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Lang"
            }
          },
          {
            "in": "query",
            "name": "sort",
            "required": false,
            "schema": {
              "default": "risk",
              "enum": [
                "risk",
                "order"
              ],
              "title": "Sort",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/ClauseResponse"
                  },
                  "title": "Response Get Document Clauses Api V1 Documents  Document Id  Clauses Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Document Clauses",
        "tags": [
          "documents"
        ]
      }
    },
    "/api/v1/drafts": {
      "post": {
        "description": "Generate an editable draft from a template and user answers with disclaimer.",
        "operationId": "create_draft_api_v1_drafts_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/DraftRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/DraftResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Draft",
        "tags": [
          "drafts"
        ]
      }
    },
    "/api/v1/drafts/templates": {
      "get": {
        "description": "Return available draft templates and guided questions in English or Telugu.",
        "operationId": "get_draft_templates_api_v1_drafts_templates_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/DraftTemplateInfo"
                  },
                  "title": "Response Get Draft Templates Api V1 Drafts Templates Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Draft Templates",
        "tags": [
          "drafts"
        ]
      }
    },
    "/api/v1/files/{token}": {
      "get": {
        "description": "Serve a private file for a valid, unexpired local HMAC signed token.",
        "operationId": "download_signed_file_api_v1_files__token__get",
        "parameters": [
          {
            "in": "path",
            "name": "token",
            "required": true,
            "schema": {
              "title": "Token",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {}
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Download Signed File",
        "tags": [
          "files"
        ]
      }
    },
    "/api/v1/health": {
      "get": {
        "description": "Return service liveness status, version, and current UTC time.",
        "operationId": "health_check_api_v1_health_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HealthResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "summary": "Health Check",
        "tags": [
          "health"
        ]
      }
    },
    "/api/v1/lawyer/cases": {
      "get": {
        "description": "List owned cases with search, status/stage/tag filters, and pagination (L2).",
        "operationId": "list_cases_api_v1_lawyer_cases_get",
        "parameters": [
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          },
          {
            "in": "query",
            "name": "status",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Status"
            }
          },
          {
            "in": "query",
            "name": "stage",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Stage"
            }
          },
          {
            "in": "query",
            "name": "tag",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Tag"
            }
          },
          {
            "in": "query",
            "name": "page",
            "required": false,
            "schema": {
              "default": 1,
              "minimum": 1,
              "title": "Page",
              "type": "integer"
            }
          },
          {
            "in": "query",
            "name": "page_size",
            "required": false,
            "schema": {
              "default": 20,
              "maximum": 100,
              "minimum": 1,
              "title": "Page Size",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseListResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Cases",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "description": "Create a new case workspace owned by the authenticated verified lawyer (L2).",
        "operationId": "create_case_api_v1_lawyer_cases_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Case",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}": {
      "delete": {
        "description": "Delete an owned case with explicit confirm=true; keeps documents by default (L2).",
        "operationId": "delete_case_api_v1_lawyer_cases__case_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "confirm",
            "required": false,
            "schema": {
              "default": false,
              "title": "Confirm",
              "type": "boolean"
            }
          },
          {
            "in": "query",
            "name": "delete_documents",
            "required": false,
            "schema": {
              "default": false,
              "title": "Delete Documents",
              "type": "boolean"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Case",
        "tags": [
          "lawyer"
        ]
      },
      "get": {
        "description": "Return one owned case or 404 if absent/owned by another lawyer (L2).",
        "operationId": "get_case_api_v1_lawyer_cases__case_id__get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Case",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "description": "Update fields on an owned case (L2).",
        "operationId": "update_case_api_v1_lawyer_cases__case_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Case",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/authorities": {
      "get": {
        "operationId": "list_authorities_api_v1_lawyer_cases__case_id__authorities_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/CaseAuthorityResponse"
                  },
                  "title": "Response List Authorities Api V1 Lawyer Cases  Case Id  Authorities Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Authorities",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "operationId": "add_authority_api_v1_lawyer_cases__case_id__authorities_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseAuthorityCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseAuthorityResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Add Authority",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/authorities/{authority_id}": {
      "delete": {
        "operationId": "delete_authority_api_v1_lawyer_cases__case_id__authorities__authority_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "authority_id",
            "required": true,
            "schema": {
              "title": "Authority Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Authority",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/brief": {
      "get": {
        "description": "Return the latest stored brief version for an owned case (L4).",
        "operationId": "read_latest_case_brief_api_v1_lawyer_cases__case_id__brief_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseBriefResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Read Latest Case Brief",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "description": "Edit sections on the latest stored brief and mark edited_by_user=True (L4).",
        "operationId": "edit_latest_case_brief_api_v1_lawyer_cases__case_id__brief_patch",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseBriefPatchRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseBriefResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Edit Latest Case Brief",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "description": "Generate and persist a new versioned pre-trial case brief (L4).",
        "operationId": "create_case_brief_api_v1_lawyer_cases__case_id__brief_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "anyOf": [
                  {
                    "$ref": "#/components/schemas/CaseBriefGenerateRequest"
                  },
                  {
                    "type": "null"
                  }
                ],
                "title": "Payload"
              }
            }
          }
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseBriefResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Case Brief",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/chat": {
      "get": {
        "description": "Return saved case-scoped chat messages for an owned case (L6).",
        "operationId": "get_case_chat_history_api_v1_lawyer_cases__case_id__chat_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseChatHistoryResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Case Chat History",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "description": "Ask a question across all documents in a case plus the law corpus (L6).",
        "operationId": "chat_across_case_api_v1_lawyer_cases__case_id__chat_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseChatRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseChatAnswerResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Chat Across Case",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/compare": {
      "post": {
        "description": "Compare two documents belonging to the same owned case (L13).",
        "operationId": "compare_case_documents_api_v1_lawyer_cases__case_id__compare_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseCompareRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CompareResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Compare Case Documents",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/documents": {
      "get": {
        "description": "List documents linked to an owned case (L3).",
        "operationId": "list_case_documents_api_v1_lawyer_cases__case_id__documents_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/DocumentListItem"
                  },
                  "title": "Response List Case Documents Api V1 Lawyer Cases  Case Id  Documents Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Case Documents",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "description": "Upload a new document directly into a case reusing the citizen pipeline (L3).",
        "operationId": "upload_case_document_api_v1_lawyer_cases__case_id__documents_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "multipart/form-data": {
              "schema": {
                "$ref": "#/components/schemas/Body_upload_case_document_api_v1_lawyer_cases__case_id__documents_post"
              }
            }
          },
          "required": true
        },
        "responses": {
          "202": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/DocumentUploadResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Upload Case Document",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/documents/link": {
      "post": {
        "description": "Link an existing owned document into a case (L3).",
        "operationId": "link_existing_document_to_case_api_v1_lawyer_cases__case_id__documents_link_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LinkDocumentRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "additionalProperties": {
                    "type": "string"
                  },
                  "title": "Response Link Existing Document To Case Api V1 Lawyer Cases  Case Id  Documents Link Post",
                  "type": "object"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Link Existing Document To Case",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/evidence": {
      "get": {
        "operationId": "list_evidence_api_v1_lawyer_cases__case_id__evidence_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/CaseEvidenceResponse"
                  },
                  "title": "Response List Evidence Api V1 Lawyer Cases  Case Id  Evidence Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Evidence",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "operationId": "create_evidence_api_v1_lawyer_cases__case_id__evidence_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseEvidenceCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseEvidenceResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Evidence",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/evidence/{evidence_id}": {
      "delete": {
        "operationId": "delete_evidence_api_v1_lawyer_cases__case_id__evidence__evidence_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "evidence_id",
            "required": true,
            "schema": {
              "title": "Evidence Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Evidence",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "operationId": "update_evidence_api_v1_lawyer_cases__case_id__evidence__evidence_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "evidence_id",
            "required": true,
            "schema": {
              "title": "Evidence Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseEvidenceUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseEvidenceResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Evidence",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/export": {
      "get": {
        "description": "Export brief, timeline, notes, hearings, tasks, evidence, and authorities as JSON (L15).",
        "operationId": "export_case_json_api_v1_lawyer_cases__case_id__export_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseExportResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Export Case Json",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/hearings": {
      "get": {
        "operationId": "list_hearings_api_v1_lawyer_cases__case_id__hearings_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/HearingResponse"
                  },
                  "title": "Response List Hearings Api V1 Lawyer Cases  Case Id  Hearings Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Hearings",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "operationId": "create_hearing_api_v1_lawyer_cases__case_id__hearings_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/HearingCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HearingResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Hearing",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/hearings/{hearing_id}": {
      "delete": {
        "operationId": "delete_hearing_api_v1_lawyer_cases__case_id__hearings__hearing_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "hearing_id",
            "required": true,
            "schema": {
              "title": "Hearing Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Hearing",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "operationId": "update_hearing_api_v1_lawyer_cases__case_id__hearings__hearing_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "hearing_id",
            "required": true,
            "schema": {
              "title": "Hearing Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/HearingUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HearingResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Hearing",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/notes": {
      "get": {
        "operationId": "list_notes_api_v1_lawyer_cases__case_id__notes_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/CaseNoteResponse"
                  },
                  "title": "Response List Notes Api V1 Lawyer Cases  Case Id  Notes Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Notes",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "operationId": "create_note_api_v1_lawyer_cases__case_id__notes_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseNoteCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseNoteResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Note",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/notes/{note_id}": {
      "delete": {
        "operationId": "delete_note_api_v1_lawyer_cases__case_id__notes__note_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "note_id",
            "required": true,
            "schema": {
              "title": "Note Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Note",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "operationId": "update_note_api_v1_lawyer_cases__case_id__notes__note_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "note_id",
            "required": true,
            "schema": {
              "title": "Note Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseNoteUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseNoteResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Note",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/tasks": {
      "get": {
        "operationId": "list_tasks_api_v1_lawyer_cases__case_id__tasks_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/CaseTaskResponse"
                  },
                  "title": "Response List Tasks Api V1 Lawyer Cases  Case Id  Tasks Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "List Tasks",
        "tags": [
          "lawyer"
        ]
      },
      "post": {
        "operationId": "create_task_api_v1_lawyer_cases__case_id__tasks_post",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseTaskCreateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "201": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseTaskResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Task",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/tasks/{task_id}": {
      "delete": {
        "operationId": "delete_task_api_v1_lawyer_cases__case_id__tasks__task_id__delete",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "task_id",
            "required": true,
            "schema": {
              "title": "Task Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "204": {
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Task",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "operationId": "update_task_api_v1_lawyer_cases__case_id__tasks__task_id__patch",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          },
          {
            "in": "path",
            "name": "task_id",
            "required": true,
            "schema": {
              "title": "Task Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/CaseTaskUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/CaseTaskResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Task",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/cases/{case_id}/timeline": {
      "get": {
        "description": "Reuse services/timeline.py and add hearings, filings, and case notes (L7).",
        "operationId": "get_lawyer_case_timeline_api_v1_lawyer_cases__case_id__timeline_get",
        "parameters": [
          {
            "in": "path",
            "name": "case_id",
            "required": true,
            "schema": {
              "title": "Case Id",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LawyerTimelineResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Lawyer Case Timeline",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/dashboard": {
      "get": {
        "description": "Return operational counts for the verified lawyer's dashboard (L2, L5, L9).",
        "operationId": "lawyer_dashboard_api_v1_lawyer_dashboard_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LawyerDashboardResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Lawyer Dashboard",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/documents/{document_id}/clauses": {
      "get": {
        "description": "Return clauses with section references/formal wording or plain citizen wording (L11).",
        "operationId": "get_lawyer_document_clauses_api_v1_lawyer_documents__document_id__clauses_get",
        "parameters": [
          {
            "in": "path",
            "name": "document_id",
            "required": true,
            "schema": {
              "title": "Document Id",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "mode",
            "required": false,
            "schema": {
              "default": "professional",
              "enum": [
                "professional",
                "plain"
              ],
              "title": "Mode",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LawyerClausesResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Lawyer Document Clauses",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/drafts": {
      "post": {
        "description": "Generate a lawyer draft using case facts only when explicitly selected (L12).",
        "operationId": "create_lawyer_draft_api_v1_lawyer_drafts_post",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LawyerDraftRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LawyerDraftResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Create Lawyer Draft",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/hearings/upcoming": {
      "get": {
        "description": "List upcoming hearings across all owned cases for the next N days (default 30) (L5).",
        "operationId": "upcoming_hearings_api_v1_lawyer_hearings_upcoming_get",
        "parameters": [
          {
            "in": "query",
            "name": "days",
            "required": false,
            "schema": {
              "default": 30,
              "maximum": 90,
              "minimum": 1,
              "title": "Days",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/HearingResponse"
                  },
                  "title": "Response Upcoming Hearings Api V1 Lawyer Hearings Upcoming Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Upcoming Hearings",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/profile": {
      "get": {
        "description": "Return the verified lawyer's Bar Council profile (L1).",
        "operationId": "get_lawyer_profile_api_v1_lawyer_profile_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LawyerProfileResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Lawyer Profile",
        "tags": [
          "lawyer"
        ]
      },
      "patch": {
        "description": "Update editable lawyer profile fields without changing verification status (L1).",
        "operationId": "update_lawyer_profile_api_v1_lawyer_profile_patch",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/LawyerProfileUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/LawyerProfileResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Lawyer Profile",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/lawyer/search/law": {
      "get": {
        "description": "Hybrid keyword + section + vector search over the shared law corpus (L10).",
        "operationId": "search_law_corpus_api_v1_lawyer_search_law_get",
        "parameters": [
          {
            "in": "query",
            "name": "q",
            "required": true,
            "schema": {
              "maxLength": 300,
              "minLength": 1,
              "title": "Q",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "section",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "maxLength": 128,
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Section"
            }
          },
          {
            "in": "query",
            "name": "limit",
            "required": false,
            "schema": {
              "default": 10,
              "maximum": 30,
              "minimum": 1,
              "title": "Limit",
              "type": "integer"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/LawSearchResultItem"
                  },
                  "title": "Response Search Law Corpus Api V1 Lawyer Search Law Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Search Law Corpus",
        "tags": [
          "lawyer"
        ]
      }
    },
    "/api/v1/me": {
      "delete": {
        "description": "Permanently delete the authenticated user's account, files, and all data.",
        "operationId": "delete_me_api_v1_me_delete",
        "responses": {
          "204": {
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Delete Me",
        "tags": [
          "auth"
        ]
      },
      "get": {
        "description": "Return the authenticated user's profile, role, status, and preferences.",
        "operationId": "get_me_api_v1_me_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/UserResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Get Me",
        "tags": [
          "auth"
        ]
      },
      "patch": {
        "description": "Update the authenticated user's preferred language or text size.",
        "operationId": "update_me_api_v1_me_patch",
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/UserUpdateRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/UserResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Update Me",
        "tags": [
          "auth"
        ]
      }
    },
    "/api/v1/messages/{message_id}/feedback": {
      "post": {
        "description": "Record thumbs up, thumbs down, or report feedback for an owned message.",
        "operationId": "submit_message_feedback_api_v1_messages__message_id__feedback_post",
        "parameters": [
          {
            "in": "path",
            "name": "message_id",
            "required": true,
            "schema": {
              "title": "Message Id",
              "type": "string"
            }
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "$ref": "#/components/schemas/FeedbackRequest"
              }
            }
          },
          "required": true
        },
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/FeedbackResponse"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "security": [
          {
            "HTTPBearer": []
          }
        ],
        "summary": "Submit Message Feedback",
        "tags": [
          "chat"
        ]
      }
    },
    "/api/v1/public/announcements/active": {
      "get": {
        "description": "Return announcements whose active window includes the current UTC time.",
        "operationId": "get_active_announcements_api_v1_public_announcements_active_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "$ref": "#/components/schemas/PublicAnnouncementItem"
                  },
                  "title": "Response Get Active Announcements Api V1 Public Announcements Active Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Active Announcements",
        "tags": [
          "public"
        ]
      }
    },
    "/api/v1/public/glossary": {
      "get": {
        "description": "Public searchable glossary terms in English or Telugu.",
        "operationId": "get_public_glossary_api_v1_public_glossary_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "type": "object"
                  },
                  "title": "Response Get Public Glossary Api V1 Public Glossary Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Public Glossary",
        "tags": [
          "public"
        ]
      }
    },
    "/api/v1/public/legal-aid": {
      "get": {
        "description": "Public searchable directory of free legal aid bodies and helplines.",
        "operationId": "get_public_legal_aid_api_v1_public_legal_aid_get",
        "parameters": [
          {
            "in": "query",
            "name": "lang",
            "required": false,
            "schema": {
              "default": "en",
              "enum": [
                "en",
                "te"
              ],
              "title": "Lang",
              "type": "string"
            }
          },
          {
            "in": "query",
            "name": "q",
            "required": false,
            "schema": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ],
              "title": "Q"
            }
          }
        ],
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "items": {
                    "type": "object"
                  },
                  "title": "Response Get Public Legal Aid Api V1 Public Legal Aid Get",
                  "type": "array"
                }
              }
            },
            "description": "Successful Response"
          },
          "422": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/HTTPValidationError"
                }
              }
            },
            "description": "Validation Error"
          }
        },
        "summary": "Get Public Legal Aid",
        "tags": [
          "public"
        ]
      }
    },
    "/api/v1/public/stats": {
      "get": {
        "description": "Return cached (10 min) anonymous aggregate metrics; counts < 50 return null.",
        "operationId": "get_public_stats_api_v1_public_stats_get",
        "responses": {
          "200": {
            "content": {
              "application/json": {
                "schema": {
                  "$ref": "#/components/schemas/PublicStatsResponse"
                }
              }
            },
            "description": "Successful Response"
          }
        },
        "summary": "Get Public Stats",
        "tags": [
          "public"
        ]
      }
    }
  }
}
```

</details>
