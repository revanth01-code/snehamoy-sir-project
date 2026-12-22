"""Deterministic symbolic verification checks (no fabricated equivalence)."""

from __future__ import annotations

from dataclasses import dataclass

import sympy as sp


@dataclass(frozen=True)
class EquivalenceResult:
    """Result of checking whether two symbolic expressions or equations are equivalent."""

    status: str  # "equivalent", "not_equivalent", "inconclusive"
    difference_latex: str
    details: str


def check_symbolic_equivalence(
    expr_a: sp.Basic | sp.Equality,
    expr_b: sp.Basic | sp.Equality,
) -> EquivalenceResult:
    """Check algebraic equivalence; return 'inconclusive' when SymPy cannot prove zero or non-zero."""
    a_norm = (expr_a.lhs - expr_a.rhs) if isinstance(expr_a, sp.Equality) else expr_a
    b_norm = (expr_b.lhs - expr_b.rhs) if isinstance(expr_b, sp.Equality) else expr_b

    diff = sp.simplify(a_norm - b_norm)
    if diff == 0:
        return EquivalenceResult(
            status="equivalent",
            difference_latex=sp.latex(diff),
            details="Symbolic difference simplified to 0.",
        )

    if diff.is_number:
        try:
            if bool(sp.Eq(diff, 0)) is False:
                return EquivalenceResult(
                    status="not_equivalent",
                    difference_latex=sp.latex(diff),
                    details="Symbolic difference is a non-zero constant.",
                )
        except TypeError:
            pass

    # For symbolic expressions with free symbols, try expand() as well
    expanded = sp.expand(a_norm - b_norm)
    if expanded == 0:
        return EquivalenceResult(
            status="equivalent",
            difference_latex="0",
            details="Expanded symbolic difference is 0.",
        )

    # If polynomial/rational difference has free symbols and is clearly non-zero after cancel
    cancelled = sp.cancel(a_norm - b_norm)
    if (cancelled.is_polynomial() or cancelled.is_rational_function()) and cancelled != 0:
        return EquivalenceResult(
            status="not_equivalent",
            difference_latex=sp.latex(cancelled),
            details="Rational/polynomial symbolic difference is non-zero.",
        )

    return EquivalenceResult(
        status="inconclusive",
        difference_latex=sp.latex(diff),
        details="SymPy could not conclusively prove or disprove zero difference (e.g., branch/domain-dependent expression).",
    )
