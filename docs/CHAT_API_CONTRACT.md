# Conversational Chat API Contract (`POST /api/v1/chat`)

**Status:** Active (M1-First Conversational Integration)  
**Branch:** `integration/m1-chatbot`

---

## 1. Endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/chat` | Multi-turn M1 conversational planning, extraction confirmation, and (when wired) execution |
| `DELETE` | `/api/v1/chat/{conversation_id}` | Clear server-side mathematical context for a conversation |

---

## 2. Request Contract (`ChatRequest`)

```json
{
  "conversation_id": "optional-uuid",
  "new_conversation": false,
  "message": "Derive PAPER_EQ_006",
  "equations": [
    { "input_format": "latex", "expression": "B_{ij} = B'_{ij} e^{az}", "source": "user_supplied" }
  ],
  "target_equation_id": null,
  "parameters": {
    "a": { "value": 0.1, "unit": "1/m", "layer": "M1", "symbolic": false, "source": "user_supplied" }
  },
  "assumptions": ["ASM_006"],
  "attachment_ids": [],
  "confirm_extraction_ids": [],
  "reject_extraction_ids": []
}
```

---

## 3. Response Contract (`ChatResponse`)

- `status`: `"ready_plan" | "needs_clarification" | "needs_confirmation" | "blocked" | "not_implemented" | "invalid" | "executed_verified" | "executed_unverified"`
- `is_verified_derivation`: `false` unless `SymbolicExecutorProtocol.execute_plan()` ran and returned `verified: true`.
- `plan`: Full `DerivationPlan` from `DerivationPlanner.plan_and_validate()`.
- `validation`: Independent `ValidationResult` from `PlanValidator.validate()`.
- `ai_provider_status`, `ocr_provider_status`, `executor_status`: Honest provider availability indicators (`"unconfigured"` / `"unavailable"` / `"ready"`).
- `context`: `ChatContextSnapshot` with accumulated `target_equation_id`, `confirmed_equations`, `parameters`, `assumptions`, and `pending_extractions`.

---

## 4. Frontend-Backend Context Authority (Phase A.1)
- The backend `ConversationStore` (`ChatContextSnapshot`) is the **single source of truth** for mathematical conversation context (`target_equation_id`, `confirmed_equations`, `confirmed_equation_ids`, `parameters`, `assumptions`, `pending_extractions`).
- The frontend (`App.tsx` + `chatService.ts`) owns only UI presentation state (`messages`, sidebar titles, `serverConversationId`, and `serverContext` mirror).
- Starting a new chat creates a fresh session (`serverConversationId: null`, `new_conversation: true`), and deleting a conversation calls `DELETE /api/v1/chat/{conversation_id}`.
