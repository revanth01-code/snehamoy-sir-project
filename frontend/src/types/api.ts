export type ProblemStatus =
  | "accepted"
  | "needs_input"
  | "ambiguous"
  | "unsupported"
  | "blocked"
  | "completed"
  | "failed";

export type ScopeClassification =
  | "DIRECT_PAPER"
  | "PAPER_DERIVED"
  | "FRAMEWORK_COMPATIBLE"
  | "SPECIAL_CASE"
  | "AMBIGUOUS"
  | "OUT_OF_SCOPE";

export interface HealthResponse {
  status: string;
  app?: string;
  version?: string;
  environment?: string;
  knowledge_base_ready?: boolean;
  components?: {
    api: string;
    knowledge_base: string;
    ai_model: string;
    ocr_extraction?: string;
  };
}

export interface LayerMetadata {
  id: string;
  name: string;
  thickness: string;
  material_description: string;
}

export interface ModelInfoResponse {
  paper_id: string;
  title: string;
  authors: string[];
  publication_year: number;
  journal: string;
  doi: string | null;
  model_configuration: {
    geometry: string;
    number_of_layers: number;
    layers: LayerMetadata[];
  };
  materials: Record<
    string,
    {
      layer_id: string;
      material_model: string;
      nonlocal_parameters: string[];
    }
  >;
  counts: {
    equations: number;
    symbols: number;
    assumptions: number;
    corrections: number;
  };
}

export interface EquationRecord {
  id: string;
  original_equation_number: string;
  source_page: number;
  category: string;
  layer: string | null;
  latex: string;
  symbols: string[];
  assumptions: string[];
  dependencies: string[];
  description: string;
  verification_status: string;
  source_latex: string | null;
  computational_latex: string | null;
  correction_reason: string | null;
  supporting_equations: string[];
  review_status: string | null;
  notes: string | null;
}

export interface SymbolRecord {
  id: string;
  canonical_symbol: string;
  latex: string;
  description: string;
  physical_meaning: string;
  mathematical_type: string;
  unit: string;
  layer: string;
  role: string;
  equations: string[];
  component_patterns: string[];
  restrictions: string | null;
}

export interface EquationInputPayload {
  input_format: "latex" | "plain";
  expression: string;
}

export interface ParameterInputPayload {
  value: number | string | null;
  unit: string | null;
  layer: string | null;
  symbolic: boolean;
  source: string;
}

export interface ModelSelectionPayload {
  upper_medium: string | null;
  lower_medium: string | null;
  locality: string | null;
  grading: string | null;
}

export interface AnalyzeProblemRequest {
  problem: {
    description: string;
    equations: EquationInputPayload[];
    task: string;
    requested_outputs: string[];
  };
  model: ModelSelectionPayload;
  parameters: Record<string, ParameterInputPayload>;
  assumptions: string[];
  conditions: string[];
}

export interface ParsedEquationSummary {
  raw_expression: string;
  normalized_expression: string;
  input_format: string;
  is_equality: boolean;
  has_derivatives: boolean;
  has_determinant: boolean;
  extracted_tokens: string[];
}

export interface ResolvedSymbolInfo {
  token: string;
  status: string;
  symbol_ids: string[];
  reason: string;
}

export interface MissingInputInfo {
  symbol: string;
  layer: string;
  expected_unit: string;
  reason: string;
}

export interface ParameterValidationIssue {
  symbol: string;
  issue: string;
}

export interface BlockingCorrectionInfo {
  correction_id: string | null;
  affected_record_id: string;
  record_type: string;
  verification_status: string;
  review_status: string | null;
  reason: string;
}

export interface AnalyzeProblemResponse {
  request_id: string;
  status: ProblemStatus;
  classification: ScopeClassification;
  compatibility: {
    supported: boolean;
    evidence_equation_ids: string[];
    incompatibility_reasons: string[];
    required_assumption_changes: string[];
  };
  parsed_equations: ParsedEquationSummary[];
  resolved_symbols: ResolvedSymbolInfo[];
  missing_inputs: MissingInputInfo[];
  parameter_issues: ParameterValidationIssue[];
  missing_assumptions: string[];
  blocking_corrections: BlockingCorrectionInfo[];
  limitations: string[];
}

export interface EquationStatusResponse {
  equation_id: string;
  original_equation_number: string;
  layer: string | null;
  verification_status: string;
  review_status: string | null;
  in_m1_scope: boolean;
  executable: boolean;
  blocking_corrections: BlockingCorrectionInfo[];
  reason: string;
}

export interface AttachmentUploadItem {
  attachment_id: string;
  original_filename: string;
  sanitized_filename: string;
  extension: string;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  kind: "image" | "document";
  status: "uploaded";
  created_at: string;
  page_count: number | null;
  warnings: string[];
}

export interface RejectedAttachmentItem {
  filename: string;
  reason: string;
}

export interface AttachmentUploadResponse {
  attachments: AttachmentUploadItem[];
  rejected: RejectedAttachmentItem[];
}

export interface ExtractedEquationCandidate {
  candidate_id: string;
  latex: string;
  confidence: number | null;
  source_page: number | null;
  source_region: string | null;
  ambiguous_symbols: string[];
  warnings: string[];
  requires_confirmation: boolean;
}

export interface ExtractionResponse {
  attachment_id: string;
  status: "unavailable" | "completed" | "failed";
  provider: string;
  extracted_text: string | null;
  candidates: ExtractedEquationCandidate[];
  warnings: string[];
  requires_user_confirmation: boolean;
  message: string;
}

export interface ChatEquationInputPayload {
  input_format: "latex" | "plain";
  expression: string;
  source?: string;
}

export interface PendingExtractionItem {
  attachment_id: string;
  candidate_id: string;
  latex: string;
  confidence: number | null;
  ambiguous_symbols: string[];
  warnings: string[];
  requires_confirmation: boolean;
}

export interface PlannedDerivationStep {
  step_index: number;
  step_id: string;
  operation: string;
  input_equation_ids: string[];
  output_equation_id: string;
  required_symbols: string[];
  required_assumptions: string[];
  latex_preference: "computational_latex" | "latex";
  provenance: {
    original_equation_number: string;
    source_page: number;
    layer: string | null;
    verification_status: string;
    parent_step_ids: string[];
  };
}

export interface DerivationPlanContract {
  plan_id: string;
  status: "ready" | "incomplete" | "blocked" | "invalid" | "not_implemented";
  target_equation_id: string;
  ordered_equation_ids: string[];
  steps: PlannedDerivationStep[];
  layers_involved: string[];
  unimplemented_layers: string[];
  missing_dependencies: string[];
  missing_inputs: MissingInputInfo[];
  missing_assumptions: string[];
  parameter_issues: ParameterValidationIssue[];
  blocking_corrections: BlockingCorrectionInfo[];
  rejection_reasons: string[];
  is_verified_derivation: boolean;
}

export interface ValidationResultContract {
  valid: boolean;
  enforced_status: string;
  errors: string[];
}

export interface ChatContextSnapshot {
  conversation_id: string;
  target_equation_id: string | null;
  confirmed_equations: string[];
  confirmed_equation_ids: string[];
  parameters: Record<string, ParameterInputPayload>;
  assumptions: string[];
  pending_extractions: PendingExtractionItem[];
}

export interface ChatRequestPayload {
  conversation_id?: string | null;
  new_conversation?: boolean;
  message: string;
  equations?: ChatEquationInputPayload[];
  target_equation_id?: string | null;
  parameters?: Record<string, ParameterInputPayload>;
  assumptions?: string[];
  attachment_ids?: string[];
  confirm_extraction_ids?: string[];
  reject_extraction_ids?: string[];
}

export interface ChatResponsePayload {
  conversation_id: string;
  turn_index: number;
  assistant_message: string;
  status: string;
  clarification_questions: string[];
  pending_extractions: PendingExtractionItem[];
  plan: DerivationPlanContract | null;
  validation: ValidationResultContract | null;
  execution_result: {
    plan_id: string;
    success: boolean;
    final_equation_id: string;
    final_latex: string | null;
    verified: boolean;
    error_message: string | null;
  } | null;
  is_verified_derivation: boolean;
  ai_provider_status: string;
  ocr_provider_status: string;
  executor_status: string;
  context: ChatContextSnapshot;
  limitations: string[];
}

export interface DerivationStepContract {
  step_index: number;
  operation: string;
  description?: string;
  input_latex: string;
  output_latex: string;
  operation_arguments: Record<string, string>;
  source_equation_ids: string[];
  assumptions: string[];
  domain_restrictions: string[];
  verification_status: string;
  correction_ids: string[];
}

export interface VerificationCheckContract {
  check_name: string;
  status: "equivalent" | "not_equivalent" | "inconclusive" | "passed" | "failed";
  difference_latex?: string | null;
  details: string;
}

export interface DerivationResultContract {
  status:
    | "completed"
    | "partial"
    | "blocked"
    | "needs_input"
    | "unsupported"
    | "inconclusive"
    | "unavailable";
  is_development_fixture?: boolean;
  target_equation_id?: string | null;
  target_description?: string;
  initial_equations: Array<{ id?: string; label: string; latex: string }>;
  supporting_equations: Array<{ id: string; equation_number: string; latex: string; source_page?: number }>;
  assumptions: string[];
  steps: DerivationStepContract[];
  final_equation_latex: string | null;
  verification_checks: VerificationCheckContract[];
  blocking_corrections: BlockingCorrectionInfo[];
  warnings: string[];
  message: string;
}
