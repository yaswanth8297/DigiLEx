# DigiLEx Sequence Diagrams

## 1. Document Processing Pipeline (Upload → Summary & Risks)

```mermaid
sequenceDiagram
  actor User
  participant App as Mobile App (Capacitor)
  participant API as FastAPI /api/v1
  participant S3 as Private S3 Storage
  participant DB as Postgres + pgvector
  participant Worker as Background Job Runner
  participant OCR as PyPDF/DOCX/Tesseract
  participant LLM as Gemini / Fallback LLM

  User->>App: Capture photos or pick PDF/DOCX
  App->>API: POST /documents (Bearer JWT, file <= 15 MB)
  API->>API: Validate MIME, magic bytes, size
  API->>S3: Upload private file
  API->>DB: Insert documents (uploaded) + jobs (queued)
  API-->>App: 202 Accepted { document_id, job_id }
  App->>API: Poll GET /documents/{id} (step progress)

  Worker->>OCR: Extract text / run OCR (eng, tel, hin, san)
  Worker->>Worker: Detect language & script
  Worker->>Worker: Mask PII (names, phone, Aadhaar, PAN, email)
  Worker->>DB: Save document_pages + reversible PII map
  Worker->>Worker: Segment clauses (keep page numbers)
  Worker->>DB: Save clauses + embeddings (vector 1024)
  Worker->>Worker: Detect dates & relative deadlines
  Worker->>DB: Save deadlines
  Worker->>LLM: Analyze masked text (summary, fields, risks JSON)
  LLM-->>Worker: Validated JSON (retry once if invalid)
  Worker->>DB: Save analyses + mark document ready
  App->>API: GET /documents/{id}/analysis?lang=&reading_level=
  API->>DB: Fetch analysis & restore PII for display
  API-->>App: Summary, fields, red-first clauses + disclaimer
```

## 2. Cited Question Answering (RAG with Verification)

```mermaid
sequenceDiagram
  actor User
  participant App as Mobile App (Capacitor)
  participant API as FastAPI /api/v1
  participant DB as Postgres + pgvector
  participant LLM as Gemini / Fallback LLM

  User->>App: Ask question (text or native voice STT)
  App->>API: POST /documents/{id}/chat { question, lang }
  API->>API: Verify document ownership & mask PII in question
  API->>DB: Hybrid search (pgvector cosine + Postgres FTS) on clauses & law_chunks
  DB-->>API: Top 6 reranked passages [S1..S6]
  alt Weak retrieval (no relevant passage)
    API->>DB: Save abstention message (sources=[])
    API-->>App: "I could not find this in the document." + disclaimer
  else Relevant passages found
    API->>LLM: Prompt with [S1..S6] treated strictly as data
    LLM-->>API: JSON { found, answer, cited_source_ids }
    API->>API: Verify every cited source ID exists in [S1..S6]
    API->>DB: Save user & assistant messages with sources_json
    API-->>App: Restored answer + citation chips + disclaimer
  end
  User->>App: Tap citation chip or feedback (up/down/report)
  App->>API: POST /messages/{id}/feedback
```
