import { apiClient, ApiClientError } from "./apiClient";
import type {
  AnalyzeProblemRequest,
  AnalyzeProblemResponse,
  AttachmentUploadItem,
  EquationRecord,
  EquationStatusResponse,
  ExtractionResponse,
} from "../types/api";
import type { ChatEquationItem, ConversationContextState } from "../types/chat";

export interface SendChatTurnInput {
  userText: string;
  userEquations: ChatEquationItem[];
  uploadedAttachments: AttachmentUploadItem[];
  targetEquationId: string | null;
  context: ConversationContextState;
  allEquations: EquationRecord[];
  signal?: AbortSignal;
}

export interface ChatTurnResult {
  assistantText: string;
  analysis: AnalyzeProblemResponse | null;
  targetStatus: EquationStatusResponse | null;
  extractionResults: Array<{
    attachment: AttachmentUploadItem;
    extraction: ExtractionResponse;
  }>;
  updatedContext: ConversationContextState;
}

function formatHumanEquationRef(
  eqId: string,
  allEquations: EquationRecord[],
): string {
  const found = allEquations.find((e) => e.id === eqId);
  if (!found) return eqId;
  return `Eq. ${found.original_equation_number} (${found.description})`;
}

export function buildConversationalSummary(
  analysis: AnalyzeProblemResponse | null,
  targetStatus: EquationStatusResponse | null,
  extractionResults: Array<{ attachment: AttachmentUploadItem; extraction: ExtractionResponse }>,
  allEquations: EquationRecord[],
): string {
  const parts: string[] = [];

  if (extractionResults.length > 0) {
    const unavailable = extractionResults.filter((r) => r.extraction.status === "unavailable");
    const completed = extractionResults.filter((r) => r.extraction.status === "completed");
    if (completed.length > 0) {
      parts.push(
        `Extracted candidate mathematical expressions from ${completed.length} attachment(s). Please review and confirm them below before using them in a derivation.`,
      );
    }
    if (unavailable.length > 0) {
      parts.push(
        `Automatic equation extraction is currently unavailable for ${unavailable
          .map((u) => u.attachment.sanitized_filename)
          .join(", ")} because the OCR/vision service (Member 2) is not connected yet. Your attachment is preserved, and you can enter or edit equations directly using the MathLive equation editor.`,
      );
    }
  }

  if (targetStatus) {
    if (!targetStatus.in_m1_scope) {
      parts.push(
        `Target Eq. ${targetStatus.original_equation_number} belongs to ${
          targetStatus.layer ?? "another layer"
        }, which is outside the active Medium 1 (M1) prototype scope.`,
      );
    } else if (!targetStatus.executable) {
      parts.push(
        `Target Eq. ${targetStatus.original_equation_number} is currently blocked from automated derivation: ${targetStatus.reason}`,
      );
    } else {
      parts.push(
        `Target Eq. ${targetStatus.original_equation_number} is verified and within Medium 1 (M1) scope.`,
      );
    }
  }

  if (analysis) {
    const matchedRefs = analysis.compatibility.evidence_equation_ids.map((id) =>
      formatHumanEquationRef(id, allEquations),
    );

    if (analysis.status === "blocked") {
      parts.push(
        `This derivation cannot proceed because it depends on mathematical records that still require domain-expert review or approval. Expand the correction details below to inspect the exact dependencies.`,
      );
    } else if (analysis.status === "unsupported") {
      const reasons = analysis.compatibility.incompatibility_reasons.join(" ");
      parts.push(
        `Your request is outside the supported Medium 1 foundation-paper framework. ${reasons}`.trim(),
      );
    } else if (analysis.status === "ambiguous") {
      parts.push(
        `Some symbols or expressions in your message are ambiguous. Please clarify which layer or physical quantity you mean.`,
      );
    } else if (analysis.status === "needs_input") {
      const missingSyms = analysis.missing_inputs.map((m) => m.symbol);
      const missingAssump = analysis.missing_assumptions;
      const needed: string[] = [];
      if (missingSyms.length > 0) {
        needed.push(`parameters (${missingSyms.join(", ")})`);
      }
      if (missingAssump.length > 0) {
        needed.push(`assumptions (${missingAssump.join(", ")})`);
      }
      parts.push(
        `I matched your input${
          matchedRefs.length > 0 ? ` to ${matchedRefs.join(", ")}` : ""
        }, and need additional information before continuing: ${needed.join(" and ")}.`,
      );
    } else if (analysis.status === "accepted") {
      parts.push(
        `Your mathematical input is validated and within Medium 1 scope${
          matchedRefs.length > 0 ? ` (matched: ${matchedRefs.join(", ")})` : ""
        }. Full step-by-step derivation execution will run here once the Member 1 & Member 2 derivation service is connected.`,
      );
    } else if (analysis.status === "failed") {
      parts.push(
        analysis.compatibility.incompatibility_reasons.join(" ") ||
          "Could not parse the submitted mathematical expression.",
      );
    }
  }

  if (parts.length === 0) {
    return "Message received. Add a mathematical equation or ask a derivation question in Medium 1 to run validation.";
  }

  return parts.join("\n\n");
}

export async function runChatTurn(input: SendChatTurnInput): Promise<ChatTurnResult> {
  const {
    userText,
    userEquations,
    uploadedAttachments,
    targetEquationId,
    context,
    allEquations,
    signal,
  } = input;

  // Merge conversation context equations with newly submitted equations
  const mergedEquations: ChatEquationItem[] = [...context.confirmedEquations];
  for (const eq of userEquations) {
    if (eq.latex.trim() && !mergedEquations.some((m) => m.latex.trim() === eq.latex.trim())) {
      mergedEquations.push(eq);
    }
  }

  const effectiveTargetId = targetEquationId ?? context.activeTargetEquationId;

  // 1. Run attachment extraction when attachments were newly uploaded
  const extractionResults: Array<{
    attachment: AttachmentUploadItem;
    extraction: ExtractionResponse;
  }> = [];

  for (const att of uploadedAttachments) {
    try {
      const ext = await apiClient.extractAttachment(att.attachment_id, { signal });
      extractionResults.push({ attachment: att, extraction: ext });
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 0 && signal?.aborted) {
        throw err;
      }
      extractionResults.push({
        attachment: att,
        extraction: {
          attachment_id: att.attachment_id,
          status: "failed",
          provider: "unknown",
          extracted_text: null,
          candidates: [],
          warnings: [],
          requires_user_confirmation: true,
          message: err instanceof Error ? err.message : "Extraction request failed.",
        },
      });
    }
  }

  // 2. Check target equation status if a target is selected
  let targetStatus: EquationStatusResponse | null = null;
  if (effectiveTargetId) {
    try {
      targetStatus = await apiClient.getEquationStatus(effectiveTargetId, { signal });
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 0 && signal?.aborted) {
        throw err;
      }
    }
  }

  // 3. Call deterministic /api/v1/problems/analyze when we have equations, text, or a target
  let analysis: AnalyzeProblemResponse | null = null;
  const hasAnalyzableContent =
    userText.trim().length > 0 || mergedEquations.length > 0 || Boolean(effectiveTargetId);

  if (hasAnalyzableContent) {
    const payload: AnalyzeProblemRequest = {
      problem: {
        description: userText.trim(),
        equations: mergedEquations.map((eq) => ({
          input_format: eq.inputFormat,
          expression: eq.latex.trim(),
        })),
        task: "analyze",
        requested_outputs: effectiveTargetId ? [effectiveTargetId] : [],
      },
      model: {
        upper_medium: "nonlocal_fg_transversely_isotropic",
        lower_medium: null,
        locality: "nonlocal",
        grading: "exponential",
      },
      parameters: context.parameters,
      assumptions: context.assumptions,
      conditions: [],
    };
    analysis = await apiClient.analyzeProblem(payload, { signal });
  }

  const assistantText = buildConversationalSummary(
    analysis,
    targetStatus,
    extractionResults,
    allEquations,
  );

  return {
    assistantText,
    analysis,
    targetStatus,
    extractionResults,
    updatedContext: {
      ...context,
      confirmedEquations: mergedEquations,
      activeTargetEquationId: effectiveTargetId,
    },
  };
}
