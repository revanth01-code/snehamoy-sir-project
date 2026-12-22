"""Phase 3 problem analysis service: normalize -> parse -> resolve -> classify -> validate -> block."""

from __future__ import annotations

import uuid

from app.input_pipeline.input_validator import validate_parameters_and_inputs
from app.input_pipeline.latex_parser import MalformedExpressionError, parse_expression
from app.input_pipeline.normalizer import normalize_expression
from app.input_pipeline.symbol_extractor import extract_symbol_tokens, resolve_tokens
from app.knowledge.registry import KnowledgeRegistry, SymbolResolution
from app.schemas.common import ProblemStatus, ScopeClassification
from app.schemas.requests import AnalyzeProblemRequest
from app.schemas.responses import (
    AnalyzeProblemResponse,
    BlockingCorrectionInfo,
    CompatibilityEvidence,
    ParsedEquationSummary,
    ResolvedSymbolInfo,
)
from app.scope.classifier import classify_scope


def analyze_problem(request: AnalyzeProblemRequest, registry: KnowledgeRegistry) -> AnalyzeProblemResponse:
    """Run the deterministic Phase 3 input, scope, and correction-gating pipeline."""
    request_id = str(uuid.uuid4())
    parsed_summaries: list[ParsedEquationSummary] = []
    normalized_exprs: list[str] = []
    all_tokens: list[str] = []
    seen_tokens: set[str] = set()

    # Stage 1 & 2: Normalize and parse equations safely
    for eq_in in request.problem.equations:
        norm = normalize_expression(eq_in.expression)
        try:
            parsed = parse_expression(eq_in.expression, norm, eq_in.input_format)
        except MalformedExpressionError as exc:
            return AnalyzeProblemResponse(
                request_id=request_id,
                status=ProblemStatus.FAILED,
                classification=ScopeClassification.OUT_OF_SCOPE,
                compatibility=CompatibilityEvidence(
                    supported=False,
                    incompatibility_reasons=[f"Malformed equation '{eq_in.expression}': {exc}"],
                ),
            )

        tokens = extract_symbol_tokens(parsed.normalized_expression)
        for tok in tokens:
            if tok not in seen_tokens:
                seen_tokens.add(tok)
                all_tokens.append(tok)

        normalized_exprs.append(parsed.normalized_expression)
        parsed_summaries.append(
            ParsedEquationSummary(
                raw_expression=parsed.raw_expression,
                normalized_expression=parsed.normalized_expression,
                input_format=parsed.input_format,
                is_equality=parsed.is_equality,
                has_derivatives=parsed.has_derivatives,
                has_determinant=parsed.has_determinant,
                extracted_tokens=tokens,
            )
        )

    # Stage 3: Symbol resolution
    resolutions: list[SymbolResolution] = resolve_tokens(all_tokens, registry)
    resolved_info = [
        ResolvedSymbolInfo(
            token=r.token,
            status=r.status,
            symbol_ids=r.symbol_ids,
            reason=r.reason,
        )
        for r in resolutions
    ]

    # Stage 4: Scope & compatibility classification
    scope = classify_scope(
        description=request.problem.description,
        normalized_expressions=normalized_exprs,
        resolutions=resolutions,
        model=request.model,
        registry=registry,
    )

    if scope.classification == ScopeClassification.OUT_OF_SCOPE:
        return AnalyzeProblemResponse(
            request_id=request_id,
            status=ProblemStatus.UNSUPPORTED,
            classification=scope.classification,
            compatibility=CompatibilityEvidence(
                supported=False,
                evidence_equation_ids=scope.matched_equation_ids,
                incompatibility_reasons=scope.incompatibility_reasons,
                required_assumption_changes=scope.required_assumption_changes,
            ),
            parsed_equations=parsed_summaries,
            resolved_symbols=resolved_info,
        )

    if scope.classification == ScopeClassification.AMBIGUOUS:
        return AnalyzeProblemResponse(
            request_id=request_id,
            status=ProblemStatus.AMBIGUOUS,
            classification=scope.classification,
            compatibility=CompatibilityEvidence(
                supported=False,
                evidence_equation_ids=scope.matched_equation_ids,
                incompatibility_reasons=scope.incompatibility_reasons,
            ),
            parsed_equations=parsed_summaries,
            resolved_symbols=resolved_info,
        )

    # Stage 5: Parameter, unit, assumption, and missing-input validation
    param_issues, missing_inputs, missing_assumptions = validate_parameters_and_inputs(
        parameters=request.parameters,
        matched_equation_ids=scope.matched_equation_ids,
        registry=registry,
        provided_assumptions=request.assumptions,
    )

    # Stage 5b: Correction-status enforcement (authoritative blocking)
    blockers = registry.get_blocking_corrections(scope.matched_equation_ids)
    blocking_info = [
        BlockingCorrectionInfo(
            correction_id=b.correction_id,
            affected_record_id=b.affected_record_id,
            record_type=b.record_type,
            verification_status=b.verification_status,
            review_status=b.review_status,
            reason=b.reason,
        )
        for b in blockers
    ]

    limitations: list[str] = [
        "Phase 3 performs deterministic parsing, scope classification, and validation only; solver execution is not yet implemented."
    ]

    if blocking_info:
        status = ProblemStatus.BLOCKED
        limitations.append(
            "Calculation is blocked because one or more required equations/matrix elements depend on unresolved or unapproved corrections."
        )
    elif param_issues or missing_inputs or missing_assumptions:
        status = ProblemStatus.NEEDS_INPUT
    else:
        status = ProblemStatus.ACCEPTED

    return AnalyzeProblemResponse(
        request_id=request_id,
        status=status,
        classification=scope.classification,
        compatibility=CompatibilityEvidence(
            supported=True,
            evidence_equation_ids=scope.matched_equation_ids,
        ),
        parsed_equations=parsed_summaries,
        resolved_symbols=resolved_info,
        missing_inputs=missing_inputs,
        parameter_issues=param_issues,
        missing_assumptions=missing_assumptions,
        blocking_corrections=blocking_info,
        limitations=limitations,
    )
