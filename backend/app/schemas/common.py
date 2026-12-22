"""Common enums and shared schema types."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ScopeClassification(str, Enum):
    DIRECT_PAPER = "DIRECT_PAPER"
    PAPER_DERIVED = "PAPER_DERIVED"
    FRAMEWORK_COMPATIBLE = "FRAMEWORK_COMPATIBLE"
    SPECIAL_CASE = "SPECIAL_CASE"
    AMBIGUOUS = "AMBIGUOUS"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"


class ProblemStatus(str, Enum):
    ACCEPTED = "accepted"
    NEEDS_INPUT = "needs_input"
    AMBIGUOUS = "ambiguous"
    UNSUPPORTED = "unsupported"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"


class EquationInput(BaseModel):
    input_format: str = Field(default="latex", pattern="^(latex|plain)$")
    expression: str = Field(min_length=1, max_length=4000)


class ParameterInput(BaseModel):
    value: float | complex | str | None = None
    unit: str | None = None
    layer: str | None = None
    symbolic: bool = False
    source: str = "user_supplied"


class ModelSelectionInput(BaseModel):
    upper_medium: str | None = None
    lower_medium: str | None = None
    locality: str | None = None
    grading: str | None = None
