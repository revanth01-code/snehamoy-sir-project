import { apiClient } from "./apiClient";
import type {
  AttachmentUploadItem,
  ChatRequestPayload,
  ChatResponsePayload,
  ParameterInputPayload,
} from "../types/api";
import type { ChatEquationItem } from "../types/chat";

export interface SendChatTurnInput {
  serverConversationId: string | null;
  userText: string;
  userEquations: ChatEquationItem[];
  uploadedAttachments: AttachmentUploadItem[];
  targetEquationId: string | null;
  parameters?: Record<string, ParameterInputPayload>;
  assumptions?: string[];
  confirmExtractionIds?: string[];
  rejectExtractionIds?: string[];
  signal?: AbortSignal;
}

export async function runChatTurn(input: SendChatTurnInput): Promise<ChatResponsePayload> {
  const payload: ChatRequestPayload = {
    conversation_id: input.serverConversationId,
    new_conversation: input.serverConversationId === null,
    message: input.userText.trim(),
    equations: input.userEquations
      .filter((eq) => eq.latex.trim().length > 0)
      .map((eq) => ({
        input_format: eq.inputFormat,
        expression: eq.latex.trim(),
        source: eq.sourceLabel ?? "user_supplied",
      })),
    target_equation_id: input.targetEquationId,
    parameters: input.parameters ?? {},
    assumptions: input.assumptions ?? [],
    attachment_ids: input.uploadedAttachments.map((a) => a.attachment_id),
    confirm_extraction_ids: input.confirmExtractionIds ?? [],
    reject_extraction_ids: input.rejectExtractionIds ?? [],
  };

  return apiClient.sendChat(payload, { signal: input.signal });
}

export async function clearServerConversation(
  serverConversationId: string | null,
): Promise<void> {
  if (!serverConversationId) return;
  try {
    await apiClient.resetChat(serverConversationId);
  } catch {
    // Best-effort cleanup; local state still resets cleanly
  }
}
