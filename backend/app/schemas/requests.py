"""API request schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.common import EquationInput, ModelSelectionInput, ParameterInput


class ProblemInfoInput(BaseModel):
    description: str = Field(default="", max_length=4000)
    equations: list[EquationInput] = Field(default_factory=list)
    task: str = Field(default="analyze")
    requested_outputs: list[str] = Field(default_factory=list)


class AnalyzeProblemRequest(BaseModel):
    problem: ProblemInfoInput
    model: ModelSelectionInput = Field(default_factory=ModelSelectionInput)
    parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
