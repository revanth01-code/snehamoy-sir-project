"""API response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.common import ProblemStatus, ScopeClassification


class ParsedEquationSummary(BaseModel):
    raw_expression: str
    normalized_expression: str
    input_format: str
    is_equality: bool
    has_derivatives: bool
    has_determinant: bool
    extracted_tokens: list[str] = Field(default_factory=list)


class ResolvedSymbolInfo(BaseModel):
    token: str
    status: str
    symbol_ids: list[str] = Field(default_factory=list)
    reason: str = ""


class MissingInputInfo(BaseModel):
    symbol: str
    layer: str
    expected_unit: str
    reason: str


class ParameterValidationIssue(BaseModel):
    symbol: str
    issue: str


class BlockingCorrectionInfo(BaseModel):
    correction_id: str | None
    affected_record_id: str
    record_type: str
    verification_status: str
    review_status: str | None
    reason: str


class CompatibilityEvidence(BaseModel):
    supported: bool
    evidence_equation_ids: list[str] = Field(default_factory=list)
    incompatibility_reasons: list[str] = Field(default_factory=list)
    required_assumption_changes: list[str] = Field(default_factory=list)


class AnalyzeProblemResponse(BaseModel):
    request_id: str
    status: ProblemStatus
    classification: ScopeClassification
    compatibility: CompatibilityEvidence
    parsed_equations: list[ParsedEquationSummary] = Field(default_factory=list)
    resolved_symbols: list[ResolvedSymbolInfo] = Field(default_factory=list)
    missing_inputs: list[MissingInputInfo] = Field(default_factory=list)
    parameter_issues: list[ParameterValidationIssue] = Field(default_factory=list)
    missing_assumptions: list[str] = Field(default_factory=list)
    blocking_corrections: list[BlockingCorrectionInfo] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
