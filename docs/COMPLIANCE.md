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
