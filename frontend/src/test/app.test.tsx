import { createEvent, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../app/App";
import { apiClient, ApiClientError } from "../services/apiClient";
import type {
  ChatResponsePayload,
  EquationRecord,
  HealthResponse,
  SymbolRecord,
} from "../types/api";

vi.mock("mathlive", () => ({}));

const MOCK_HEALTH: HealthResponse = {
  status: "ok",
  knowledge_base_ready: true,
  components: {
    api: "ready",
    knowledge_base: "loaded (56 equations)",
    ai_model: "unconfigured",
    ocr_extraction: "unconfigured",
  },
};

const MOCK_EQUATIONS: EquationRecord[] = [
  {
    id: "PAPER_EQ_006",
    original_equation_number: "(6)",
    source_page: 4,
    category: "governing_equation",
    layer: "M1",
    latex: "B_{22} \\frac{\\partial^2 u_2}{\\partial y^2} = 0",
    symbols: ["B_ij", "u_2"],
    assumptions: ["ASM_001"],
    dependencies: ["PAPER_EQ_001"],
    description: "M1 y-direction governing equation",
    verification_status: "verified",
    source_latex: null,
    computational_latex: null,
    correction_reason: null,
    supporting_equations: [],
    review_status: "approved",
    notes: null,
  },
  {
    id: "PAPER_EQ_018",
    original_equation_number: "(18)",
    source_page: 5,
    category: "displacement_solution",
    layer: "M1",
    latex: "u_2 = D_{11} e^{-s_1 z}",
    symbols: ["u_2", "D_11", "s_1"],
    assumptions: ["ASM_001"],
    dependencies: ["PAPER_EQ_013"],
    description: "M1 displacement solution",
    verification_status: "needs_review",
    source_latex: null,
    computational_latex: null,
    correction_reason: "Depends on F1-F5 verification",
    supporting_equations: [],
    review_status: "human_review_required",
    notes: null,
  },
];

const MOCK_SYMBOLS: SymbolRecord[] = [
  {
    id: "B_ij",
    canonical_symbol: "B_{ij}",
    latex: "B_{ij}",
    description: "M1 elastic coefficient",
    physical_meaning: "Stiffness",
    mathematical_type: "tensor_component",
    unit: "Pa",
    layer: "M1",
    role: "material_parameter",
    equations: ["PAPER_EQ_006"],
    component_patterns: ["B_{22}", "B_{23}"],
    restrictions: null,
  },
];

function makeChatResponse(overrides: Partial<ChatResponsePayload> = {}): ChatResponsePayload {
  const convId = overrides.conversation_id ?? "server-conv-1";
  return {
    conversation_id: convId,
    turn_index: overrides.turn_index ?? 1,
    assistant_message:
      overrides.assistant_message ??
      "Validated derivation plan for PAPER_EQ_006 is ready (1 steps). Note: This is a validated execution plan, not an executed or mathematically verified derivation.",
    status: overrides.status ?? "ready_plan",
    clarification_questions: overrides.clarification_questions ?? [],
    pending_extractions: overrides.pending_extractions ?? [],
    plan: overrides.plan ?? {
      plan_id: "plan-1",
      status: "ready",
      target_equation_id: "PAPER_EQ_006",
      ordered_equation_ids: ["PAPER_EQ_006"],
      steps: [
        {
          step_id: "step-1",
          step_index: 1,
          operation: "derive_target",
          input_equation_ids: ["PAPER_EQ_001"],
          output_equation_id: "PAPER_EQ_006",
          required_symbols: ["a"],
          required_assumptions: ["ASM_001"],
          latex_preference: "latex",
          provenance: {
            original_equation_number: "(6)",
            source_page: 4,
            layer: "M1",
            verification_status: "verified",
            parent_step_ids: [],
          },
        },
      ],
      layers_involved: ["M1"],
      unimplemented_layers: [],
      missing_dependencies: [],
      missing_inputs: [],
      missing_assumptions: [],
      parameter_issues: [],
      blocking_corrections: [],
      rejection_reasons: [],
      is_verified_derivation: false,
    },
    validation: overrides.validation ?? {
      valid: true,
      enforced_status: "ready",
      errors: [],
    },
    execution_result: overrides.execution_result ?? null,
    is_verified_derivation: overrides.is_verified_derivation ?? false,
    ai_provider_status: overrides.ai_provider_status ?? "unconfigured",
    ocr_provider_status: overrides.ocr_provider_status ?? "unconfigured",
    executor_status: overrides.executor_status ?? "unavailable",
    context: overrides.context ?? {
      conversation_id: convId,
      target_equation_id: "PAPER_EQ_006",
      confirmed_equations: [],
      confirmed_equation_ids: ["PAPER_EQ_006"],
      parameters: {},
      assumptions: [],
      pending_extractions: [],
    },
    limitations: overrides.limitations ?? [
      "Symbolic plan execution is not yet wired to Member 1's engine; returning a validated derivation plan only (not executed or verified).",
    ],
  };
}

describe("Rayleigh Wave AI Unified Chatbot Frontend", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "getHealth").mockResolvedValue(MOCK_HEALTH);
    vi.spyOn(apiClient, "listEquations").mockResolvedValue(MOCK_EQUATIONS);
    vi.spyOn(apiClient, "listSymbols").mockResolvedValue(MOCK_SYMBOLS);
    vi.spyOn(apiClient, "resetChat").mockResolvedValue({
      conversation_id: "server-conv-1",
      cleared: true,
    });
  });

  it("sends message via POST /api/v1/chat, shows honest unexecuted plan, and retains context on follow-up", async () => {
    const sendSpy = vi
      .spyOn(apiClient, "sendChat")
      .mockResolvedValueOnce(
        makeChatResponse({
          status: "needs_clarification",
          assistant_message:
            "I identified the derivation path to PAPER_EQ_006, but I need a few more details.",
          clarification_questions: ["Please provide values for: a (m^-1)."],
          plan: {
            ...makeChatResponse().plan!,
            status: "incomplete",
            missing_inputs: [
              { symbol: "a", layer: "M1", expected_unit: "m^-1", reason: "Gradient parameter required" },
            ],
            missing_assumptions: ["ASM_001"],
          },
        }),
      )
      .mockResolvedValueOnce(makeChatResponse({ turn_index: 2 }));

    render(<App />);
    expect(screen.getByText("What would you like to derive in Medium 1?")).toBeInTheDocument();

    const input = screen.getByLabelText("Message Rayleigh Wave AI");
    fireEvent.change(input, { target: { value: "Derive PAPER_EQ_006" } });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: false });

    await waitFor(() => expect(sendSpy).toHaveBeenCalledTimes(1));
    expect(sendSpy.mock.calls[0][0].new_conversation).toBe(true);
    expect(await screen.findByText(/Missing Mathematical Parameters:/i)).toBeInTheDocument();

    // Follow-up turn provides missing parameter and retains server conversation_id
    fireEvent.change(screen.getByLabelText("Value for a"), { target: { value: "0.5" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply" }));

    await waitFor(() => expect(sendSpy).toHaveBeenCalledTimes(2));
    expect(sendSpy.mock.calls[1][0].conversation_id).toBe("server-conv-1");
    expect(sendSpy.mock.calls[1][0].new_conversation).toBe(false);
    expect(sendSpy.mock.calls[1][0].parameters?.a?.value).toBe(0.5);
    expect(await screen.findByText(/Validated Plan \(Not Executed\)/i)).toBeInTheDocument();
  }, 15000);

  it("handles extracted equation confirmation, multi-file uploads, clipboard paste, and unsupported files", async () => {
    vi.spyOn(apiClient, "uploadAttachments").mockResolvedValue({
      attachments: [
        {
          attachment_id: "att_img_1",
          original_filename: "note.png",
          sanitized_filename: "note.png",
          extension: ".png",
          mime_type: "image/png",
          size_bytes: 120,
          sha256: "abc",
          kind: "image",
          status: "uploaded",
          created_at: "2026-12-23T00:00:00Z",
          page_count: null,
          warnings: [],
        },
      ],
      rejected: [],
    });

    const sendSpy = vi
      .spyOn(apiClient, "sendChat")
      .mockResolvedValueOnce(
        makeChatResponse({
          status: "needs_confirmation",
          assistant_message: "Please confirm the extracted equation before planning.",
          pending_extractions: [
            {
              attachment_id: "att_img_1",
              candidate_id: "cand_1",
              latex: "B_{22} = 1",
              confidence: 0.91,
              ambiguous_symbols: ["B_{22}"],
              warnings: [],
              requires_confirmation: true,
            },
          ],
          plan: null,
        }),
      )
      .mockResolvedValueOnce(makeChatResponse({ turn_index: 2 }));

    render(<App />);

    const fileInput = screen.getByLabelText("Upload attachments") as HTMLInputElement;
    const badFile = new File(["bad"], "bad.exe", { type: "application/octet-stream" });
    const imgFile = new File([new Uint8Array([137, 80, 78, 71])], "note.png", {
      type: "image/png",
    });

    fireEvent.change(fileInput, { target: { files: [badFile, imgFile] } });
    expect(await screen.findByText(/Unsupported format '\.exe'/i)).toBeInTheDocument();
    expect(await screen.findByText("note.png")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText(/Extracted Equations Pending Confirmation:/i)).toBeInTheDocument();
    expect(sendSpy.mock.calls[0][0].attachment_ids).toEqual(["att_img_1"]);

    fireEvent.click(screen.getByRole("button", { name: "Confirm Equation" }));
    await waitFor(() => expect(sendSpy).toHaveBeenCalledTimes(2));
    expect(sendSpy.mock.calls[1][0].confirm_extraction_ids).toEqual(["cand_1"]);

    // Clipboard paste test
    const textarea = screen.getByLabelText("Message Rayleigh Wave AI");
    const pasteEvt = createEvent.paste(textarea);
    Object.defineProperty(pasteEvt, "clipboardData", {
      value: { items: [{ kind: "file", getAsFile: () => imgFile }] },
    });
    fireEvent(textarea, pasteEvt);
    await waitFor(() => expect(apiClient.uploadAttachments).toHaveBeenCalledTimes(2));
  });

  it("keeps separate conversations isolated and resets context cleanly on New Chat", async () => {
    const sendSpy = vi
      .spyOn(apiClient, "sendChat")
      .mockResolvedValueOnce(
        makeChatResponse({
          conversation_id: "conv-A",
          assistant_message: "Response in Conversation A.",
        }),
      )
      .mockResolvedValueOnce(
        makeChatResponse({
          conversation_id: "conv-B",
          assistant_message: "Response in Conversation B.",
        }),
      );

    render(<App />);
    const input = screen.getByLabelText("Message Rayleigh Wave AI");
    fireEvent.change(input, { target: { value: "Derive Eq. (6) in A" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Response in Conversation A.")).toBeInTheDocument();

    // Start New Chat -> resets to welcome screen and starts fresh server session
    fireEvent.click(screen.getAllByRole("button", { name: /\+ New Chat|New Chat/i })[0]);
    expect(screen.getByText("What would you like to derive in Medium 1?")).toBeInTheDocument();

    const inputB = screen.getByLabelText("Message Rayleigh Wave AI");
    fireEvent.change(inputB, { target: { value: "Derive Eq. (6) in B" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Response in Conversation B.")).toBeInTheDocument();

    expect(sendSpy.mock.calls[1][0].new_conversation).toBe(true);
    expect(sendSpy.mock.calls[1][0].conversation_id).toBeNull();

    // Switch back to Conversation A in sidebar
    fireEvent.click(screen.getByRole("button", { name: /^Derive Eq\. \(6\) in A$/i }));
    expect(screen.getByText("Response in Conversation A.")).toBeInTheDocument();
  });

  it("renders correction-blocked, unsupported M2, and network error states honestly", async () => {
    vi.spyOn(apiClient, "sendChat")
      .mockResolvedValueOnce(
        makeChatResponse({
          status: "blocked",
          assistant_message: "Derivation for PAPER_EQ_018 is blocked by CORR_009.",
          plan: {
            ...makeChatResponse().plan!,
            status: "blocked",
            target_equation_id: "PAPER_EQ_018",
            blocking_corrections: [
              {
                correction_id: "CORR_009",
                affected_record_id: "PAPER_EQ_013",
                record_type: "equation",
                verification_status: "needs_review",
                review_status: "human_review_required",
                reason: "F1 coefficient requires domain-expert approval.",
              },
            ],
          },
        }),
      )
      .mockResolvedValueOnce(
        makeChatResponse({
          status: "not_implemented",
          assistant_message: "PAPER_EQ_049 requires M2 which is disabled in M1 prototype.",
          plan: {
            ...makeChatResponse().plan!,
            status: "not_implemented",
            target_equation_id: "PAPER_EQ_049",
            unimplemented_layers: ["M2", "interface"],
          },
        }),
      )
      .mockRejectedValueOnce(new ApiClientError("Backend connection timed out", 0));

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /Check Eq\. \(18\) displacement solution/i }));
    expect(await screen.findByText(/Blocked by Unapproved Correction:/i)).toBeInTheDocument();

    const input = screen.getByLabelText("Message Rayleigh Wave AI");
    fireEvent.change(input, { target: { value: "Derive PAPER_EQ_049" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText(/Outside M1 Scope/i)).toBeInTheDocument();

    fireEvent.change(input, { target: { value: "Retry" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Backend connection timed out")).toBeInTheDocument();
  });
});
