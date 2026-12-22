# DigiLEx Test Plan and Evaluation Log

All results below are strictly measured outputs from scripts run in this workspace. Items that require the team's full 20–30 document set, 30-question set, real phones, or human raters are marked **Pending**.

## Report Diagrams (Mermaid)

- Architecture: [architecture.md](./diagrams/architecture.md)
- Data Model (11 tables ER diagram): [data_model.md](./diagrams/data_model.md)
- Sequence Diagrams (Upload pipeline & Cited RAG Q&A): [sequences.md](./diagrams/sequences.md)

## Automated Checks & CI

| Area | Command | CI Workflow |
| --- | --- | --- |
| Backend lint | `cd backend && ruff check app tests scripts` | `backend-ci.yml`, `deploy-backend.yml` |
| Backend tests + coverage | `cd backend && pytest --cov=app --cov-report=term-missing --cov-report=xml` | `backend-ci.yml`, `deploy-backend.yml` |
| Evaluation runner | `cd backend && python scripts/evaluate.py` (`--use-llm` for live LLM) | Manual / review prep |
| Mobile lint | `cd mobile && npm run lint` | `build-apk.yml` |
| Mobile build | `cd mobile && npm run build` | `build-apk.yml` |
| Android APK | `cd mobile/android && ./gradlew assembleDebug` (or `v*` tag for signed release) | `build-apk.yml` |
| Web E2E smoke (opt-in) | `cd mobile && npx playwright test e2e/smoke.spec.js` | Manual (Chromium not installed here) |

## Evaluation Results (PRD Section 11)

Measured on **2026-12-22** (Windows host Python 3.13 + Docker Tesseract 5 container).

| Level | Metric | Pass Criterion | Measured Result | Status |
| --- | --- | --- | --- | --- |
| Unit & API | `pytest --cov=app` | All pass; PII masking catches 100% seeded IDs; ownership isolation passes | **59 passed, 4 skipped** (`87%` line coverage across 2,848 statements; 2 Tesseract tests skipped on Windows host, 2 opt-in live LLM tests skipped) | **Pass (host)** |
| Backend lint | `ruff check app tests scripts` | 0 errors | **All checks passed** | **Pass** |
| Mobile lint & build | `eslint .` + `vite build` + `cap sync android` | 0 errors | **Passed** (0 errors/warnings; 387 EN / 387 TE keys, 0 missing; 9 Capacitor Android plugins) | **Pass** |
| Pipeline (starter synthetic) | Date detection accuracy (`evaluate.py`) | ≥ 90% on 20 sample docs | **1 / 2 (`50.0%`)** on starter synthetic set (`english_notice.pdf` matched `"15 days"`; `english_rent.docx` phrase `"with 30 days written notice"` missed by `"within X days"` regex) — **full 20–30 doc set pending** | **Pending full set** |
| Pipeline (latency) | Extract & date detection avg (`evaluate.py`) | < 60 s summary (10-pg PDF) | Extract avg: **`8.59 ms`**; Date detect avg: **`0.09 ms`** (small DOCX/PDF samples, LLM disabled) | **Measured (starter)** |
| Pipeline (LLM JSON) | JSON validity rate (`evaluate.py --use-llm`) | ≥ 95% valid JSON | **Not measured** (`null` — requires `--use-llm` and active API key) | **Pending** |
| Q&A quality (starter synthetic) | Top-3 clause retrieval recall (`evaluate.py`) | ≥ 80% cite correct source on 30 questions; 0 invented sections | **3 / 3 (`100.0%`)**, avg **`2.5 ms`** using local-hash embedder on 3 starter questions — **full 30-question + Gemini RAG audit pending** | **Pending full set** |
| OCR (synthetic PNGs, Docker Tesseract 5) | Word confidence & latency per language | Report per language | EN (`english_scan.png`): **`94.91%`**, `456.4 ms` · TE (`telugu_notice.png`): **`86.26%`**, `363.8 ms` · HI (`devanagari_sample.png`): **`78.14%`**, `320.9 ms` · SA (`devanagari_sample.png`): **`66.83%`** (`low_confidence_warning=True`), `327.5 ms` | **Measured (synthetic confidence)** |
| OCR (real phone photos) | Character accuracy (CER) per language | Report per language | **Pending** (`expected_text` ground truth for real phone photos not supplied yet) | **Pending** |
| Language | Telugu summaries & risk reasons | 4 of 5 human raters rate understandable | **Pending human study** | **Pending** |
| Usability | 5 users, 4 tasks, SUS survey | SUS ≥ 70 | **Pending human study** | **Pending** |
| Security | Auth, upload abuse, prompt injection | No leaks; injections ignored | Automated tests pass (ownership, magic-bytes, 15 MB limit, PII masking, prompt-injection test in `test_rag_chat.py`); manual checklist **Pending** | **Pass (automated)** |

### Coverage Breakdown (key backend modules)

Total: **`87%`** (`2,848` statements, `363` missed).
- `100%`: `app/main.py`, `app/api/compare.py`, `app/api/content.py`, `app/api/health.py`, `app/models/entities.py`, `app/services/prompts.py`, all `app/schemas/*`
- `90%–99%`: `services/analysis.py` (`98%`), `services/chat.py` (`97%`), `services/timeline.py` (`96%`), `core/config.py` (`96%`), `core/rate_limit.py` (`96%`), `services/language.py` (`95%`), `services/compare.py` (`94%`), `api/deadlines.py` (`94%`), `api/auth.py` (`92%`), `jobs/runner.py` (`91%`), `services/drafts.py` (`91%`), `services/uploads.py` (`91%`)
- Lower coverage modules (external services / Tesseract skipped on Windows host): `services/ocr.py` (`53%` on host without Tesseract), `core/database.py` (`52%`), `services/embeddings.py` (`68%` — Gemini HTTP client), `services/llm.py` (`77%` — live HTTP error paths).

## Running `evaluate.py` with Your Full Dataset

1. Place your 20–30 sample documents in `backend/tests/samples/` (remove all real personal data).
2. Add a matching `<filename>.expected.json` next to each document (see `english_rent.docx.expected.json`):
   ```json
   {
     "language": "en",
     "expected_dates": ["2026-11-25", "15 days"],
     "expected_text": "Optional exact transcription for OCR character accuracy"
   }
   ```
3. Populate `backend/tests/samples/questions_template.json` with 30 questions (`document`, `question`, `expected_clause_no`, `lang`).
4. Run locally or inside Docker (recommended for OCR):
   ```bash
   cd backend
   python scripts/evaluate.py --samples-dir tests/samples --questions-file tests/samples/questions_template.json
   # With live Gemini LLM JSON validity & latency:
   python scripts/evaluate.py --use-llm
   ```

## Mobile Smoke Test Checklist (Run on 2 Real Android Phones)

- [ ] **Splash & consent (FR27):** Disclaimer visible, Telugu/English toggle works immediately.
- [ ] **Auth (FR1):** Register, wrong password shows rate-limited/error message, log in, token persists across restart.
- [ ] **Upload (FR3, FR4):** Upload PDF/DOCX, take 2+ photos combined into one PDF, reject > 15 MB or unsupported file type.
- [ ] **Processing (FR4, FR5):** Shows step progress, OCR confidence %, warning below 70%, Devanagari/Sanskrit best-effort notice for `hi`/`sa`.
- [ ] **Summary & Reading Level (FR6, FR11, FR22):** Switch EN ↔ TE and Simple ↔ Detailed; verify red clause count and disclaimer.
- [ ] **Clause review & Glossary (FR8, FR16, FR17):** Red clauses listed first with color + icon + word; tap clause highlights explanation; underlined legal term opens Glossary sheet.
- [ ] **Cited Chat & Voice (FR9, FR10, FR19):** Ask question, tap citation chip, verify abstention for unrelated question, test thumbs up/down/report, test native inline Mic (EN & TE) and Read Aloud.
- [ ] **Deadlines & Reminders (FR12, FR13):** Confirm/edit date, enter base date for relative deadline, export `.ics`, verify 7d/1d/due-day notifications survive app force-close & phone reboot.
- [ ] **Next Steps, Legal Aid & Drafts (FR18, FR20, FR21):** Urgent red lawyer warning + `tel:15100` tap-to-call; generate/edit draft and share as text & PDF (verify Telugu PDF notice).
- [ ] **Compare & Timeline (FR24, FR25):** Compare two ready docs; open a case timeline by shared case name.
- [ ] **Offline Lite Mode (FR26):** Enable Airplane Mode; confirm last 20 cached summaries, glossary, rights cards, and checklists open with offline banner.
- [ ] **Accessibility (NFR7):** Test **Extra large** text size + **High contrast** + **TalkBack** swipe order across main screens.
- [ ] **Backup Failover:** Settings → tap **Server connection** 5 times → switch to Cloudflare Tunnel HTTPS URL and confirm `/api/v1/health` is online.
- [ ] **Delete Data (FR15):** Delete one document and confirm it disappears; delete test account and confirm login no longer works.

### Playwright Web Smoke Test (Optional)

A starter test lives at [mobile/e2e/smoke.spec.js](../mobile/e2e/smoke.spec.js). Playwright and Chromium are **not** installed in this workspace, so it was not executed here. To run it locally:

```bash
cd mobile
npm install -D @playwright/test
npx playwright install chromium
npx playwright test e2e/smoke.spec.js
```

---

## Usability Study Template (PRD Section 8)

Target: **at least 5 non-expert participants**, target **SUS ≥ 70**, **≥ 4 of 5** rating Telugu output understandable.

### Participant Header

| Field | Value |
| --- | --- |
| Participant ID | `P__` |
| Date | `____-__-__` |
| Primary language | English / Telugu / Both |
| Device model & Android version | |
| Prior legal-doc experience | None / Some / Frequent |

### Core Tasks (Measure Success & Time on Task)

| Task # | Instruction (read aloud) | Success (Y/N) | Time (sec) | Errors / Hints | Notes |
| --- | --- | --- | --- | --- | --- |
| T1 | Upload the sample rent agreement / notice and reach the Summary screen. | | | | |
| T2 | Find the **riskiest (red)** clause and explain why it is flagged. | | | | |
| T3 | Ask DigiLEx a question about the deposit or reply deadline and open the citation source. | | | | |
| T4 | Confirm a detected deadline and export it to the calendar (or enable reminders). | | | | |

### System Usability Scale (SUS) Questionnaire (1 = Strongly Disagree, 5 = Strongly Agree)

1. I think that I would like to use DigiLEx frequently. `[ 1 | 2 | 3 | 4 | 5 ]`
2. I found DigiLEx unnecessarily complex. `[ 1 | 2 | 3 | 4 | 5 ]`
3. I thought DigiLEx was easy to use. `[ 1 | 2 | 3 | 4 | 5 ]`
4. I think that I would need the support of a technical person to use DigiLEx. `[ 1 | 2 | 3 | 4 | 5 ]`
5. I found the various functions in DigiLEx were well integrated. `[ 1 | 2 | 3 | 4 | 5 ]`
6. I thought there was too much inconsistency in DigiLEx. `[ 1 | 2 | 3 | 4 | 5 ]`
7. I would imagine that most people would learn to use DigiLEx very quickly. `[ 1 | 2 | 3 | 4 | 5 ]`
8. I found DigiLEx very cumbersome to use. `[ 1 | 2 | 3 | 4 | 5 ]`
9. I felt very confident using DigiLEx. `[ 1 | 2 | 3 | 4 | 5 ]`
10. I needed to learn a lot of things before I could get going with DigiLEx. `[ 1 | 2 | 3 | 4 | 5 ]`

**Scoring:**
- Odd items (1, 3, 5, 7, 9): `score - 1`
- Even items (2, 4, 6, 8, 10): `5 - score`
- Sum all 10 adjusted values and multiply by **2.5** → SUS score (0–100; target **≥ 70**).

### Telugu Comprehension Rating

| Item | 1 (Confusing) – 5 (Very clear) | Problematic words / phrases |
| --- | --- | --- |
| Summary text | `[ 1 | 2 | 3 | 4 | 5 ]` | |
| Clause risk reasons | `[ 1 | 2 | 3 | 4 | 5 ]` | |
| Chat answer + citations | `[ 1 | 2 | 3 | 4 | 5 ]` | |
| Navigation & buttons | `[ 1 | 2 | 3 | 4 | 5 ]` | |

### Observation & Fix Log

| Issue Observed | Severity (High/Med/Low) | Screen | Fix Applied |
| --- | --- | --- | --- |
| | | | |
