"""Controlled AST-to-SymPy converter using allowlisted SymPy constructors."""

from __future__ import annotations

import sympy as sp

from app.input_pipeline.expression_parser import (
    BinaryOpNode,
    EqualityNode,
    ExprNode,
    FunctionCallNode,
    NumberNode,
    PartialDerivativeNode,
    SymbolNode,
    UnaryOpNode,
)
from app.mathematics.symbol_identity import ResolvedSymbolIdentity, make_sympy_symbol_name


class ExpressionBuildError(ValueError):
    """Raised when an AST cannot be converted safely into SymPy."""


def _collect_derivative_dependents(node: ExprNode, out: dict[str, set[str]]) -> None:
    if isinstance(node, UnaryOpNode):
        _collect_derivative_dependents(node.operand, out)
    elif isinstance(node, BinaryOpNode):
        _collect_derivative_dependents(node.left, out)
        _collect_derivative_dependents(node.right, out)
    elif isinstance(node, EqualityNode):
        _collect_derivative_dependents(node.lhs, out)
        _collect_derivative_dependents(node.rhs, out)
    elif isinstance(node, FunctionCallNode):
        for a in node.args:
            _collect_derivative_dependents(a, out)
    elif isinstance(node, PartialDerivativeNode):
        dep = node.dependent
        if isinstance(dep, SymbolNode):
            sname = make_sympy_symbol_name(dep)
            out.setdefault(sname, set())
            for v, _ in node.variables:
                out[sname].add(make_sympy_symbol_name(v))


def ast_to_sympy(
    ast: ExprNode,
    identities: dict[str, ResolvedSymbolIdentity],
) -> tuple[sp.Basic | sp.Equality, dict[str, ResolvedSymbolIdentity]]:
    """Convert a validated ExprNode AST into a SymPy object without undeclared assumptions."""
    # Track which symbols appear as differentiated fields so they become sp.Function
    deriv_deps: dict[str, set[str]] = {}
    _collect_derivative_dependents(ast, deriv_deps)

    sym_cache: dict[str, sp.Symbol] = {}

    def get_sym(sympy_name: str) -> sp.Symbol:
        if sympy_name not in sym_cache:
            # Never invent undeclared assumptions (positive, real, nonzero, etc.)
            sym_cache[sympy_name] = sp.Symbol(sympy_name)
        return sym_cache[sympy_name]

    def convert(node: ExprNode) -> sp.Basic:
        if isinstance(node, NumberNode):
            if "." in node.value:
                return sp.Float(node.value)
            return sp.Integer(int(node.value))

        if isinstance(node, SymbolNode):
            if node.is_imaginary:
                return sp.I
            sname = make_sympy_symbol_name(node)
            ident = identities.get(sname)
            if ident and ident.function_args:
                f = sp.Function(sname)
                return f(*(get_sym(a) for a in ident.function_args))
            if sname in deriv_deps:
                f = sp.Function(sname)
                args = sorted(deriv_deps[sname])
                return f(*(get_sym(a) for a in args))
            return get_sym(sname)

        if isinstance(node, UnaryOpNode):
            operand = convert(node.operand)
            return operand if node.op == "+" else -operand

        if isinstance(node, BinaryOpNode):
            left = convert(node.left)
            right = convert(node.right)
            if node.op == "+":
                return left + right
            if node.op == "-":
                return left - right
            if node.op == "*":
                return left * right
            if node.op == "/":
                if right == 0:
                    raise ExpressionBuildError("Division by zero in expression.")
                return left / right
            if node.op == "^":
                return left**right
            raise ExpressionBuildError(f"Unsupported binary operator '{node.op}'.")

        if isinstance(node, FunctionCallNode):
            if node.base_symbol is not None:
                sname = make_sympy_symbol_name(node.base_symbol)
                f = sp.Function(sname)
                return f(*(convert(a) for a in node.args))
            if node.func_name == "exp":
                if len(node.args) != 1:
                    raise ExpressionBuildError("exp expects 1 argument.")
                return sp.exp(convert(node.args[0]))
            if node.func_name == "log":
                if len(node.args) != 1:
                    raise ExpressionBuildError("log expects 1 argument.")
                return sp.log(convert(node.args[0]))
            if node.func_name == "sqrt":
                if len(node.args) != 1:
                    raise ExpressionBuildError("sqrt expects 1 argument.")
                return sp.sqrt(convert(node.args[0]))
            raise ExpressionBuildError(f"Unsupported function '{node.func_name}'.")

        if isinstance(node, PartialDerivativeNode):
            dep_expr = convert(node.dependent)
            diff_args: list[tuple[sp.Symbol, int]] = [
                (get_sym(make_sympy_symbol_name(var_sym)), order)
                for var_sym, order in node.variables
            ]
            return sp.Derivative(dep_expr, *diff_args)

        raise ExpressionBuildError(f"Unsupported AST node '{type(node).__name__}'.")

    if isinstance(ast, EqualityNode):
        lhs = convert(ast.lhs)
        rhs = convert(ast.rhs)
        return sp.Eq(lhs, rhs), identities

    return convert(ast), identities
