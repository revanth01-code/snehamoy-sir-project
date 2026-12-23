"""Deterministic symbolic verification checks (no fabricated equivalence)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import sympy as sp


@dataclass(frozen=True)
class EquivalenceResult:
    """Result of checking whether two symbolic expressions or equations are equivalent."""

    status: str  # "equivalent", "not_equivalent", "inconclusive"
    difference_latex: str
    details: str


def _apply_symbol_assumptions(
    expr: sp.Basic,
    *,
    positive_symbols: Iterable[str] = (),
    real_symbols: Iterable[str] = (),
    nonzero_symbols: Iterable[str] = (),
) -> sp.Basic:
    """Substitute explicitly declared domain assumptions onto matching free symbols."""
    pos_set = set(positive_symbols)
    real_set = set(real_symbols)
    nz_set = set(nonzero_symbols)
    if not (pos_set or real_set or nz_set):
        return expr

    subs: dict[sp.Basic, sp.Basic] = {}
    for sym in expr.free_symbols:
        name = sym.name
        if name in pos_set:
            subs[sym] = sp.Symbol(name, positive=True)
        elif name in real_set and name in nz_set:
            subs[sym] = sp.Symbol(name, real=True, nonzero=True)
        elif name in real_set:
            subs[sym] = sp.Symbol(name, real=True)
        elif name in nz_set:
            subs[sym] = sp.Symbol(name, nonzero=True)
    return expr.xreplace(subs) if subs else expr


def _contains_indeterminate(expr: sp.Basic) -> bool:
    """Return True if expression contains NaN, infinities, or AccumBounds."""
    bad = {sp.nan, sp.zoo, sp.oo, -sp.oo}
    if expr in bad or expr.has(sp.AccumBounds):
        return True
    return any(atom in bad for atom in expr.atoms())


def _is_denominator_nonzero(
    den: sp.Basic,
    *,
    positive_symbols: Iterable[str],
    nonzero_symbols: Iterable[str],
) -> bool:
    """Return True if `den` is provably nonzero under declared assumptions."""
    if den.is_nonzero is True or den.is_positive is True or den.is_negative is True:
        return True
    if den.is_number and den != 0:
        return True
    allowed = set(positive_symbols) | set(nonzero_symbols)
    if den.is_Mul or den.is_Pow or den.is_Symbol:
        factors = den.as_ordered_factors()
        return all(
            (f.is_number and f != 0)
            or (f.is_Symbol and f.name in allowed)
            or (f.is_Pow and f.base.is_Symbol and f.base.name in allowed)
            for f in factors
        )
    return False


def check_symbolic_equivalence(
    expr_a: sp.Basic | sp.Equality,
    expr_b: sp.Basic | sp.Equality,
    *,
    positive_symbols: Iterable[str] = (),
    real_symbols: Iterable[str] = (),
    nonzero_symbols: Iterable[str] = (),
) -> EquivalenceResult:
    """Staged symbolic equivalence check: structural -> polynomial -> rational -> log/exp -> simplify fallback."""
    a_norm = (expr_a.lhs - expr_a.rhs) if isinstance(expr_a, sp.Equality) else expr_a
    b_norm = (expr_b.lhs - expr_b.rhs) if isinstance(expr_b, sp.Equality) else expr_b

    # Stage 1: Apply explicit domain assumptions and check structural equality / indeterminates
    a_assumed = _apply_symbol_assumptions(
        a_norm,
        positive_symbols=positive_symbols,
        real_symbols=real_symbols,
        nonzero_symbols=nonzero_symbols,
    )
    b_assumed = _apply_symbol_assumptions(
        b_norm,
        positive_symbols=positive_symbols,
        real_symbols=real_symbols,
        nonzero_symbols=nonzero_symbols,
    )
    raw_diff = a_assumed - b_assumed
    if _contains_indeterminate(raw_diff):
        return EquivalenceResult(
            status="inconclusive",
            difference_latex=sp.latex(raw_diff),
            details="Expression contains indeterminate or infinite terms.",
        )
    if a_norm == b_norm:
        return EquivalenceResult(
            status="equivalent",
            difference_latex="0",
            details="Expressions are structurally identical.",
        )

    # Stage 2: Targeted polynomial expansion for polynomial differences
    if raw_diff == 0 or raw_diff.is_polynomial():
        expanded = sp.expand(raw_diff)
        if expanded == 0:
            _, raw_den_a = sp.fraction(sp.together(a_norm) if a_norm.is_Add else a_norm)
            _, raw_den_b = sp.fraction(sp.together(b_norm) if b_norm.is_Add else b_norm)
            if not raw_den_a.free_symbols and not raw_den_b.free_symbols:
                return EquivalenceResult(
                    status="equivalent",
                    difference_latex="0",
                    details="Polynomial difference expanded to 0.",
                )
        if expanded != 0:
            return EquivalenceResult(
                status="not_equivalent",
                difference_latex=sp.latex(expanded),
                details="Polynomial symbolic difference is non-zero.",
            )

    # Stage 3: Rational-function normalization with explicit denominator nonzero verification
    # When expressions share a single opaque log(x) atom (e.g. log(b)/k), treat it as an
    # algebraic generator so rational cancellation runs in O(ms) without losing log-domain safety.
    log_atoms = raw_diff.atoms(sp.log)
    rational_candidate = raw_diff
    can_conclude_nonzero_with_logs = True
    if log_atoms and not raw_diff.has(sp.exp):
        log_subs = {atom: sp.Symbol(f"__log_gen_{i}", real=True) for i, atom in enumerate(sorted(log_atoms, key=str))}
        rational_candidate = raw_diff.xreplace(log_subs)
        can_conclude_nonzero_with_logs = len(log_atoms) == 1

    if rational_candidate.is_rational_function():
        combined = sp.together(rational_candidate)
        num, den = sp.fraction(combined)
        if den == 0:
            return EquivalenceResult(
                status="inconclusive",
                difference_latex=sp.latex(raw_diff),
                details="Rational difference has zero denominator.",
            )
        num_expanded = sp.expand(num)
        if num_expanded == 0:
            _, raw_den_a = sp.fraction(sp.together(a_norm) if a_norm.is_Add else a_norm)
            _, raw_den_b = sp.fraction(sp.together(b_norm) if b_norm.is_Add else b_norm)
            den_a_in = raw_den_a.xreplace(log_subs) if (log_atoms and not raw_diff.has(sp.exp)) else raw_den_a
            den_b_in = raw_den_b.xreplace(log_subs) if (log_atoms and not raw_diff.has(sp.exp)) else raw_den_b
            den_a = _apply_symbol_assumptions(
                den_a_in,
                positive_symbols=positive_symbols,
                real_symbols=real_symbols,
                nonzero_symbols=nonzero_symbols,
            )
            den_b = _apply_symbol_assumptions(
                den_b_in,
                positive_symbols=positive_symbols,
                real_symbols=real_symbols,
                nonzero_symbols=nonzero_symbols,
            )
            same_zero_locus = False
            if den_a != 0 and den_b != 0:
                q_num, q_den = sp.fraction(sp.cancel(den_a / den_b))
                same_zero_locus = _is_denominator_nonzero(
                    q_num, positive_symbols=positive_symbols, nonzero_symbols=nonzero_symbols
                ) and _is_denominator_nonzero(
                    q_den, positive_symbols=positive_symbols, nonzero_symbols=nonzero_symbols
                )
            both_denominators_nonzero = (
                _is_denominator_nonzero(den_a, positive_symbols=positive_symbols, nonzero_symbols=nonzero_symbols)
                and _is_denominator_nonzero(den_b, positive_symbols=positive_symbols, nonzero_symbols=nonzero_symbols)
            )
            if both_denominators_nonzero or same_zero_locus:
                return EquivalenceResult(
                    status="equivalent",
                    difference_latex="0",
                    details="Rational difference simplified to 0 with preserved denominator domain.",
                )
            return EquivalenceResult(
                status="inconclusive",
                difference_latex=sp.latex(raw_diff),
                details="Rational numerator is 0, but denominator restrictions differ or nonzero conditions are not declared.",
            )
        if can_conclude_nonzero_with_logs:
            diff_out = num_expanded / den if not log_atoms else sp.together(raw_diff)
            return EquivalenceResult(
                status="not_equivalent",
                difference_latex=sp.latex(diff_out),
                details="Rational symbolic difference is non-zero.",
            )

    # Stage 4: Domain-safe logarithmic/exponential simplification (force=False)
    if raw_diff.has(sp.log, sp.exp):
        log_exp_diff = sp.simplify(
            sp.powsimp(sp.logcombine(sp.expand_log(raw_diff, force=False), force=False), force=False)
        )
        if log_exp_diff == 0:
            return EquivalenceResult(
                status="equivalent",
                difference_latex="0",
                details="Logarithmic/exponential difference simplified to 0 under declared assumptions.",
            )

    # Stage 5: General simplify() fallback for non-polynomial, non-rational expressions
    diff = sp.simplify(raw_diff)
    if diff == 0:
        return EquivalenceResult(
            status="equivalent",
            difference_latex="0",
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
    if diff.is_Mul or diff.is_Pow or diff.is_Symbol:
        allowed_nz = set(positive_symbols) | set(nonzero_symbols)
        factors = diff.as_ordered_factors()
        if all(
            (f.is_number and f != 0)
            or isinstance(f, sp.exp)
            or (f.is_Symbol and f.name in allowed_nz)
            or (f.is_Pow and ((f.base.is_Symbol and f.base.name in allowed_nz) or isinstance(f.base, sp.exp)))
            for f in factors
        ):
            return EquivalenceResult(
                status="not_equivalent",
                difference_latex=sp.latex(diff),
                details="Product of nonzero/exponential/declared-nonzero factors is provably non-zero.",
            )

    return EquivalenceResult(
        status="inconclusive",
        difference_latex=sp.latex(diff),
        details="SymPy could not conclusively prove or disprove zero difference (e.g., branch/domain-dependent expression).",
    )
