"""Unit tests for expression parsing, symbol resolution, and parameter/assumption validation."""

import pytest

from app.config import get_settings
from app.input_pipeline.input_validator import validate_parameters_and_inputs
from app.input_pipeline.latex_parser import MalformedExpressionError, parse_expression
from app.input_pipeline.normalizer import normalize_expression
from app.input_pipeline.symbol_extractor import extract_symbol_tokens, resolve_tokens
from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry
from app.schemas.common import ParameterInput


@pytest.fixture(scope="module")
def registry() -> KnowledgeRegistry:
    return KnowledgeRegistry(load_knowledge_base(get_settings().knowledge_base_dir))


def test_parse_valid_latex_expression() -> None:
    raw = r"  (1 - \epsilon_1^2 \nabla^2)\tau_{23} = 0  "
    norm = normalize_expression(raw)
    parsed = parse_expression(raw, norm, "latex")
    assert parsed.is_equality is True
    assert parsed.has_derivatives is True
    tokens = extract_symbol_tokens(parsed.normalized_expression)
    assert r"\epsilon_1" in tokens
    assert "nabla_sq" in tokens
    assert r"\tau_23" in tokens


@pytest.mark.parametrize(
    "bad_expr",
    [
        "",
        "   ",
        r"\frac{a}{b",
        "a + b) = 0",
        "__import__('os').system('ls')",
        "a =",
    ],
)
def test_malformed_and_unsafe_expressions_rejected(bad_expr: str) -> None:
    norm = normalize_expression(bad_expr)
    with pytest.raises(MalformedExpressionError):
        parse_expression(bad_expr, norm, "latex")


def test_symbol_resolution_known_ambiguous_and_unknown(registry: KnowledgeRegistry) -> None:
    res = resolve_tokens([r"\epsilon_1", "B'_{22}", "v", "alpha_unknown"], registry)
    by_tok = {r.token: r for r in res}

    assert by_tok[r"\epsilon_1"].status == "resolved"
    assert by_tok[r"\epsilon_1"].symbol_ids == ["epsilon_1"]

    assert by_tok["B'_{22}"].status == "resolved"
    assert by_tok["B'_{22}"].symbol_ids == ["B_prime_ij"]

    assert by_tok["v"].status == "ambiguous"
    assert {"u_2", "v_2"} <= set(by_tok["v"].symbol_ids)

    assert by_tok["alpha_unknown"].status == "unknown"


def test_missing_parameters_never_default_to_zero(registry: KnowledgeRegistry) -> None:
    # PAPER_EQ_005 requires B_prime_ij, rho_prime_1, a
    params = {
        "a": ParameterInput(value=None, unit=None),  # Explicit null must remain missing!
        "rho_prime_1": ParameterInput(value=5000.0, unit=None),  # Missing unit
        "B_prime_ij": ParameterInput(value=1.0e10, unit="Pa", layer="M2"),  # Wrong layer
    }
    issues, missing_inputs, missing_assumptions = validate_parameters_and_inputs(
        parameters=params,
        matched_equation_ids=["PAPER_EQ_005"],
        registry=registry,
        provided_assumptions=[],
    )

    missing_syms = {m.symbol for m in missing_inputs}
    assert "a" in missing_syms  # None was NOT converted to 0!
    assert any("Unit missing for 'rho_prime_1'" in i.issue for i in issues)
    assert any("Layer mismatch for 'B_prime_ij'" in i.issue for i in issues)
    assert any("ASM_006" in asm for asm in missing_assumptions)
