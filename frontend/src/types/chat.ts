import type {
  AnalyzeProblemResponse,
  AttachmentUploadItem,
  DerivationResultContract,
  EquationStatusResponse,
  ExtractionResponse,
  ParameterInputPayload,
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
  targetStatus?: EquationStatusResponse | null;
  analysis?: AnalyzeProblemResponse | null;
  extractionResults?: Array<{
    attachment: AttachmentUploadItem;
    extraction: ExtractionResponse;
  }>;
  derivation?: DerivationResultContract | null;
  error?: string | null;
  isLoading?: boolean;
}

export interface ConversationContextState {
  confirmedEquations: ChatEquationItem[];
  parameters: Record<string, ParameterInputPayload>;
  assumptions: string[];
  activeTargetEquationId: string | null;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messages: ChatMessage[];
  context: ConversationContextState;
}
