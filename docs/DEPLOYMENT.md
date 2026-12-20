# DigiLEx Deployment Guide

> **Status:** Phase 0 skeleton. Deployment workflows (`render.yaml`, `deploy-backend.yml`, signed release APK) will be completed in Phase 6 (PRD Prompt 11).

## Environments

| Environment | Purpose | Backend URL |
| --- | --- | --- |
| `local` | Development via Docker Compose or local Python venv | `http://localhost:8000` (emulator: `http://10.0.2.2:8000`) |
| `prod` | Hosted free-tier deployment for review and demo | `https://<service>.onrender.com` (HTTPS only) |

## Free-tier Services (PRD Section 10)

### 1. Backend — Render (Docker web service)
- Root directory: `backend/`
- Dockerfile path: `backend/Dockerfile`
- Health check path: `/api/v1/health`
- Environment variables: copy keys from `backend/.env.example` (never commit secrets).

### 2. Database — Neon or Supabase Postgres (with `pgvector`)
- Enable the `vector` extension (`CREATE EXTENSION IF NOT EXISTS vector;`).
- Set `DATABASE_URL` in Render environment variables.
- Note: free-tier databases may pause when idle; open/ping the day before review.

### 3. File Storage — Supabase Storage or Cloudflare R2
- Create a private bucket for uploaded documents.
- Access files only via short-lived signed URLs from the backend.

### 4. Keep-Warm Monitoring — UptimeRobot
- Create an HTTP(S) monitor targeting `https://<service>.onrender.com/api/v1/health`.
- Ping interval: every 5 minutes to reduce cold starts on Render free tier.

### 5. Mobile APK Distribution
- Debug APK builds run in GitHub Actions (`.github/workflows/build-apk.yml`) and upload an artifact.
- Release signing keystore (to be configured in Phase 6) must stay outside the repository (GitHub Secrets only).

### 6. Backup Backend (Presentation Day)
- Run the same Docker image locally via `docker compose up --build`.
- Expose with a Cloudflare Tunnel or ngrok HTTPS URL.
- Switch the app to the backup URL (hidden settings switch to be added in Phase 6).

## Presentation-Day Checklist (PRD Section 10)

- [ ] Final APK installed on two phones, with one spare phone fully charged.
- [ ] Day before: run every demo flow once to wake the database and warm the server.
- [ ] One hour before: check `/api/v1/health`, UptimeRobot, and the LLM key quota.
- [ ] Laptop backend and tunnel running as standby; switch tested.
- [ ] Mobile hotspot ready; do not rely on venue Wi-Fi.
- [ ] Demo uses only sample or public documents (one Telugu and one English example).
- [ ] Screen recording of the full demo saved on phone and laptop.
