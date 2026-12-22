"""Stage 3b & 5: Parameter, unit, layer, and missing-input validation (no silent defaults)."""

from __future__ import annotations

from app.knowledge.registry import KnowledgeRegistry
from app.schemas.common import ParameterInput
from app.schemas.responses import MissingInputInfo, ParameterValidationIssue


def validate_parameters_and_inputs(
    parameters: dict[str, ParameterInput],
    matched_equation_ids: list[str],
    registry: KnowledgeRegistry,
    provided_assumptions: list[str],
) -> tuple[list[ParameterValidationIssue], list[MissingInputInfo], list[str]]:
    """Validate user parameters against symbol definitions and detect missing inputs/assumptions."""
    issues: list[ParameterValidationIssue] = []
    missing_inputs: list[MissingInputInfo] = []

    # 1. Validate every user-supplied parameter against registered symbols
    for sym_id, param in parameters.items():
        sym = registry.get_symbol(sym_id)
        if sym is None:
            issues.append(
                ParameterValidationIssue(
                    symbol=sym_id,
                    issue=f"Parameter '{sym_id}' is not a registered symbol in the knowledge base.",
                )
            )
            continue

        if param.layer and sym.layer != "layered_system" and param.layer != sym.layer:
            issues.append(
                ParameterValidationIssue(
                    symbol=sym_id,
                    issue=f"Layer mismatch for '{sym_id}': supplied '{param.layer}', expected '{sym.layer}'.",
                )
            )

        if param.value is not None and not param.symbolic:
            if sym.unit == "dimensionless" and param.unit and param.unit != "dimensionless":
                issues.append(
                    ParameterValidationIssue(
                        symbol=sym_id,
                        issue=f"Unit mismatch for '{sym_id}': expected 'dimensionless', got '{param.unit}'.",
                    )
                )
            elif sym.unit != "dimensionless" and param.unit is None:
                issues.append(
                    ParameterValidationIssue(
                        symbol=sym_id,
                        issue=(
                            f"Unit missing for '{sym_id}' (paper unit status: '{sym.unit}'). "
                            "Units are never silently assumed."
                        ),
                    )
                )

    # 2. Check required input symbols for matched equations (never convert None/missing to 0)
    if matched_equation_ids:
        required_syms = registry.get_required_input_symbols(matched_equation_ids)
        for sym in required_syms:
            supplied = parameters.get(sym.id)
            if supplied is None or (supplied.value is None and not supplied.symbolic):
                missing_inputs.append(
                    MissingInputInfo(
                        symbol=sym.id,
                        layer=sym.layer,
                        expected_unit=sym.unit,
                        reason=f"Required input '{sym.canonical_symbol}' ({sym.description}) was not supplied.",
                    )
                )

    # 3. Check required assumptions for matched equations
    missing_assumptions: list[str] = []
    if matched_equation_ids:
        required_assumptions = registry.get_required_assumptions(matched_equation_ids)
        provided_set = set(provided_assumptions)
        for asm in required_assumptions:
            if asm.id not in provided_set:
                missing_assumptions.append(f"{asm.id}: {asm.statement}")

    return issues, missing_inputs, missing_assumptions
