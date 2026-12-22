# API Contracts

## Phase 1 Root Endpoints
- `GET /`: Returns basic application metadata (`name`, `version`, `environment`, `status`).
- `GET /health`: Returns minimal application health status.

## Phase 3 Versioned Endpoints (`/api/v1`)
- `GET /api/v1/health`: Returns service health and loaded knowledge-base equation count.
- `GET /api/v1/model-info`: Returns foundation paper metadata, layer descriptions, material models, and knowledge-base entity counts.
- `GET /api/v1/knowledge/equations`: Lists or searches registered equations (`q`, `category`, `layer` query parameters).
- `GET /api/v1/knowledge/symbols`: Lists or searches registered symbols (`q`, `layer` query parameters).
- `POST /api/v1/problems/analyze`: Executes the deterministic Phase 3 pipeline (normalize -> parse -> extract/resolve symbols -> classify scope -> validate parameters/assumptions -> enforce correction-status blocking). Returns `accepted`, `needs_input`, `ambiguous`, `unsupported`, `blocked`, or `failed`.

*Solver endpoints (`/api/v1/problems/derive`, `/api/v1/problems/solve`, `/api/v1/problems/validate`) are deferred to Phase 4.*
