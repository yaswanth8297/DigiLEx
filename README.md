# DigiLEx README

Plain-language legal document explainer for web and Android, supporting **English and Telugu** across three role-based modules (**citizen**, **verified lawyer**, and web-only **admin**) using the **“Civic Clarity”** design system.

> **Disclaimer:** DigiLEx provides legal information, not legal advice.

> **Status:** **v1** is tagged as `v1-final` (live Render backend at `https://digilex-api.onrender.com/api/v1/health` with Supabase Postgres `pgvector` and private S3 storage). **v2 (R0–R13)** is implemented across branches `v2/R0`–`v2/R13`: public home page with login-then-continue (`H1–H9`), citizen bento redesign (`D1–D5`), lawyer case workspace & pre-trial brief (`L1–L16`), web-only admin portal with TOTP 2FA & append-only audit logs (`A1–A13`), Vercel web deployment & CI guards, permission matrix (`119` OpenAPI routes), `89.72%` backend coverage, and Playwright EN/TE E2E + axe audits. See [`docs/COMPLIANCE_V2.md`](docs/COMPLIANCE_V2.md) for known limitations (`L17`, real-phone TalkBack/Telugu PDF checks, and live LLM eval).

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
    TEST_PLAN.md              # measured evaluation + usability template
    COMPLIANCE.md             # v1 FR/NFR compliance matrix + final review checklist
    COMPLIANCE_V2.md          # v2 L/A/H/D compliance, security, bundle & dependency audit
    diagrams/                 # Mermaid architecture, ER, and sequence diagrams
  .github/workflows/
    backend-ci.yml            # ruff + audit-completeness + pytest (>=70% coverage)
    web-ci.yml                # ESLint + web build (VITE_ENABLE_ADMIN=true)
    deploy-backend.yml        # tests + Render deploy hook on main
    build-apk.yml             # debug/release APK (forces VITE_ENABLE_ADMIN=false + marker check)
  backend/                    # Python 3.11, FastAPI, SQLAlchemy 2, Alembic, Tesseract
    app/                      # api, core, models, schemas, services, jobs, prompts
    data/                     # bilingual glossary, rights, checklists, legal aid, laws
    scripts/                  # seed_content.py, seed_demo.py, ingest_laws.py, create_admin.py, evaluate*.py
    tests/                    # unit, API, permission matrix, integration, samples
    Dockerfile  start.sh  requirements.txt  .env.example
  mobile/                     # React 18, Vite, JavaScript (ES2022), Tailwind, Capacitor 7
    src/                      # pages, components, admin (lazy web-only), layouts, features, api, i18n
    e2e/                      # Playwright auth-routing + EN/TE axe a11y + Fast-3G perf tests
    android/                  # Capacitor Android project
    vercel.json  playwright.config.js  capacitor.config.js  eslint.config.js  package.json  .env.example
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

Seed curated content, sample laws, and (optionally) presentation demo accounts:
```powershell
docker exec digilex-backend python scripts/seed_content.py
docker exec digilex-backend python scripts/ingest_laws.py
# Optional demo data (never creates an admin):
docker exec -e DEMO_SEED=true -e DEMO_PASSWORD="<10+-char-password>" digilex-backend python scripts/seed_demo.py
```

### 3. Run backend lint, tests, coverage & evaluation

```powershell
cd backend
ruff check .
pytest --cov=app --cov-report=term-missing --cov-fail-under=70
python scripts/evaluate.py
python scripts/evaluate_brief.py
```

### 4. Run the web & mobile app in a browser

```powershell
cd mobile
npm install
$env:VITE_ENABLE_ADMIN = "true"   # optional: enables lazy /admin portal on web
npm run dev
```
Open `http://localhost:5173`. Run lint, E2E/axe tests, and builds:
```powershell
npm run lint
npm run test:e2e
$env:VITE_API_BASE_URL = "https://digilex-api.onrender.com"
$env:VITE_ENABLE_ADMIN = "false"  # APK builds must always disable admin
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
- [`docs/COMPLIANCE.md`](docs/COMPLIANCE.md) — v1 FR/NFR compliance matrix, known limitations, final review checklist
- [`docs/COMPLIANCE_V2.md`](docs/COMPLIANCE_V2.md) — v2 L/A/H/D compliance, security, dependency & bundle audit
