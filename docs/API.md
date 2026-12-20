# DigiLEx API Contract

> **Status:** Phase 0 skeleton. Full OpenAPI export and endpoint documentation will be generated from FastAPI starting in Phase 1.

Base path: `/api/v1`

## Error Shape

All error responses follow one JSON format:

```json
{
  "error": {
    "code": "string",
    "message": "string"
  }
}
```

## Phase 0 Endpoints

### `GET /api/v1/health`

Liveness check used by hosting, UptimeRobot, and the mobile startup screen.

**Response `200 OK`**

```json
{
  "status": "ok",
  "version": "0.1.0",
  "time": "2026-12-20T13:30:00Z"
}
```
