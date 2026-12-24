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

### `AdminLoginRequest`

| Field | Type | Required |
| --- | --- | --- |
| `email` | `string` | yes |
| `password` | `string` | yes |

### `AdminLogoutResponse`

| Field | Type | Required |
| --- | --- | --- |
| `status` | `string` | no |

### `AdminPreAuthResponse`

| Field | Type | Required |
| --- | --- | --- |
| `pre_auth_token` | `string` | yes |
| `token_type` | `string` | no |
| `expires_in` | `integer` | yes |
| `must_change_password` | `boolean` | yes |
| `totp_enabled` | `boolean` | yes |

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

### `Body_upload_document_api_v1_documents_post`

| Field | Type | Required |
| --- | --- | --- |
| `file` | `string` | yes |
| `title` | `string` | `null` | no |
| `doc_type` | `string` | `null` | no |
| `case_id` | `string` | `null` | no |
| `language` | `string` | `null` | no |

### `CaseTimelineResponse`

| Field | Type | Required |
| --- | --- | --- |
| `case_id` | `string` | yes |
| `document_count` | `integer` | yes |
| `events` | array of `TimelineEvent` | no |
| `undated_events` | array of `TimelineEvent` | no |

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

### `CitationSource`

| Field | Type | Required |
| --- | --- | --- |
| `source_id` | `string` | yes |
| `kind` | `string` | yes |
| `document_id` | `string` | `null` | no |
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

### `JobSummary`

| Field | Type | Required |
| --- | --- | --- |
| `id` | `string` | yes |
| `step` | `string` | yes |
| `status` | `string` | yes |
| `error` | `string` | `null` | no |
| `updated_at` | `string` | yes |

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
