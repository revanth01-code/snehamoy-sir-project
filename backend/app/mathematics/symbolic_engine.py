"""Generic, data-driven symbolic mathematics engine with correction-status enforcement."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import sympy as sp

from app.input_pipeline.expression_parser import ParserLimits, parse_math_expression
from app.knowledge.registry import BlockingCorrection, KnowledgeRegistry
from app.mathematics.expression_builder import ast_to_sympy
from app.mathematics.provenance import TransformationStep
from app.mathematics.symbol_identity import ResolvedSymbolIdentity, resolve_ast_symbols


class BlockedDerivationError(RuntimeError):
    """Raised when an operation depends on unapproved/needs_review KB records."""

    def __init__(self, message: str, blockers: list[BlockingCorrection]) -> None:
        super().__init__(message)
        self.blockers = blockers


class SymbolicOperationError(ValueError):
    """Raised when a symbolic operation or its operands are invalid."""


@dataclass(frozen=True)
class SymbolicResult:
    """Result of a single validated symbolic operation."""

    expr: sp.Basic | sp.Equality
    latex: str
    step: TransformationStep
    domain_restrictions: list[str] = field(default_factory=list)


def _extract_domain_restrictions(expr: sp.Basic | sp.Equality) -> list[str]:
    """Collect explicit domain restrictions (non-zero denominators, log args, fractional powers)."""
    restrictions: list[str] = []
    seen: set[str] = set()
    target = (expr.lhs - expr.rhs) if isinstance(expr, sp.Equality) else expr

    for node in sp.preorder_traversal(target):
        if isinstance(node, sp.Pow) and node.exp.is_number and node.exp < 0:
            cond = f"{sp.latex(node.base)} \\neq 0"
            if cond not in seen:
                seen.add(cond)
                restrictions.append(cond)
        elif isinstance(node, sp.Pow) and isinstance(node.exp, sp.Rational) and node.exp.q % 2 == 0:
            cond = f"branch/domain constraint on ({sp.latex(node.base)})^{{{sp.latex(node.exp)}}}"
            if cond not in seen:
                seen.add(cond)
                restrictions.append(cond)
        elif isinstance(node, sp.log):
            cond = f"{sp.latex(node.args[0])} \\neq 0"
            if cond not in seen:
                seen.add(cond)
                restrictions.append(cond)

    return restrictions


class SymbolicEngine:
    """Generic symbolic transformation engine backed by KnowledgeRegistry."""

    def __init__(self, registry: KnowledgeRegistry, parser_limits: ParserLimits | None = None) -> None:
        self.registry = registry
        self.parser_limits = parser_limits or ParserLimits()
        self._step_counter = 0

    def _next_step_id(self) -> str:
        self._step_counter += 1
        return f"STEP_{self._step_counter:04d}"

    def assert_equations_unblocked(self, equation_ids: list[str]) -> list[str]:
        """Verify dependency closure has no unverified or unapproved records; return required assumptions."""
        for eid in equation_ids:
            if self.registry.get_equation(eid) is None:
                raise SymbolicOperationError(f"Unknown knowledge-base equation ID '{eid}'.")
        blockers = self.registry.get_blocking_corrections(equation_ids)
        if blockers:
            corr_ids = sorted({b.correction_id for b in blockers if b.correction_id})
            raise BlockedDerivationError(
                f"Operation blocked by unapproved/needs_review records ({corr_ids or 'needs_review'}).",
                blockers=blockers,
            )
        return [a.id for a in self.registry.get_required_assumptions(equation_ids)]

    def parse_to_sympy(
        self,
        latex_expr: str,
        extra_function_args: dict[str, tuple[str, ...]] | None = None,
    ) -> tuple[sp.Basic | sp.Equality, dict[str, ResolvedSymbolIdentity]]:
        """Safely parse LaTeX/plain expression, resolve symbols, and convert to SymPy."""
        ast = parse_math_expression(latex_expr, limits=self.parser_limits)
        identities = resolve_ast_symbols(ast, self.registry, extra_function_args=extra_function_args)
        return ast_to_sympy(ast, identities)

    def load_kb_equation(
        self,
        eq_id: str,
        extra_function_args: dict[str, tuple[str, ...]] | None = None,
    ) -> tuple[sp.Basic | sp.Equality, dict[str, ResolvedSymbolIdentity], list[str]]:
        """Load a verified, unblocked KB equation dynamically and convert it to SymPy."""
        assumptions = self.assert_equations_unblocked([eq_id])
        eq_rec = self.registry.get_equation(eq_id)
        assert eq_rec is not None
        expr, identities = self.parse_to_sympy(eq_rec.latex, extra_function_args=extra_function_args)
        return expr, identities, assumptions

    def _record(
        self,
        operation: str,
        operation_args: dict[str, Any],
        input_expr: sp.Basic | sp.Equality,
        output_expr: sp.Basic | sp.Equality,
        source_equation_ids: list[str],
        assumptions: list[str],
        extra_restrictions: list[str] | None = None,
    ) -> SymbolicResult:
        restrictions = _extract_domain_restrictions(input_expr)
        for r in _extract_domain_restrictions(output_expr):
            if r not in restrictions:
                restrictions.append(r)
        for r in extra_restrictions or []:
            if r not in restrictions:
                restrictions.append(r)

        step = TransformationStep(
            step_id=self._next_step_id(),
            operation=operation,
            operation_args={k: str(v) for k, v in operation_args.items()},
            input_latex=sp.latex(input_expr),
            output_latex=sp.latex(output_expr),
            source_equation_ids=list(source_equation_ids),
            assumptions=list(assumptions),
            domain_restrictions=restrictions,
            verification_status="verified",
            blocking_correction_ids=[],
        )
        return SymbolicResult(
            expr=output_expr,
            latex=sp.latex(output_expr),
            step=step,
            domain_restrictions=restrictions,
        )

    def substitute(
        self,
        expr: sp.Basic | sp.Equality,
        substitutions: dict[sp.Basic, sp.Basic],
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        out = expr.subs(substitutions)
        return self._record("substitute", {"substitutions": substitutions}, expr, out, eq_ids, assumptions)

    def expand(
        self,
        expr: sp.Basic | sp.Equality,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        out = sp.Eq(sp.expand(expr.lhs), sp.expand(expr.rhs)) if isinstance(expr, sp.Equality) else sp.expand(expr)
        return self._record("expand", {}, expr, out, eq_ids, assumptions)

    def simplify(
        self,
        expr: sp.Basic | sp.Equality,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        out = sp.Eq(sp.simplify(expr.lhs), sp.simplify(expr.rhs)) if isinstance(expr, sp.Equality) else sp.simplify(expr)
        return self._record("simplify", {}, expr, out, eq_ids, assumptions)

    def factor(
        self,
        expr: sp.Basic | sp.Equality,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        out = sp.Eq(sp.factor(expr.lhs), sp.factor(expr.rhs)) if isinstance(expr, sp.Equality) else sp.factor(expr)
        return self._record("factor", {}, expr, out, eq_ids, assumptions)

    def differentiate(
        self,
        expr: sp.Basic | sp.Equality,
        wrt: sp.Symbol,
        order: int = 1,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        if order < 1:
            raise SymbolicOperationError("Differentiation order must be >= 1.")
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        out = (
            sp.Eq(sp.diff(expr.lhs, wrt, order), sp.diff(expr.rhs, wrt, order))
            if isinstance(expr, sp.Equality)
            else sp.diff(expr, wrt, order)
        )
        return self._record("differentiate", {"wrt": wrt, "order": order}, expr, out, eq_ids, assumptions)

    def collect_coefficients(
        self,
        expr: sp.Basic | sp.Equality,
        wrt: sp.Symbol,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        target = (expr.lhs - expr.rhs) if isinstance(expr, sp.Equality) else expr
        collected = sp.collect(sp.expand(target), wrt)
        out: sp.Basic | sp.Equality = sp.Eq(collected, 0) if isinstance(expr, sp.Equality) else collected
        return self._record("collect_coefficients", {"wrt": wrt}, expr, out, eq_ids, assumptions)

    def rearrange_to_residual(
        self,
        eq: sp.Equality,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        if not isinstance(eq, sp.Equality):
            raise SymbolicOperationError("rearrange_to_residual requires a SymPy Equality.")
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        out = eq.lhs - eq.rhs
        return self._record("rearrange_to_residual", {}, eq, out, eq_ids, assumptions)

    def solve_for(
        self,
        eq: sp.Equality,
        target: sp.Symbol,
        source_equation_ids: list[str] | None = None,
    ) -> SymbolicResult:
        if not isinstance(eq, sp.Equality):
            raise SymbolicOperationError("solve_for requires a SymPy Equality.")
        eq_ids = source_equation_ids or []
        assumptions = self.assert_equations_unblocked(eq_ids) if eq_ids else []
        solutions = sp.solve(eq, target)
        if not solutions:
            raise SymbolicOperationError(f"Could not solve equation for '{target}'.")
        if len(solutions) > 1:
            raise SymbolicOperationError(
                f"Multiple solution branches ({len(solutions)}) found for '{target}'; branch selection required."
            )
        out = sp.Eq(target, solutions[0])
        return self._record("solve_for", {"target": target}, eq, out, eq_ids, assumptions)
