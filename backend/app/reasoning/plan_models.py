"""Typed models and executor protocol for the capability-driven Derivation Planner."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ParameterInput
from app.schemas.responses import (
    BlockingCorrectionInfo,
    MissingInputInfo,
    ParameterValidationIssue,
)

DEFAULT_ENABLED_LAYERS: tuple[str, ...] = ("M1", "layered_system")


class PlanStatus(str, Enum):
    """Lifecycle status of a generated derivation plan."""

    READY = "ready"
    INCOMPLETE = "incomplete"
    BLOCKED = "blocked"
    INVALID = "invalid"
    NOT_IMPLEMENTED = "not_implemented"


class OperationType(str, Enum):
    """Controlled deterministic transformation operations for derivation steps."""

    LOAD_AXIOM = "load_axiom"
    SUBSTITUTE = "substitute"
    DIFFERENTIATE = "differentiate"
    APPLY_TRIAL_SOLUTION = "apply_trial_solution"
    COLLECT_COEFFICIENTS = "collect_coefficients"
    ELIMINATE_VARIABLE = "eliminate_variable"
    APPLY_BOUNDARY_CONDITION = "apply_boundary_condition"
    SIMPLIFY = "simplify"


class PlannerCapabilities(BaseModel):
    """Configurable layer/capability flags (M1-first by default, extensible to M2+)."""

    enabled_layers: tuple[str, ...] = DEFAULT_ENABLED_LAYERS
    allow_symbolic_unknowns: bool = True

    @field_validator("enabled_layers")
    @classmethod
    def _normalize_enabled_layers(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        cleaned = tuple(dict.fromkeys(layer.strip() for layer in value if layer.strip()))
        if not cleaned:
            raise ValueError("enabled_layers must contain at least one layer identifier.")
        return cleaned


class DerivationRequest(BaseModel):
    """Input request for planning an equation-to-equation derivation."""

    target_equation_id: str = Field(min_length=1)
    supplied_equation_ids: list[str] = Field(default_factory=list)
    parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    mode: Literal["paper_defined", "custom"] = "paper_defined"


class EquationProvenance(BaseModel):
    """Source-paper provenance and review metadata for an equation in the plan."""

    equation_id: str
    original_equation_number: str
    source_page: int
    layer: str | None = None
    verification_status: str
    review_status: str | None = None


class StepProvenance(BaseModel):
    """Traceability metadata for a single planned derivation step."""

    original_equation_number: str
    source_page: int
    layer: str | None = None
    verification_status: str
    parent_step_ids: list[str] = Field(default_factory=list)


class DerivationStep(BaseModel):
    """Single deterministic equation-to-equation transformation in a plan."""

    step_index: int = Field(ge=1)
    step_id: str = Field(min_length=1)
    operation: OperationType
    input_equation_ids: list[str] = Field(default_factory=list)
    output_equation_id: str = Field(min_length=1)
    required_symbols: list[str] = Field(default_factory=list)
    required_assumptions: list[str] = Field(default_factory=list)
    latex_preference: Literal["computational_latex", "latex"] = "latex"
    provenance: StepProvenance


class DerivationPlan(BaseModel):
    """Machine-readable, capability-gated derivation plan (never a verified derivation)."""

    plan_id: str = Field(min_length=1)
    status: PlanStatus
    target_equation_id: str = Field(min_length=1)
    ordered_equation_ids: list[str] = Field(default_factory=list)
    steps: list[DerivationStep] = Field(default_factory=list)
    layers_involved: list[str] = Field(default_factory=list)
    unimplemented_layers: list[str] = Field(default_factory=list)
    missing_dependencies: list[str] = Field(default_factory=list)
    missing_inputs: list[MissingInputInfo] = Field(default_factory=list)
    missing_assumptions: list[str] = Field(default_factory=list)
    parameter_issues: list[ParameterValidationIssue] = Field(default_factory=list)
    blocking_corrections: list[BlockingCorrectionInfo] = Field(default_factory=list)
    rejection_reasons: list[str] = Field(default_factory=list)
    provenance_summary: dict[str, EquationProvenance] = Field(default_factory=dict)
    is_verified_derivation: Literal[False] = False


class ValidationResult(BaseModel):
    """Result of independent post-construction plan validation."""

    valid: bool
    enforced_status: PlanStatus
    errors: list[str] = Field(default_factory=list)


class StepExecutionResult(BaseModel):
    """Result returned by Member 1's symbolic engine for a single executed step."""

    step_id: str
    output_equation_id: str
    success: bool
    result_latex: str | None = None
    symbolic_repr: str | None = None
    residual_latex: str | None = None
    provenance_record_id: str | None = None
    error_message: str | None = None


class PlanExecutionResult(BaseModel):
    """Result returned by Member 1's symbolic engine for an executed DerivationPlan."""

    plan_id: str
    success: bool
    step_results: list[StepExecutionResult] = Field(default_factory=list)
    final_equation_id: str
    final_latex: str | None = None
    verified: bool = False
    error_message: str | None = None


class SymbolicExecutorProtocol(Protocol):
    """Contract implemented by Member 1's symbolic engine and mocked in Member 2's tests."""

    def execute_step(
        self,
        step: DerivationStep,
        context: dict[str, Any],
    ) -> StepExecutionResult:
        """Execute a single deterministic symbolic transformation step."""
        ...

    def execute_plan(
        self,
        plan: DerivationPlan,
        parameters: dict[str, ParameterInput],
    ) -> PlanExecutionResult:
        """Execute all steps in a READY DerivationPlan in order."""
        ...
