"""Request, response, and context schemas for the unified /api/v1/chat endpoint."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.reasoning.plan_models import (
    DerivationPlan,
    PlanExecutionResult,
    ValidationResult,
)
from app.schemas.common import ParameterInput


class ChatEquationInput(BaseModel):
    """Equation supplied in a conversational turn."""

    input_format: str = Field(default="latex", pattern="^(latex|plain)$")
    expression: str = Field(min_length=1, max_length=4000)
    source: str = Field(default="user_supplied")


class PendingExtractionItem(BaseModel):
    """Extracted equation candidate awaiting explicit user confirmation."""

    attachment_id: str
    candidate_id: str
    latex: str
    confidence: float | None = None
    ambiguous_symbols: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requires_confirmation: bool = True


class ChatRequest(BaseModel):
    """Multi-turn conversational request for M1 derivation planning and execution."""

    conversation_id: str | None = None
    new_conversation: bool = False
    message: str = Field(default="", max_length=8000)
    equations: list[ChatEquationInput] = Field(default_factory=list)
    target_equation_id: str | None = None
    parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    attachment_ids: list[str] = Field(default_factory=list)
    confirm_extraction_ids: list[str] = Field(default_factory=list)
    reject_extraction_ids: list[str] = Field(default_factory=list)


class ChatContextSnapshot(BaseModel):
    """Public snapshot of accumulated mathematical state for the conversation."""

    conversation_id: str
    target_equation_id: str | None = None
    confirmed_equations: list[str] = Field(default_factory=list)
    confirmed_equation_ids: list[str] = Field(default_factory=list)
    parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    pending_extractions: list[PendingExtractionItem] = Field(default_factory=list)


class ChatResponse(BaseModel):
    """Structured conversational response grounded in DerivationPlanner & PlanValidator."""

    conversation_id: str
    turn_index: int
    assistant_message: str
    status: str
    clarification_questions: list[str] = Field(default_factory=list)
    pending_extractions: list[PendingExtractionItem] = Field(default_factory=list)
    plan: DerivationPlan | None = None
    validation: ValidationResult | None = None
    execution_result: PlanExecutionResult | None = None
    is_verified_derivation: bool = False
    ai_provider_status: str = "unconfigured"
    ocr_provider_status: str = "unconfigured"
    executor_status: str = "unavailable"
    context: ChatContextSnapshot
    limitations: list[str] = Field(default_factory=list)
