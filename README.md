# DigiLEx README

Plain-language legal document explainer for Android, supporting **English and Telugu** with cited Q&A, clause risk flags, deadline reminders, drafts, legal aid contacts, document comparison, case timelines, and offline lite mode.

> **Disclaimer:** DigiLEx provides legal information, not legal advice.

> **Status:** **v1 is complete** and tagged as `v1-final` (live Render backend at `https://digilex-api.onrender.com/api/v1/health` with Supabase Postgres `pgvector` and private S3 storage). **v2** (public home page, lawyer module, admin portal, and “Civic Clarity” redesign) is currently in specification and housekeeping (**R0**); v2 features are planned in [`docs/V2_SPEC.md`](docs/V2_SPEC.md) and are not yet implemented.

## Repository Structure

```text
DigiLEx/
  README.md
  AGENTS.md                 # standing rules for coding agents
  render.yaml               # free-tier Render Docker Blueprint
  docker-compose.yml        # local Postgres (pgvector) + backend
  docs/
    PRD.md                  # source of truth (F, FR, NFR + v2 IDs L, A, H, D)
    V2_SPEC.md              # DigiLEx v2 specification and prompt sequence
    DESIGN_SYSTEM.md        # "Civic Clarity" v2 palette, typography, layouts & components
    API.md                  # generated OpenAPI contract
    DEPLOYMENT.md           # free-tier deploy + presentation-day guide
    TEST_PLAN.md            # measured evaluation + usability template
    COMPLIANCE.md           # FR/NFR matrix + Part C final review checklist
    diagrams/               # Mermaid architecture, ER, and sequence diagrams
  .github/workflows/
    backend-ci.yml          # ruff + pytest + coverage
    deploy-backend.yml      # tests + Render deploy hook on main
    build-apk.yml           # debug APK (PR/main), signed release APK (v* tag)
  backend/                  # Python 3.11, FastAPI, SQLAlchemy 2, Alembic, Tesseract
    app/                    # api, core, models, schemas, services, jobs, prompts
    data/                   # bilingual glossary, rights, checklists, legal aid, laws
    scripts/                # seed_content.py, ingest_laws.py, evaluate.py, generate_api_docs.py
    tests/                  # unit, API, integration, samples
    Dockerfile  start.sh  requirements.txt  .env.example
  mobile/                   # React 18, Vite, JavaScript (ES2022), Tailwind, Capacitor 7
    src/                    # pages, components, features, api, i18n, store
    e2e/                    # opt-in Playwright web smoke test
    android/                # Capacitor Android project
    capacitor.config.js  eslint.config.js  package.json  .env.example
```

`backend/` and `mobile/` are completely independent and communicate only over HTTPS matching `docs/API.md`.

---

## 15-Minute Quickstart

### Prerequisites
- **Git**, **Docker Desktop** (includes Postgres + `pgvector` + Tesseract `eng/tel/hin/san`)
- **Node.js 20+** and **npm**
- **Java 21** + **Android SDK** (only for local APK builds; GitHub Actions builds APKs automatically)

### 1. Clone and configure env files (first time only)

```powershell
git clone https://github.com/yaswanth8297/DigiLEx.git
cd DigiLEx
Copy-Item backend\.env.example backend\.env
Copy-Item mobile\.env.example mobile\.env
```
Add your `GEMINI_API_KEY` to `backend\.env` (never commit `.env` or keystores).

### 2. Run the backend (Docker Compose)

```powershell
docker compose up -d --build
```
Verify:
```powershell
curl http://localhost:8000/api/v1/health
```
Interactive OpenAPI docs: `http://localhost:8000/docs`.

Seed curated content and sample laws once:
```powershell
docker exec digilex-backend python scripts/seed_content.py
docker exec digilex-backend python scripts/ingest_laws.py
```

### 3. Run backend lint, tests, coverage & evaluation

```powershell
cd backend
ruff check app tests scripts
pytest --cov=app --cov-report=term-missing
python scripts/evaluate.py
```

### 4. Run the mobile app in a browser

```powershell
cd mobile
npm install
npm run dev
```
Open `http://localhost:5173`. Run lint and build:
```powershell
npm run lint
$env:VITE_API_BASE_URL = "https://digilex-api.onrender.com"
npm run build
```

> **HTTPS rule:** Production builds (`npm run build`) require an `https://` `VITE_API_BASE_URL`. Loopback HTTP is allowed only during `npm run dev`.

### 5. Build the Android APK (local JDK 21 or GitHub Actions)

```powershell
cd mobile
$env:VITE_API_BASE_URL = "https://digilex-api.onrender.com"
npm run build
npx cap sync android
cd android
.\gradlew.bat assembleDebug
```
Output: `mobile/android/app/build/outputs/apk/debug/app-debug.apk`.
For signed release APKs via GitHub Actions on a `v*` tag, see [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

## Documentation
- [`docs/PRD.md`](docs/PRD.md) — v1 and v2 requirements (`F`, `FR`, `NFR`, `L`, `A`, `H`, `D`)
- [`docs/V2_SPEC.md`](docs/V2_SPEC.md) — DigiLEx v2 specification (citizen, lawyer, admin, redesign)
- [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) — “Civic Clarity” tokens, typography, layouts and components
- [`docs/API.md`](docs/API.md) — generated REST API contract
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) — free-tier deployment, UptimeRobot, Cloudflare Tunnel backup
- [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md) — test results, coverage, mobile checklist, SUS study template
- [`docs/COMPLIANCE.md`](docs/COMPLIANCE.md) — FR/NFR compliance matrix, known limitations, final review checklist
