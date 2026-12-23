import type {
  ChatContextSnapshot,
  ChatResponsePayload,
  DerivationResultContract,
} from "./api";

export interface ChatEquationItem {
  localId: string;
  latex: string;
  inputFormat: "latex" | "plain";
  sourceLabel?: string;
}

export interface ChatAttachmentSummary {
  attachmentId: string;
  filename: string;
  mimeType: string;
  sizeBytes: number;
  kind: "image" | "document";
  previewUrl?: string;
  pageCount?: number | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  createdAt: string;
  text: string;
  equations?: ChatEquationItem[];
  attachments?: ChatAttachmentSummary[];
  targetEquationId?: string;
  chatResponse?: ChatResponsePayload | null;
  derivation?: DerivationResultContract | null;
  error?: string | null;
  isLoading?: boolean;
}

export interface Conversation {
  id: string;
  serverConversationId: string | null;
  title: string;
  createdAt: string;
  updatedAt: string;
  messages: ChatMessage[];
  serverContext: ChatContextSnapshot | null;
}
