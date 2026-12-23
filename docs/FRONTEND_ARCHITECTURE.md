# Frontend Architecture — Rayleigh Wave AI (Chatbot-First, Member 3)

## Overview
The frontend is a **chatbot-first** React 18 + TypeScript + Vite conversational mathematical assistant scoped to **Medium 1 (M1)** of Pradhan et al. (2023) — Equations `(1)`–`(18)`. Users interact through a single unified chat interface rather than a multi-page research dashboard.

## Directory Structure
- `frontend/src/types/api.ts`: Typed request/response interfaces matching `/api/v1/*` and the shared `DerivationResultContract`.
- `frontend/src/types/chat.ts`: Frontend conversation state (`Conversation`, `ChatMessage`, `ConversationContextState`, `ChatEquationItem`, `ChatAttachmentSummary`).
- `frontend/src/services/apiClient.ts`: Environment-configured (`VITE_API_BASE_URL`) HTTP + XHR client with `AbortController` timeout/cancellation, retries, and upload progress.
- `frontend/src/services/chatService.ts`: Unified conversational adapter (`runChatTurn`, `clearServerConversation`) calling `POST /api/v1/chat` and `DELETE /api/v1/chat/{conversation_id}`, relying on backend `ChatContextSnapshot` as the authoritative mathematical context.
- `frontend/src/utils/KatexRenderer.tsx`: Safe KaTeX renderer (`trust: false`, raw-LaTeX fallback).
- `frontend/src/app/App.tsx` & `App.css`:
  - Collapsible conversation sidebar (`+ New Chat`, conversation switcher, delete, Settings trigger).
  - Minimal header (sidebar toggle, brand title, `Medium 1` pill, New Chat, Settings).
  - Central chat viewport switching between `WelcomeScreen` (0 messages) and the scrollable conversation stream.
- `frontend/src/components/chat/`:
  - `WelcomeScreen.tsx`: Clean "Rayleigh AI" welcome prompt, large `ChatComposer`, and M1 derivation suggestions.
  - `ChatComposer.tsx`: Unified composer supporting natural-language text (`Enter` to send, `Shift+Enter` for newline), drag-and-drop, clipboard image paste, file uploads with progress, expandable MathLive `EquationEditor` popover (`Σ Equation`), and optional `Paper Eq` picker modal.
  - `ChatMessageItem.tsx`: Conversational rendering of user messages (text, KaTeX equations, attachment chips) and assistant messages (natural-language explanations, inline `ExtractedEquationReview`, missing parameter/assumption quick-reply prompts, expandable correction details, contextual symbol definitions, and `DerivationViewer`).
  - `EquationPickerModal.tsx`: Optional modal for searching/inserting paper equations or selecting an M1 target equation.
  - `SettingsModal.tsx`: Minimal diagnostics & preferences modal (API URL, backend/AI/OCR status, dark theme, dev-only fixture toggle).
- Reused modular components: `EquationEditor.tsx`, `ExtractedEquationReview.tsx`, `DerivationViewer.tsx`, and `fixtures/devFixtures.ts` (explicitly labelled non-production).

## Conversation Context & Storage Boundaries
- Conversation state is held in memory (`React` state) during the active session.
- Uploaded attachments are stored temporarily on the backend with UUID identifiers and TTL cleanup; raw uploaded document contents are never persisted in browser storage.
- New Chat creates a fresh `Conversation` with empty `confirmedEquations`, `parameters`, `assumptions`, and `activeTargetEquationId`, and aborts any in-flight request.
