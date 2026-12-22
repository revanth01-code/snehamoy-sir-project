# Multimodal Input & Attachment Contract (Member 3)

This document defines the HTTP contracts implemented in `backend/app/api/v1_routes.py` and `backend/app/schemas/attachments.py` for multimodal file handling, OCR/vision extraction handoff (Member 2), and target-equation status checks.

## 1. Supported Attachment Formats & Security Rules
- **Images:** `.jpg`, `.jpeg`, `.png`, `.webp` (validated via magic bytes + MIME type).
- **Documents:** `.pdf` (validated via `%PDF-` header, EOF check, active JS/Launch rejection, configurable page limit), `.txt` / `.md` (strict UTF-8, no null bytes), `.docx` (OOXML ZIP check, `word/document.xml` required, macro/`vbaProject.bin` rejection, uncompressed size and compression-ratio zip-bomb guards).
- **Limits (configurable via `RAYLEIGH_*` env vars in `backend/app/config.py`):**
  - `attachment_max_file_size_bytes`: `10485760` (10 MB default)
  - `attachment_max_files_per_request`: `10`
  - `attachment_max_pdf_pages`: `25`
  - `attachment_max_docx_uncompressed_bytes`: `26214400` (25 MB)
  - `attachment_ttl_seconds`: `3600` (automatic temporary storage cleanup)

## 2. Attachment Endpoints
### `POST /api/v1/attachments`
- **Request:** `multipart/form-data` with field `files` (one or more files).
- **Response (`AttachmentUploadResponse`):**
  - `attachments`: list of `AttachmentUploadItem` (`attachment_id`, `original_filename`, `sanitized_filename`, `extension`, `mime_type`, `size_bytes`, `sha256`, `kind`, `status`, `created_at`, `page_count`, `warnings`).
  - `rejected`: list of `{ filename, reason }`.

### `GET /api/v1/attachments/{attachment_id}/preview`
- Serves validated image attachments (`kind == "image"`) with `X-Content-Type-Options: nosniff`. Returns `400` for non-image documents and `404` if missing/expired.

### `DELETE /api/v1/attachments/{attachment_id}`
- Deletes the stored attachment payload and metadata JSON.

## 3. Member 2 Extraction Interface
### `POST /api/v1/attachments/{attachment_id}/extract`
- **Backend Hook:** `ExtractionProvider` protocol in `backend/app/services/extraction_service.py` (injected via `get_extraction_provider_dep`).
- **Default Behavior:** Returns `status: "unavailable"`, `provider: "unconfigured"`, `candidates: []`, `requires_user_confirmation: true`.
- **Response (`ExtractionResponse`):**
  - `attachment_id`, `status` (`"unavailable" | "completed" | "failed"`), `provider`, `extracted_text`, `candidates[]` (`candidate_id`, `latex`, `confidence`, `source_page`, `source_region`, `ambiguous_symbols`, `warnings`, `requires_confirmation`), `warnings`, `requires_user_confirmation`, `message`.

## 4. Target Equation Status Endpoint
### `GET /api/v1/knowledge/equations/{equation_id}/status`
- Dynamically evaluates `in_m1_scope` (`eq.layer == "M1"`), `executable`, and `blocking_corrections` via `KnowledgeRegistry.get_blocking_corrections([equation_id])`.

## 5. Shared Derivation Result Contract (Frontend Ready for Members 1 & 2)
Defined in `frontend/src/types/api.ts` as `DerivationResultContract`:
- `status`: `"completed" | "partial" | "blocked" | "needs_input" | "unsupported" | "inconclusive" | "unavailable"`
- `initial_equations`, `supporting_equations`, `assumptions`, `steps[]` (`step_index`, `operation`, `input_latex`, `output_latex`, `operation_arguments`, `source_equation_ids`, `assumptions`, `domain_restrictions`, `verification_status`, `correction_ids`), `final_equation_latex`, `verification_checks[]`, `blocking_corrections[]`, `warnings[]`, `message`.
