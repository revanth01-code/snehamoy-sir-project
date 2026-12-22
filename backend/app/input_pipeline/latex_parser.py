"""Stage 2: Safe deterministic LaTeX/math expression parser (no eval)."""

from __future__ import annotations

import re
from dataclasses import dataclass


class MalformedExpressionError(ValueError):
    """Raised when a mathematical expression is malformed or contains unsafe syntax."""


_FORBIDDEN_PATTERNS = (
    r"__import__",
    r"\beval\s*\(",
    r"\bexec\s*\(",
    r"\bopen\s*\(",
    r"\bos\.",
    r"\bsys\.",
    r"\bsubprocess\b",
)


@dataclass(frozen=True)
class ParsedExpression:
    raw_expression: str
    normalized_expression: str
    input_format: str
    is_equality: bool
    has_derivatives: bool
    has_determinant: bool
    lhs: str | None
    rhs: str | None


def _check_balanced_delimiters(expr: str) -> None:
    stack: list[str] = []
    pairs = {"{": "}", "(": ")", "[": "]"}
    closing = {v: k for k, v in pairs.items()}
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch == "\\":
            # Skip escaped delimiter like \{ or \}
            i += 2
            continue
        if ch in pairs:
            stack.append(ch)
        elif ch in closing:
            if not stack or stack[-1] != closing[ch]:
                raise MalformedExpressionError(f"Unbalanced delimiter '{ch}' in expression.")
            stack.pop()
        i += 1
    if stack:
        raise MalformedExpressionError(f"Unclosed delimiter '{stack[-1]}' in expression.")


def parse_expression(raw_expression: str, normalized_expression: str, input_format: str) -> ParsedExpression:
    """Safely validate and structure a LaTeX or plain-text mathematical expression."""
    if not normalized_expression:
        raise MalformedExpressionError("Expression cannot be empty.")

    for pattern in _FORBIDDEN_PATTERNS:
        if re.search(pattern, normalized_expression):
            raise MalformedExpressionError("Expression contains disallowed syntax.")

    _check_balanced_delimiters(normalized_expression)

    # Check top-level equality
    is_equality = "=" in normalized_expression and "\\equiv" not in normalized_expression
    if "\\equiv" in normalized_expression:
        is_equality = True

    lhs: str | None = None
    rhs: str | None = None
    if "=" in normalized_expression:
        parts = normalized_expression.split("=", 1)
        lhs = parts[0].strip()
        rhs = parts[1].strip()
        if not lhs or not rhs:
            raise MalformedExpressionError("Equality must have both left-hand and right-hand sides.")

    has_derivatives = any(
        tok in normalized_expression for tok in (r"\partial", r"\frac{d", r"\nabla")
    )
    has_determinant = (
        r"\begin{vmatrix}" in normalized_expression
        or bool(re.search(r"\|[^|]+\|", normalized_expression))
    )

    return ParsedExpression(
        raw_expression=raw_expression,
        normalized_expression=normalized_expression,
        input_format=input_format,
        is_equality=is_equality,
        has_derivatives=has_derivatives,
        has_determinant=has_determinant,
        lhs=lhs,
        rhs=rhs,
    )
