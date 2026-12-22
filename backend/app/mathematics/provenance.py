"""Structured provenance and transformation step records for symbolic derivations."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TransformationStep(BaseModel):
    """Single deterministic symbolic transformation step with full provenance."""

    step_id: str
    operation: str
    operation_args: dict[str, str] = Field(default_factory=dict)
    input_latex: str
    output_latex: str
    source_equation_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    domain_restrictions: list[str] = Field(default_factory=list)
    verification_status: str = "verified"
    blocking_correction_ids: list[str] = Field(default_factory=list)


class DerivationTrace(BaseModel):
    """Ordered sequence of symbolic transformation steps."""

    steps: list[TransformationStep] = Field(default_factory=list)

    def add_step(self, step: TransformationStep) -> None:
        self.steps.append(step)
