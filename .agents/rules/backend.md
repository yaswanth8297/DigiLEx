# Backend rules

- Target Python 3.11, FastAPI, SQLAlchemy 2, Alembic, pytest, and ruff.
- Type hints everywhere; `ruff check` and `pytest` must pass.
- Mount all routes under `/api/v1`; validate inputs and outputs with Pydantic v2 schemas.
- Return errors using `{ "error": { "code", "message" } }`.
- Filter every document query by the authenticated user ID.
- Route all LLM calls through `LLMProvider`, validate JSON outputs, and cache by masked input hash.
- Mask personal data before any external AI call.
- Never log document text, tokens, or secrets.
