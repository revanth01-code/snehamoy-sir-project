import type { DerivationResultContract, ExtractionResponse } from "../types/api";

/**
 * Development-only UI fixtures for independent Member 3 testing while
 * Members 1 and 2 modules are still in progress.
 * NEVER used in production calculations.
 */
export function buildDevOcrFixture(attachmentId: string): ExtractionResponse {
  return {
    attachment_id: attachmentId,
    status: "completed",
    provider: "dev-fixture-non-production",
    extracted_text:
      "[DEV FIXTURE] Handwritten note excerpt: Nonlocal constitutive stress-strain relation for upper layer M1.",
    candidates: [
      {
        candidate_id: "dev_cand_1",
        latex: String.raw`\sigma_{22} - \varepsilon_1^2 \nabla^2 \sigma_{22} = B_{22} e_{22} + B_{23} e_{33}`,
        confidence: 0.91,
        source_page: 1,
        source_region: "region_1",
        ambiguous_symbols: [String.raw`\varepsilon_1`],
        warnings: ["Development-only fixture: verify subscript and nonlocal parameter."],
        requires_confirmation: true,
      },
    ],
    warnings: ["Development-only fixture active. Not produced by Member 2 OCR model."],
    requires_user_confirmation: true,
    message: "Development fixture loaded for confirmation workflow testing.",
  };
}

export const DEV_DERIVATION_FIXTURE: DerivationResultContract = {
  status: "completed",
  is_development_fixture: true,
  target_equation_id: "PAPER_EQ_006",
  target_description: "M1 y-direction governing equation (UI contract preview)",
  initial_equations: [
    {
      id: "PAPER_EQ_001",
      label: "Equilibrium equation (y-direction)",
      latex: String.raw`\frac{\partial \sigma_{22}}{\partial y} + \frac{\partial \sigma_{23}}{\partial z} = \rho_1 \frac{\partial^2 u_2}{\partial t^2}`,
    },
  ],
  supporting_equations: [
    {
      id: "PAPER_EQ_003",
      equation_number: "(3)",
      latex: String.raw`\sigma_{ij} - \varepsilon_1^2 \nabla^2 \sigma_{ij} = \tau_{ij}`,
      source_page: 3,
    },
  ],
  assumptions: [
    "ASSUMP_001: Plane strain in (y, z) plane",
    "ASSUMP_002: Upper layer M1 is nonlocal transversely isotropic",
  ],
  steps: [
    {
      step_index: 1,
      operation: "substitute",
      description: "Apply nonlocal operator (1 - epsilon_1^2 nabla^2) to equilibrium equation",
      input_latex: String.raw`\frac{\partial \sigma_{22}}{\partial y} + \frac{\partial \sigma_{23}}{\partial z} = \rho_1 \frac{\partial^2 u_2}{\partial t^2}`,
      output_latex: String.raw`\frac{\partial \tau_{22}}{\partial y} + \frac{\partial \tau_{23}}{\partial z} = (1 - \varepsilon_1^2 \nabla^2)\left(\rho_1 \frac{\partial^2 u_2}{\partial t^2}\right)`,
      operation_arguments: { operator: "1 - epsilon_1^2 nabla^2" },
      source_equation_ids: ["PAPER_EQ_001", "PAPER_EQ_003"],
      assumptions: ["ASSUMP_002"],
      domain_restrictions: [],
      verification_status: "verified",
      correction_ids: [],
    },
  ],
  final_equation_latex:
    String.raw`\frac{\partial \tau_{22}}{\partial y} + \frac{\partial \tau_{23}}{\partial z} = (1 - \varepsilon_1^2 \nabla^2)\left(\rho_1 \frac{\partial^2 u_2}{\partial t^2}\right)`,
  verification_checks: [
    {
      check_name: "Symbolic Equivalence",
      status: "equivalent",
      details: "Development fixture check passed.",
    },
  ],
  blocking_corrections: [],
  warnings: ["This is a development-only UI fixture, not a live Member 1/2 calculation."],
  message: "Previewing shared DerivationResultContract with a development-only fixture.",
};
