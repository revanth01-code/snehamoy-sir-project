# Frontend Architecture — Rayleigh Wave AI (Member 3)

## Overview
The frontend is a React 18 + TypeScript + Vite single-page research interface focused on **Medium 1 (M1)** of Pradhan et al. (2023) — Equations `(1)`–`(18)`. It is strictly data-driven: all equations, symbols, scope classifications, missing-input checks, and correction-blocking states are retrieved from the FastAPI backend.

## Directory Structure
- `frontend/src/types/api.ts`: Typed request/response interfaces matching `/api/v1/*` and the shared `DerivationResultContract`.
- `frontend/src/services/apiClient.ts`: Environment-configured (`VITE_API_BASE_URL`) HTTP + XHR client with `AbortController` timeout/cancellation, retry support, structured `ApiClientError`, and multipart upload progress reporting.
- `frontend/src/utils/KatexRenderer.tsx`: Safe KaTeX renderer (`trust: false`, raw-LaTeX fallback).
- `frontend/src/app/App.tsx` & `App.css`: Application shell with responsive sidebar navigation, dark/light theme support, live backend/AI/OCR status badges, and 5 views:
  1. `WorkspacePage` (`Research Workspace`)
  2. `EquationLibrary` (`Equation Library`)
  3. `SymbolLibrary` (`Symbol Library`)
  4. `VerificationCorrectionPanel` + `DerivationViewer` (`Verification & Corrections`)
  5. `SettingsPanel` (`Settings & Status`)
- `frontend/src/components/equation_editor/`:
  - `EquationEditor.tsx`: MathLive `<math-field>` visual editor + raw LaTeX mode + quick-insert math palette.
  - `MultiEquationEditor.tsx`: Add, edit, format-switch (`latex`/`plain`), reorder, and remove multiple equations.
- `frontend/src/components/attachments/AttachmentDropzone.tsx`: File picker, drag-and-drop, clipboard image paste, thumbnail/document badges, upload progress, retry, removal, and client-side format/size validation.
- `frontend/src/components/extraction/ExtractedEquationReview.tsx`: Review & MathLive correction workflow for OCR candidates, treating extracted text as untrusted data and requiring explicit user confirmation.
- `frontend/src/components/workspace/`:
  - `TargetSelector.tsx`: Dynamic target selection (paper equation, natural language, custom LaTeX) backed by `GET /api/v1/knowledge/equations/{id}/status`.
  - `ParameterAssumptionEditor.tsx`: User-supplied parameters (never defaulted to zero) and explicit assumptions.
- `frontend/src/components/scope_status/`:
  - `AnalysisResultPanel.tsx`: Displays `POST /api/v1/problems/analyze` results.
  - `VerificationCorrectionPanel.tsx`: Displays `verified` vs `needs_review` records and `source_latex` vs `computational_latex`.
- `frontend/src/components/derivation_viewer/DerivationViewer.tsx`: Expandable step-by-step derivation trace, verification results, and honest unavailable/blocked states.
- `frontend/src/fixtures/devFixtures.ts`: Explicitly labelled non-production UI fixtures, disabled by default and gated behind Settings.

## State & Data Flow
1. `App.tsx` loads `/api/v1/health`, `/api/v1/model-info`, `/api/v1/knowledge/equations`, and `/api/v1/knowledge/symbols` on mount.
2. Users compose multimodal inputs (NL instructions, MathLive equations, KB equations, parameters, assumptions, and uploaded files) in `WorkspacePage`.
3. `Analyze Input & Scope` calls `POST /api/v1/problems/analyze` and renders deterministic scope, symbol, missing-input, and correction-blocking feedback.
4. `Extract Equations` calls `POST /api/v1/attachments/{id}/extract`; when Member 2 OCR is unconfigured, the UI displays an honest `unavailable` status.
