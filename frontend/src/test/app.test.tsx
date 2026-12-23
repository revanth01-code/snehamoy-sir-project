import { createEvent, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../app/App";
import { apiClient, ApiClientError } from "../services/apiClient";
import type {
  AnalyzeProblemResponse,
  EquationRecord,
  HealthResponse,
  ModelInfoResponse,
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

const MOCK_MODEL_INFO: ModelInfoResponse = {
  paper_id: "pradhan_2023_nonlocal_rayleigh",
  title: "Nonlocal analysis of Rayleigh-type wave propagating in a gradient layered structure",
  authors: ["Pradhan et al."],
  publication_year: 2023,
  journal: "Waves in Random and Complex Media",
  doi: null,
  model_configuration: {
    geometry: "Two-layer half-space",
    number_of_layers: 2,
    layers: [],
  },
  materials: {},
  counts: { equations: 56, symbols: 93, assumptions: 16, corrections: 13 },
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
    latex: "u_2 = (D_{11} e^{-s_1 z})",
    symbols: ["u_2", "D_11", "s_1"],
    assumptions: ["ASSUMP_001"],
    dependencies: ["PAPER_EQ_013"],
    description: "M1 displacement solution (depends on CORR_009)",
    verification_status: "needs_review",
    source_latex: null,
    computational_latex: null,
    correction_reason: "Depends on F1-F5 verification",
    supporting_equations: [],
    review_status: "human_review_required",
    notes: null,
  },
  {
    id: "PAPER_EQ_049",
    original_equation_number: "(49)",
    source_page: 9,
    category: "dispersion_relation",
    layer: "interface",
    latex: "|\\Delta_{ij}| = 0",
    symbols: ["Delta_ij"],
    assumptions: [],
    dependencies: [],
    description: "Full 6x6 dispersion determinant",
    verification_status: "needs_review",
    source_latex: null,
    computational_latex: null,
    correction_reason: "Blocked by CORR_005",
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
    component_patterns: ["B_{22}", "B_{23}", "B_{33}", "B_{44}"],
    restrictions: null,
  },
];

describe("Rayleigh Wave AI Member 3 Frontend", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(apiClient, "getHealth").mockResolvedValue(MOCK_HEALTH);
    vi.spyOn(apiClient, "getModelInfo").mockResolvedValue(MOCK_MODEL_INFO);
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

  it("renders shell, navigates between libraries, and adds M1 equation to workspace", async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Backend: Connected")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Equation Library/i }));
    expect(await screen.findByText("M1 y-direction governing equation")).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole("button", { name: "+ Add to Input" })[0]);
    expect(screen.getByText("M1 Multimodal Research Composer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Symbol Library/i }));
    expect(await screen.findByText("M1 elastic coefficient")).toBeInTheDocument();
    expect(screen.getByText(/B_\{22\}, B_\{23\}/)).toBeInTheDocument();
  });

  it("submits to analyze endpoint and displays missing inputs, ambiguous symbols, and blocking corrections", async () => {
    const mockAnalysis: AnalyzeProblemResponse = {
      request_id: "req-1",
      status: "blocked",
      classification: "DIRECT_PAPER",
      compatibility: {
        supported: true,
        evidence_equation_ids: ["PAPER_EQ_018"],
        incompatibility_reasons: [],
        required_assumption_changes: [],
      },
      parsed_equations: [],
      resolved_symbols: [
        { token: "v", status: "ambiguous", symbol_ids: ["v_2", "v_3"], reason: "Multiple layers" },
      ],
      missing_inputs: [
        { symbol: "a", layer: "M1", expected_unit: "m^-1", reason: "Gradient parameter required." },
      ],
      parameter_issues: [],
      missing_assumptions: ["ASSUMP_001"],
      blocking_corrections: [
        {
          correction_id: "CORR_009",
          affected_record_id: "PAPER_EQ_013",
          record_type: "equation",
          verification_status: "needs_review",
          review_status: "human_review_required",
          reason: "F1 coefficient requires expert sign-off.",
        },
      ],
      limitations: ["Solver execution not yet implemented."],
    };

    const analyzeSpy = vi.spyOn(apiClient, "analyzeProblem").mockResolvedValue(mockAnalysis);

    render(<App />);
    await waitFor(() => expect(screen.getByText("Backend: Connected")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: /Analyze Input & Scope/i }));

    await waitFor(() => expect(analyzeSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/Status: blocked/i)).toBeInTheDocument();
    expect(screen.getByText(/Derivation Blocked by Unapproved\/Unresolved Corrections/i)).toBeInTheDocument();
    expect(screen.getAllByText(/CORR_009/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Gradient parameter required/i)).toBeInTheDocument();
    expect(screen.getAllByText(/ASSUMP_001/).length).toBeGreaterThanOrEqual(2);
  });

  it("validates unsupported file types and shows honest OCR unavailable state", async () => {
    vi.spyOn(apiClient, "uploadAttachments").mockResolvedValue({
      attachments: [
        {
          attachment_id: "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4",
          original_filename: "note.png",
          sanitized_filename: "note.png",
          extension: ".png",
          mime_type: "image/png",
          size_bytes: 128,
          sha256: "abc",
          kind: "image",
          status: "uploaded",
          created_at: "2026-12-22T00:00:00Z",
          page_count: null,
          warnings: [],
        },
      ],
      rejected: [],
    });
    vi.spyOn(apiClient, "extractAttachment").mockResolvedValue({
      attachment_id: "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4",
      status: "unavailable",
      provider: "unconfigured",
      extracted_text: null,
      candidates: [],
      warnings: [],
      requires_user_confirmation: true,
      message: "OCR service (Member 2) is not connected.",
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Backend: Connected")).toBeInTheDocument());

    const input = screen.getByLabelText("Upload attachments") as HTMLInputElement;
    const badFile = new File(["bad"], "malware.exe", { type: "application/octet-stream" });
    const goodFile = new File([new Uint8Array([137, 80, 78, 71])], "note.png", {
      type: "image/png",
    });

    fireEvent.change(input, { target: { files: [badFile, goodFile] } });

    expect(await screen.findByText(/Unsupported format '\.exe'/i)).toBeInTheDocument();
    expect(await screen.findByText("note.png")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Extract Equations" }));
    expect(await screen.findByText(/Extraction Service Unavailable/i)).toBeInTheDocument();
  });

  it("supports target selection status checks and dev OCR confirmation workflow", async () => {
    vi.spyOn(apiClient, "uploadAttachments").mockResolvedValue({
      attachments: [
        {
          attachment_id: "b1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4",
          original_filename: "pasted.png",
          sanitized_filename: "pasted.png",
          extension: ".png",
          mime_type: "image/png",
          size_bytes: 64,
          sha256: "def",
          kind: "image",
          status: "uploaded",
          created_at: "2026-12-22T00:00:00Z",
          page_count: null,
          warnings: [],
        },
      ],
      rejected: [],
    });
    vi.spyOn(apiClient, "extractAttachment").mockResolvedValue({
      attachment_id: "b1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4",
      status: "unavailable",
      provider: "unconfigured",
      extracted_text: null,
      candidates: [],
      warnings: [],
      requires_user_confirmation: true,
      message: "OCR unavailable.",
    });

    render(<App />);
    await waitFor(() => expect(screen.getByText("Backend: Connected")).toBeInTheDocument());

    // Select blocked M1 target Eq. (18)
    fireEvent.change(screen.getByLabelText("Select target equation"), {
      target: { value: "PAPER_EQ_018" },
    });
    expect(await screen.findByText(/Target Blocked by Correction Status/i)).toBeInTheDocument();

    // Enable dev fixtures and test clipboard paste + OCR confirmation
    fireEvent.click(screen.getByRole("button", { name: /Settings & Status/i }));
    fireEvent.click(screen.getByRole("button", { name: "Enable Fixtures" }));
    fireEvent.click(screen.getByRole("button", { name: /Research Workspace/i }));

    const dropRegion = screen.getByRole("region", {
      name: /File drop and clipboard paste area/i,
    });
    const pastedFile = new File([new Uint8Array([137, 80, 78, 71])], "pasted.png", {
      type: "image/png",
    });
    const pasteEvt = createEvent.paste(dropRegion);
    Object.defineProperty(pasteEvt, "clipboardData", {
      value: {
        items: [
          {
            kind: "file",
            getAsFile: () => pastedFile,
          },
        ],
      },
    });
    fireEvent(dropRegion, pasteEvt);

    expect(await screen.findByText("pasted.png")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Extract Equations" }));
    fireEvent.click(await screen.findByRole("button", { name: /Preview Dev-Only OCR Fixture/i }));
    fireEvent.click(await screen.findByRole("button", { name: /Confirm & Add 1 Equation/i }));

    expect(screen.getByText("Extracted (pasted.png)")).toBeInTheDocument();
  });

  it("handles backend network failures gracefully and supports dev-only derivation fixture", async () => {
    vi.spyOn(apiClient, "getHealth").mockRejectedValue(new ApiClientError("Connection refused", 0));

    render(<App />);
    expect(await screen.findByText(/Backend Unavailable:/i)).toBeInTheDocument();

    // Enable dev fixtures in Settings and preview DerivationViewer fixture
    fireEvent.click(screen.getByRole("button", { name: /Settings & Status/i }));
    fireEvent.click(screen.getByRole("button", { name: "Enable Fixtures" }));

    fireEvent.click(screen.getByRole("button", { name: /Research Workspace/i }));
    fireEvent.click(screen.getByRole("button", { name: /Load Dev Fixture/i }));

    expect(
      await screen.findByText(/Development-Only UI Fixture \(Non-Production\)/i),
    ).toBeInTheDocument();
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
