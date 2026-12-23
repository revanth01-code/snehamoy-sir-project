import { createEvent, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../app/App";
import { apiClient, ApiClientError } from "../services/apiClient";
import type {
  AnalyzeProblemResponse,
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
    assumptions: ["ASSUMP_001"],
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
    assumptions: ["ASSUMP_001"],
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

describe("Rayleigh Wave AI Chatbot-First Frontend", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "getHealth").mockResolvedValue(MOCK_HEALTH);
    vi.spyOn(apiClient, "listEquations").mockResolvedValue(MOCK_EQUATIONS);
    vi.spyOn(apiClient, "listSymbols").mockResolvedValue(MOCK_SYMBOLS);
    vi.spyOn(apiClient, "getEquationStatus").mockImplementation(async (id) => ({
      equation_id: id,
      original_equation_number: id === "PAPER_EQ_006" ? "(6)" : "(18)",
      layer: "M1",
      verification_status: id === "PAPER_EQ_006" ? "verified" : "needs_review",
      review_status: id === "PAPER_EQ_006" ? "approved" : "human_review_required",
      in_m1_scope: true,
      executable: id === "PAPER_EQ_006",
      blocking_corrections:
        id === "PAPER_EQ_006"
          ? []
          : [
              {
                correction_id: "CORR_009",
                affected_record_id: "PAPER_EQ_013",
                record_type: "equation",
                verification_status: "needs_review",
                review_status: "human_review_required",
                reason: "F1 coefficient requires expert sign-off.",
              },
            ],
      reason:
        id === "PAPER_EQ_006"
          ? "Equation and all its dependencies are verified and within M1 scope."
          : "Blocked by unresolved/unapproved corrections in dependency closure: CORR_009.",
    }));
  });

  it("opens directly to the welcome screen and sends a conversational request", async () => {
    const analyzeSpy = vi.spyOn(apiClient, "analyzeProblem").mockResolvedValue({
      request_id: "r1",
      status: "accepted",
      classification: "DIRECT_PAPER",
      compatibility: {
        supported: true,
        evidence_equation_ids: ["PAPER_EQ_006"],
        incompatibility_reasons: [],
        required_assumption_changes: [],
      },
      parsed_equations: [],
      resolved_symbols: [
        { token: "B_{22}", status: "resolved", symbol_ids: ["B_ij"], reason: "" },
      ],
      missing_inputs: [],
      parameter_issues: [],
      missing_assumptions: [],
      blocking_corrections: [],
      limitations: [],
    });

    render(<App />);
    expect(screen.getByText("What would you like to derive in Medium 1?")).toBeInTheDocument();

    const input = screen.getByLabelText("Message Rayleigh Wave AI");
    fireEvent.change(input, {
      target: { value: "Derive M1 governing equation (6)" },
    });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: false });

    await waitFor(() => expect(analyzeSpy).toHaveBeenCalledTimes(1));
    expect(
      await screen.findByText(/Your mathematical input is validated and within Medium 1 scope/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Source Equations & Symbol Definitions/i)).toBeInTheDocument();
  });

  it("supports entering equations in the composer, picking paper equations, and resetting via New Chat", async () => {
    vi.spyOn(apiClient, "analyzeProblem").mockResolvedValue({
      request_id: "r2",
      status: "needs_input",
      classification: "DIRECT_PAPER",
      compatibility: {
        supported: true,
        evidence_equation_ids: ["PAPER_EQ_006"],
        incompatibility_reasons: [],
        required_assumption_changes: [],
      },
      parsed_equations: [],
      resolved_symbols: [],
      missing_inputs: [
        { symbol: "a", layer: "M1", expected_unit: "m^-1", reason: "Gradient parameter required" },
      ],
      parameter_issues: [],
      missing_assumptions: ["ASSUMP_001"],
      blocking_corrections: [],
      limitations: [],
    });

    render(<App />);

    // Add equation via MathLive/Raw LaTeX popover
    fireEvent.click(screen.getByRole("button", { name: "Σ Equation" }));
    fireEvent.click(screen.getByRole("button", { name: "Raw LaTeX" }));
    fireEvent.change(screen.getByLabelText("Compose equation raw LaTeX"), {
      target: { value: "B_{22} = 1" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Attach Equation to Message" }));

    // Open Paper Eq picker and select target Eq. (6)
    fireEvent.click(screen.getByRole("button", { name: "Paper Eq" }));
    expect(await screen.findByText("M1 y-direction governing equation")).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole("button", { name: "Set Target" })[0]);

    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText(/Missing Mathematical Parameters:/i)).toBeInTheDocument();

    // Follow-up: provide missing parameter in chat
    fireEvent.change(screen.getByLabelText("Value for a"), { target: { value: "0.5" } });
    fireEvent.click(screen.getByRole("button", { name: "Apply" }));
    expect(await screen.findByText("Provided parameter a = 0.5 (m^-1).")).toBeInTheDocument();

    // New Chat resets back to welcome screen
    fireEvent.click(screen.getAllByRole("button", { name: /\+ New Chat|New Chat/i })[0]);
    expect(screen.getByText("What would you like to derive in Medium 1?")).toBeInTheDocument();
  });

  it("handles multiple uploads (image + PDF), clipboard paste, unsupported files, and unavailable OCR", async () => {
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
          created_at: "2026-12-22T00:00:00Z",
          page_count: null,
          warnings: [],
        },
        {
          attachment_id: "att_pdf_1",
          original_filename: "paper.pdf",
          sanitized_filename: "paper.pdf",
          extension: ".pdf",
          mime_type: "application/pdf",
          size_bytes: 512,
          sha256: "def",
          kind: "document",
          status: "uploaded",
          created_at: "2026-12-22T00:00:00Z",
          page_count: 2,
          warnings: [],
        },
      ],
      rejected: [],
    });
    vi.spyOn(apiClient, "extractAttachment").mockImplementation(async (id) => ({
      attachment_id: id,
      status: "unavailable",
      provider: "unconfigured",
      extracted_text: null,
      candidates: [],
      warnings: [],
      requires_user_confirmation: true,
      message: "OCR service (Member 2) is not connected.",
    }));
    vi.spyOn(apiClient, "analyzeProblem").mockResolvedValue({
      request_id: "r3",
      status: "accepted",
      classification: "DIRECT_PAPER",
      compatibility: {
        supported: true,
        evidence_equation_ids: [],
        incompatibility_reasons: [],
        required_assumption_changes: [],
      },
      parsed_equations: [],
      resolved_symbols: [],
      missing_inputs: [],
      parameter_issues: [],
      missing_assumptions: [],
      blocking_corrections: [],
      limitations: [],
    });

    render(<App />);

    const fileInput = screen.getByLabelText("Upload attachments") as HTMLInputElement;
    const badFile = new File(["bad"], "bad.exe", { type: "application/octet-stream" });
    const imgFile = new File([new Uint8Array([137, 80, 78, 71])], "note.png", {
      type: "image/png",
    });
    const pdfFile = new File(["%PDF-1.4"], "paper.pdf", { type: "application/pdf" });

    fireEvent.change(fileInput, { target: { files: [badFile, imgFile, pdfFile] } });

    expect(await screen.findByText(/Unsupported format '\.exe'/i)).toBeInTheDocument();
    expect(await screen.findByText("note.png")).toBeInTheDocument();
    expect(await screen.findByText("paper.pdf")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(
      await screen.findByText(/Automatic equation extraction is currently unavailable/i),
    ).toBeInTheDocument();

    // Clipboard paste test
    const textarea = screen.getByLabelText("Message Rayleigh Wave AI");
    const pasteEvt = createEvent.paste(textarea);
    Object.defineProperty(pasteEvt, "clipboardData", {
      value: {
        items: [{ kind: "file", getAsFile: () => imgFile }],
      },
    });
    fireEvent(textarea, pasteEvt);
    await waitFor(() => expect(apiClient.uploadAttachments).toHaveBeenCalledTimes(2));
  });

  it("displays correction-blocked explanations and network error states honestly", async () => {
    const blockedResp: AnalyzeProblemResponse = {
      request_id: "r4",
      status: "blocked",
      classification: "DIRECT_PAPER",
      compatibility: {
        supported: true,
        evidence_equation_ids: ["PAPER_EQ_018"],
        incompatibility_reasons: [],
        required_assumption_changes: [],
      },
      parsed_equations: [],
      resolved_symbols: [],
      missing_inputs: [],
      parameter_issues: [],
      missing_assumptions: [],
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
      limitations: [],
    };
    vi.spyOn(apiClient, "analyzeProblem").mockResolvedValueOnce(blockedResp);

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /Check Eq\. \(18\) displacement solution/i }));

    expect(await screen.findByText(/Blocked by Unapproved Correction:/i)).toBeInTheDocument();
    expect(screen.getAllByText(/F1 coefficient requires domain-expert approval/i).length).toBeGreaterThanOrEqual(1);

    // Next message fails with network error
    vi.spyOn(apiClient, "analyzeProblem").mockRejectedValueOnce(
      new ApiClientError("Backend connection timed out", 0),
    );
    const input = screen.getByLabelText("Message Rayleigh Wave AI");
    fireEvent.change(input, { target: { value: "Try again" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await screen.findByText("Backend connection timed out")).toBeInTheDocument();
  });

  it("sends conversational M1 chat messages and clears context on New Conversation", async () => {
    vi.spyOn(apiClient, "sendChat").mockResolvedValue({
      conversation_id: "conv-123",
      turn_index: 2,
      assistant_message:
        "Validated derivation plan for PAPER_EQ_006 is ready (1 steps). Note: This is a validated execution plan, not an executed or mathematically verified derivation.",
      status: "ready_plan",
      clarification_questions: [],
      pending_extractions: [],
      plan: {
        plan_id: "plan-1",
        status: "ready",
        target_equation_id: "PAPER_EQ_006",
        ordered_equation_ids: ["PAPER_EQ_006"],
        steps: [
          {
            step_index: 1,
            step_id: "STEP_001",
            operation: "substitute",
            input_equation_ids: [],
            output_equation_id: "PAPER_EQ_006",
            required_symbols: ["u_2"],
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
      validation: { valid: true, enforced_status: "ready", errors: [] },
      execution_result: null,
      is_verified_derivation: false,
      ai_provider_status: "unconfigured",
      ocr_provider_status: "unconfigured",
      executor_status: "unavailable",
      context: {
        conversation_id: "conv-123",
        target_equation_id: "PAPER_EQ_006",
        confirmed_equations: [],
        confirmed_equation_ids: [],
        parameters: {},
        assumptions: [],
        pending_extractions: [],
      },
      limitations: [],
    });
    const resetSpy = vi.spyOn(apiClient, "resetChat").mockResolvedValue({
      conversation_id: "conv-123",
      cleared: true,
    });

    render(<App />);
    const input = await screen.findByLabelText("Chat message to M1 assistant");
    fireEvent.change(input, { target: { value: "Derive PAPER_EQ_006" } });
    fireEvent.click(screen.getByRole("button", { name: "Send to Assistant" }));

    expect(
      await screen.findByText("Validated Plan (Not Executed / Not Verified)"),
    ).toBeInTheDocument();
    expect(screen.getByText(/Ordered Derivation Plan \(1 steps\):/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "New Conversation" }));
    await waitFor(() => expect(resetSpy).toHaveBeenCalledWith("conv-123"));
  });
});
