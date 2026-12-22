# DigiLEx System Architecture Diagram

```mermaid
flowchart LR
  subgraph Client["Android Mobile App (mobile/)"]
    UI["React 18 + Vite + Tailwind + Capacitor 7"]
    IDB["IndexedDB (Dexie): last 20 summaries, glossary, rights"]
    Native["Native Plugins: Camera, Speech, TTS, Notifications, Share"]
    UI --> IDB
    UI --> Native
  end

  subgraph Backend["FastAPI Backend (backend/ · Docker on Render)"]
    API["REST API /api/v1 (JWT, CORS, rate limit)"]
    Jobs["Background Pipeline (OCR, Language, PII Mask, Clauses, Dates, Analysis)"]
    RAG["Hybrid RAG (pgvector + Postgres FTS + Citation Check)"]
    LLM["LLMProvider Interface (Cache, Queue, Retries, Fallback)"]
    API --> Jobs
    API --> RAG
    Jobs --> LLM
    RAG --> LLM
  end

  subgraph Data["Managed Free-Tier Services"]
    DB[("Supabase / Neon Postgres + pgvector")]
    S3[("Private S3 Storage (R2 / Supabase)")]
    Gemini["Gemini API (Primary LLM + Embeddings)"]
    Fallback["OpenAI-Compatible Fallback LLM"]
  end

  subgraph Ops["CI/CD & Operations"]
    GHA["GitHub Actions (backend-ci, deploy-backend, build-apk)"]
    Monitor["UptimeRobot (5-min /api/v1/health ping)"]
    Tunnel["Laptop Docker + Cloudflare Tunnel (Demo Backup)"]
  end

  UI -- "HTTPS JSON / Signed URLs" --> API
  Jobs --> DB
  Jobs --> S3
  RAG --> DB
  API --> DB
  API --> S3
  LLM -- "Masked text only" --> Gemini
  LLM -. "Fallback on failure" .-> Fallback
  GHA --> Backend
  GHA --> Client
  Monitor --> API
  UI -. "Hidden 5-tap failover" .-> Tunnel
```
