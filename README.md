# DigiLEx

Plain-language legal document explainer for Android, supporting English and Telugu with cited answers, clause risk flags, and deadline tracking.

> **Current status:** Phase 0 (project setup). Only the backend health endpoint, Docker setup, JavaScript mobile health-check screen, Capacitor Android project, and CI workflows exist. No product features are implemented yet.

> **Disclaimer:** DigiLEx provides legal information, not legal advice.

## Repository Structure

```text
DigiLEx/
  README.md
  AGENTS.md                 # standing rules for coding agents
  .agents/rules/            # topic rules (backend, mobile, security)
  docs/                     # PRD.md, API.md, TEST_PLAN.md, DEPLOYMENT.md
  docker-compose.yml        # local Postgres (pgvector) + backend
  .github/workflows/        # backend-ci.yml, build-apk.yml
  backend/                  # Python 3.11, FastAPI, Pydantic v2, pytest, ruff
    app/
      main.py
      core/                 # config, logging, errors
      api/                  # health route (feature routes start in Phase 1)
      models/  schemas/
      services/  jobs/  data/
    tests/
    alembic/
    Dockerfile  pyproject.toml  requirements.txt  .env.example
  mobile/                   # React 18, Vite, JavaScript (ES2022), Tailwind, Capacitor
    src/
      pages/  components/  features/  api/  i18n/  store/
    android/                # Capacitor Android project
    capacitor.config.js  eslint.config.js  package.json  .env.example
```

`backend/` and `mobile/` are independent and share nothing at build time. Their only contract is `docs/API.md` and FastAPI's OpenAPI schema.

---

## 15-Minute Quickstart

### Prerequisites

- **Git**
- **Docker Desktop** (recommended for local Postgres + backend with Tesseract OCR)
- **Python 3.11** (if running the backend without Docker)
- **Node.js 20+** and **npm**
- **Java 21** + **Android Studio / Android SDK** (only needed to build the APK locally; GitHub Actions builds debug APKs automatically)

### 1. Clone and configure environment files

```powershell
git clone https://github.com/yaswanth8297/DigiLEx.git
cd DigiLEx
Copy-Item backend\.env.example backend\.env
Copy-Item mobile\.env.example mobile\.env
```

Never commit `.env` files or Android keystores.

### 2. Run the backend

**Option A — Docker Compose (recommended; includes pgvector + Tesseract):**

```powershell
docker compose up --build
```

**Option B — Local Python virtual environment:**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify the health endpoint:

```powershell
curl http://localhost:8000/api/v1/health
```

Expected response:

```json
{
  "status": "ok",
  "version": "0.1.0",
  "time": "2026-12-20T13:30:00Z"
}
```

Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

### 3. Run backend lint and tests

```powershell
cd backend
ruff check .
pytest
```

### 4. Run the mobile app in a browser

```powershell
cd mobile
npm install
npm run dev
```

Open `http://localhost:5173`. Toggle between **English** and **తెలుగు** to verify `react-i18next`. If the backend takes more than 5 seconds to respond, the screen switches to the **Waking up the server** state.

Run mobile ESLint and production build:

```powershell
cd mobile
npm run lint
npm run build
```

> **Note on HTTPS:** Production builds (`npm run build`) require `VITE_API_BASE_URL` to use `https://`. Loopback HTTP URLs (`localhost`, `127.0.0.1`, `10.0.2.2`) are allowed only during `npm run dev`.

### 5. Build the Android debug APK

Make sure `JAVA_HOME` points to **JDK 21** and `ANDROID_HOME` points to your Android SDK.

```powershell
cd mobile
$env:VITE_API_BASE_URL = "https://your-service.onrender.com"
npm run build
npx cap sync android
cd android
.\gradlew.bat assembleDebug
```

The debug APK is written to:

`mobile/android/app/build/outputs/apk/debug/app-debug.apk`

On macOS/Linux, use `./gradlew assembleDebug`.

---

## CI Workflows

- `.github/workflows/backend-ci.yml`: runs `ruff check .` and `pytest` on Python 3.11.
- `.github/workflows/build-apk.yml`: runs `npm run lint`, `npm run build`, `npx cap sync android`, builds the debug APK, and uploads `digilex-debug-apk` as a workflow artifact.

Deployment workflows are intentionally not added yet (Phase 6). See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for the deployment skeleton and checklist.
