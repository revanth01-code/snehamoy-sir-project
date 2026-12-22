"""Comprehensive unit tests for Phase 4.1 safe parser, symbol identity, and symbolic engine."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import sympy as sp

from app.config import get_settings
from app.input_pipeline.expression_parser import (
    ExpressionParseError,
    ParserLimits,
    parse_math_expression,
)
from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry
from app.mathematics.symbol_identity import SymbolIdentityError, resolve_ast_symbols
from app.mathematics.symbolic_engine import BlockedDerivationError, SymbolicEngine
from app.verification.symbolic_checks import check_symbolic_equivalence


@pytest.fixture(scope="module")
def registry() -> KnowledgeRegistry:
    return KnowledgeRegistry(load_knowledge_base(get_settings().knowledge_base_dir))


@pytest.fixture(scope="module")
def engine(registry: KnowledgeRegistry) -> SymbolicEngine:
    return SymbolicEngine(registry)


# --- 1. Safe Expression Parsing & Rejections ---


def test_parse_arithmetic_fractions_powers_sqrt_exp_log_complex(engine: SymbolicEngine) -> None:
    expr_str = r"\frac{B'_{22} + \sqrt{B'_{33}}}{2} e^{az} + \log(b) + i s_1^2"
    sym_expr, ids = engine.parse_to_sympy(expr_str)
    assert "B_prime_22" in ids
    assert "B_prime_33" in ids
    assert "a" in ids and "z" in ids and "b" in ids and "s_1" in ids
    assert sym_expr.has(sp.exp)
    assert sym_expr.has(sp.log)
    assert any(
        isinstance(node, sp.Pow) and node.exp == sp.Rational(1, 2)
        for node in sp.preorder_traversal(sym_expr)
    )
    assert sym_expr.has(sp.I)


def test_parse_equality_and_partial_derivatives(engine: SymbolicEngine) -> None:
    eq_str = r"\frac{\partial^2 u_2}{\partial y^2} + \frac{\partial^2 u_3}{\partial y \partial z} = 0"
    sym_eq, ids = engine.parse_to_sympy(eq_str)
    assert isinstance(sym_eq, sp.Equality)
    assert "u_2" in ids and "u_3" in ids
    assert sym_eq.lhs.has(sp.Derivative)


def test_distinct_tensor_components_preserve_individual_identities(engine: SymbolicEngine) -> None:
    expr_str = r"B'_{22} + B'_{23} - B_{22}"
    sym_expr, ids = engine.parse_to_sympy(expr_str)
    assert set(ids.keys()) == {"B_prime_22", "B_prime_23", "B_22"}
    assert ids["B_prime_22"].kb_symbol_id == "B_prime_ij"
    assert ids["B_prime_23"].kb_symbol_id == "B_prime_ij"
    assert ids["B_22"].kb_symbol_id == "B_ij"
    assert len(sym_expr.free_symbols) == 3  # Distinct symbols, NOT collapsed!


def test_undeclared_assumptions_not_inferred(engine: SymbolicEngine) -> None:
    sym_expr, _ = engine.parse_to_sympy(r"a + H")
    for s in sym_expr.free_symbols:
        assert s.is_positive is None
        assert s.is_real is None


@pytest.mark.parametrize(
    "bad_expr",
    [
        "",
        "   ",
        r"\frac{a}{b",
        "__import__('os').system('ls')",
        "eval('1+1')",
        r"\int a dz",
        r"|\Delta_{ij}| = 0",
        r"\frac{\partial^2 u_2}{\partial y} = 0",  # order mismatch
    ],
)
def test_malformed_unsafe_and_unsupported_expressions_rejected(bad_expr: str) -> None:
    with pytest.raises(ExpressionParseError):
        parse_math_expression(bad_expr)


def test_resource_limits_enforced() -> None:
    limits_len = ParserLimits(max_length=20, max_tokens=50, max_ast_depth=10, max_operations=10)
    with pytest.raises(ExpressionParseError, match="length"):
        parse_math_expression("a + b + c + d + e + f + g", limits=limits_len)
    limits_tok = ParserLimits(max_length=100, max_tokens=5, max_ast_depth=10, max_operations=10)
    with pytest.raises(ExpressionParseError, match="Token count"):
        parse_math_expression("a + b + c + d", limits=limits_tok)
    limits_ops = ParserLimits(max_length=100, max_tokens=50, max_ast_depth=10, max_operations=2)
    with pytest.raises(ExpressionParseError, match="operation count"):
        parse_math_expression("a + b + c + d", limits=limits_ops)


def test_unknown_and_ambiguous_symbols_rejected(registry: KnowledgeRegistry) -> None:
    ast_unk = parse_math_expression("alpha_unknown + a")
    with pytest.raises(SymbolIdentityError, match="Unknown symbol"):
        resolve_ast_symbols(ast_unk, registry)

    ast_amb = parse_math_expression("v = 0")
    with pytest.raises(SymbolIdentityError, match="Ambiguous symbol"):
        resolve_ast_symbols(ast_amb, registry)


# --- 2. Generic Mathematical Operations, Domain Restrictions & Equivalence ---


def test_symbolic_operations_and_provenance(engine: SymbolicEngine) -> None:
    # Fixture expression (not a hardcoded paper equation)
    expr, _ids = engine.parse_to_sympy(r"(a + k)^2 - a^2 - k^2")
    res_exp = engine.expand(expr)
    res_simp = engine.simplify(res_exp.expr)
    assert res_simp.expr == 2 * sp.Symbol("a") * sp.Symbol("k")
    assert res_exp.step.operation == "expand"
    assert res_simp.step.operation == "simplify"

    # Collect coefficients & factor
    poly, _ = engine.parse_to_sympy(r"a s^2 + 2 k s + k s^2")
    res_col = engine.collect_coefficients(poly, sp.Symbol("s"))
    assert res_col.step.operation == "collect_coefficients"
    res_fac = engine.factor(res_col.expr)
    assert res_fac.step.operation == "factor"

    # Differentiation & substitution
    res_diff = engine.differentiate(sp.Symbol("a") * sp.Symbol("z") ** 2, sp.Symbol("z"))
    assert res_diff.expr == 2 * sp.Symbol("a") * sp.Symbol("z")
    res_sub = engine.substitute(res_diff.expr, {sp.Symbol("z"): sp.Integer(0)})
    assert res_sub.expr == 0

    # Rearrange & solve_for with domain restriction preservation
    eq, _ = engine.parse_to_sympy(r"B_{22} = B'_{22} e^{az}")
    res_res = engine.rearrange_to_residual(eq)
    assert res_res.step.operation == "rearrange_to_residual"
    res_sol = engine.solve_for(eq, sp.Symbol("B_prime_22"))
    assert res_sol.step.operation == "solve_for"

    # Division domain restriction preserved
    frac_expr, _ = engine.parse_to_sympy(r"\frac{a}{H} + \log(b)")
    res_frac = engine.simplify(frac_expr)
    assert any("H \\neq 0" in r for r in res_frac.domain_restrictions)
    assert any("b \\neq 0" in r for r in res_frac.domain_restrictions)


def test_symbolic_equivalence_checker() -> None:
    a, k = sp.symbols("a k")
    eq1 = check_symbolic_equivalence((a + k) ** 2, a**2 + 2 * a * k + k**2)
    assert eq1.status == "equivalent"

    neq = check_symbolic_equivalence(a + k, a + 2 * k)
    assert neq.status == "not_equivalent"

    # Branch-dependent sqrt(a^2) vs a without positivity assumption -> inconclusive
    inc = check_symbolic_equivalence(sp.sqrt(a**2), a)
    assert inc.status == "inconclusive"


# --- 3. Correction Blocking, Dynamic Extensibility & End-to-End Paper Demo ---


def test_direct_and_indirect_correction_blocking(engine: SymbolicEngine) -> None:
    # Direct: PAPER_EQ_021 (CORR_013)
    with pytest.raises(BlockedDerivationError) as exc1:
        engine.load_kb_equation("PAPER_EQ_021")
    assert any(b.correction_id == "CORR_013" for b in exc1.value.blockers)

    # Indirect: PAPER_EQ_050 (verified itself, depends on PAPER_EQ_049 -> PAPER_EQ_045 CORR_005)
    with pytest.raises(BlockedDerivationError) as exc2:
        engine.load_kb_equation("PAPER_EQ_050")
    assert any(b.correction_id == "CORR_005" for b in exc2.value.blockers)


def test_dynamic_kb_extensibility_without_code_changes(tmp_path: Path) -> None:
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    (tmp_kb / "equations" / "custom_verified.yaml").write_text(
        """schema_version: "1.0"
paper_id: "PRADHAN_2023_EPJP_138_410"
equations:
  - id: "PAPER_EQ_998"
    original_equation_number: "(998)"
    source_page: 1
    category: "auxiliary"
    layer: "M1"
    latex: "B_{22} = B'_{22} e^{az}"
    symbols: ["B_ij", "B_prime_ij", "a", "z"]
    assumptions: ["ASM_006"]
    dependencies: ["PAPER_EQ_005"]
    description: "Dynamically added verified equation."
    verification_status: "verified"
""",
        encoding="utf-8",
    )

    dyn_reg = KnowledgeRegistry(load_knowledge_base(tmp_kb))
    dyn_engine = SymbolicEngine(dyn_reg)
    eq_expr, _, assumptions = dyn_engine.load_kb_equation("PAPER_EQ_998")
    assert isinstance(eq_expr, sp.Equality)
    assert "ASM_006" in assumptions


def test_end_to_end_verified_paper_equation_demonstration(engine: SymbolicEngine) -> None:
    """Retrieve verified PAPER_EQ_005 dynamically and evaluate at interface z = 0."""
    # PAPER_EQ_005: B_{ij} = B'_{ij} e^{az}, \rho_1 = \rho'_1 e^{az}
    # Load its first sub-equation dynamically from the KB record
    eq_rec = engine.registry.get_equation("PAPER_EQ_005")
    assert eq_rec is not None
    assumptions = engine.assert_equations_unblocked(["PAPER_EQ_005"])
    first_sub_eq = eq_rec.latex.split(",")[0].strip()

    expr, _ids = engine.parse_to_sympy(first_sub_eq)
    assert isinstance(expr, sp.Equality)
    assert "ASM_006" in assumptions

    # Evaluate at the interface z = 0 using SymbolicEngine
    res_z0 = engine.substitute(
        expr,
        {sp.Symbol("z"): sp.Integer(0)},
        source_equation_ids=["PAPER_EQ_005"],
    )
    res_simp = engine.simplify(res_z0.expr, source_equation_ids=["PAPER_EQ_005"])
    expected = sp.Eq(sp.Symbol("B_ij"), sp.Symbol("B_prime_ij"))
    assert check_symbolic_equivalence(res_simp.expr, expected).status == "equivalent"
    assert res_simp.step.source_equation_ids == ["PAPER_EQ_005"]
    assert "ASM_006" in res_simp.step.assumptions
