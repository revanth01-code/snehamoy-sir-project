"""Replaceable NL mathematical interpretation interface and deterministic KB fallback."""

from __future__ import annotations

import re
from typing import Protocol

from pydantic import BaseModel, Field

from app.input_pipeline.latex_parser import MalformedExpressionError, parse_expression
from app.input_pipeline.normalizer import normalize_expression
from app.input_pipeline.symbol_extractor import extract_symbol_tokens, resolve_tokens
from app.knowledge.registry import KnowledgeRegistry
from app.schemas.chat import ChatEquationInput
from app.schemas.common import ModelSelectionInput, ParameterInput
from app.scope.classifier import classify_scope


class InterpretationResult(BaseModel):
    """Structured mathematical intent extracted from a conversational turn."""

    provider_status: str = "unconfigured"
    target_equation_id: str | None = None
    matched_equation_ids: list[str] = Field(default_factory=list)
    parsed_equations: list[str] = Field(default_factory=list)
    extracted_parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    extracted_assumptions: list[str] = Field(default_factory=list)
    parse_errors: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class NLInterpreterProtocol(Protocol):
    """Replaceable AI/NL interpretation interface (never authoritative for equations/numbers)."""

    provider_name: str

    def interpret(
        self,
        message: str,
        equations: list[ChatEquationInput],
        registry: KnowledgeRegistry,
    ) -> InterpretationResult:
        """Extract candidate target equation, parameters, and assumptions from user input."""
        ...


class DeterministicKBInterpreter:
    """Deterministic fallback interpreter backed strictly by KnowledgeRegistry (no hardcoded equations)."""

    provider_name = "deterministic_fallback"

    def __init__(self, ai_provider_status: str = "unconfigured") -> None:
        self._ai_provider_status = ai_provider_status

    def interpret(
        self,
        message: str,
        equations: list[ChatEquationInput],
        registry: KnowledgeRegistry,
    ) -> InterpretationResult:
        result = InterpretationResult(provider_status=self._ai_provider_status)
        if self._ai_provider_status == "unconfigured":
            result.notes.append(
                "AI language model is unconfigured; using deterministic knowledge-base matching."
            )

        # 1. Match explicit equation IDs (e.g., PAPER_EQ_006) dynamically from KB
        for eq_id in re.findall(r"\bPAPER_EQ_[0-9A-Z_]+\b", message):
            if registry.get_equation(eq_id) is not None:
                if eq_id not in result.matched_equation_ids:
                    result.matched_equation_ids.append(eq_id)
                result.target_equation_id = eq_id

        # 2. Match paper equation numbers like "Eq. (6)" or "equation (11)" dynamically
        if result.target_equation_id is None:
            for num_match in re.findall(
                r"(?:eq\.?|equation)\s*\(?\s*(\d+)\s*\)?", message, re.IGNORECASE
            ):
                target_num = f"({num_match})"
                for eq in registry.bundle.equations.values():
                    if eq.original_equation_number == target_num:
                        result.target_equation_id = eq.id
                        if eq.id not in result.matched_equation_ids:
                            result.matched_equation_ids.append(eq.id)
                        break

        # 3. Extract assumption IDs (e.g., ASM_001) dynamically from KB
        for asm_id in re.findall(r"\bASM_\d+\b", message):
            if asm_id in registry.bundle.assumptions and asm_id not in result.extracted_assumptions:
                result.extracted_assumptions.append(asm_id)

        # 4. Extract parameter assignments like "a = 0.1 1/m" or "a = symbolic"
        for match in re.finditer(
            r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(symbolic|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)(?:\s+([A-Za-z0-9_/*^.-]+))?",
            message,
        ):
            raw_sym, raw_val, raw_unit = match.group(1), match.group(2), match.group(3)
            res = registry.resolve_symbol_token(raw_sym)
            if res.status == "resolved" and len(res.symbol_ids) == 1:
                sym_id = res.symbol_ids[0]
                sym_rec = registry.get_symbol(sym_id)
                layer = sym_rec.layer if sym_rec else None
                if raw_val.lower() == "symbolic":
                    result.extracted_parameters[sym_id] = ParameterInput(
                        symbolic=True,
                        layer=layer,
                        source="user_supplied",
                    )
                else:
                    result.extracted_parameters[sym_id] = ParameterInput(
                        value=float(raw_val),
                        unit=raw_unit or (sym_rec.unit if sym_rec and sym_rec.unit == "dimensionless" else None),
                        layer=layer,
                        symbolic=False,
                        source="user_supplied",
                    )

        # 5. Parse explicit equations + inline $...$ LaTeX expressions safely
        raw_exprs: list[tuple[str, str]] = [
            (eq.input_format, eq.expression) for eq in equations if eq.expression.strip()
        ]
        for inline in re.findall(r"\$\$([^$]+)\$\$|\$([^$]+)\$", message):
            expr = (inline[0] or inline[1]).strip()
            if expr:
                raw_exprs.append(("latex", expr))

        normalized_exprs: list[str] = []
        all_tokens: list[str] = []
        for fmt, raw in raw_exprs:
            norm = normalize_expression(raw)
            try:
                parsed = parse_expression(raw, norm, fmt)
            except MalformedExpressionError as exc:
                result.parse_errors.append(f"Malformed expression '{raw}': {exc}")
                continue
            normalized_exprs.append(parsed.normalized_expression)
            result.parsed_equations.append(parsed.normalized_expression)
            for tok in extract_symbol_tokens(parsed.normalized_expression):
                if tok not in all_tokens:
                    all_tokens.append(tok)

        if normalized_exprs:
            resolutions = resolve_tokens(all_tokens, registry)
            scope = classify_scope(
                description=message,
                normalized_expressions=normalized_exprs,
                resolutions=resolutions,
                model=ModelSelectionInput(),
                registry=registry,
            )
            for eid in scope.matched_equation_ids:
                if eid not in result.matched_equation_ids:
                    result.matched_equation_ids.append(eid)

        return result
