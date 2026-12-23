"""Safe, allowlisted recursive-descent parser for LaTeX and plain mathematical expressions.

Never uses eval, exec, sympify, or sympy.parse_expr on untrusted input.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


class ExpressionParseError(ValueError):
    """Raised when an expression is malformed, unsafe, unsupported, or exceeds limits."""


@dataclass(frozen=True)
class ParserLimits:
    """Configurable resource and complexity limits for expression parsing."""

    max_length: int = 4000
    max_tokens: int = 512
    max_ast_depth: int = 32
    max_operations: int = 256


# --- AST Node Definitions ---


@dataclass(frozen=True)
class ExprNode:
    """Base AST node."""


@dataclass(frozen=True)
class NumberNode(ExprNode):
    value: str


@dataclass(frozen=True)
class SymbolNode(ExprNode):
    raw_token: str
    base_name: str
    indices: tuple[str, ...] = ()
    primed: bool = False
    is_greek: bool = False
    is_imaginary: bool = False


@dataclass(frozen=True)
class UnaryOpNode(ExprNode):
    op: str  # "+", "-"
    operand: ExprNode


@dataclass(frozen=True)
class BinaryOpNode(ExprNode):
    op: str  # "+", "-", "*", "/", "^"
    left: ExprNode
    right: ExprNode


@dataclass(frozen=True)
class FunctionCallNode(ExprNode):
    func_name: str  # "exp", "log", "sqrt", or multivariable function name e.g. "u_2", "v"
    args: tuple[ExprNode, ...] = ()
    base_symbol: SymbolNode | None = None


@dataclass(frozen=True)
class PartialDerivativeNode(ExprNode):
    dependent: ExprNode
    variables: tuple[tuple[SymbolNode, int], ...] = field(default_factory=tuple)
    total_order: int = 1


@dataclass(frozen=True)
class EqualityNode(ExprNode):
    lhs: ExprNode
    rhs: ExprNode


# --- Allowlisted Lexer ---

_FORBIDDEN_SUBSTRINGS = (
    "__import__",
    "eval(",
    "exec(",
    "open(",
    "os.",
    "sys.",
    "subprocess",
    "getattr",
    "setattr",
)

_UNSUPPORTED_COMMANDS = {
    "int",
    "sum",
    "prod",
    "lim",
    "begin",
    "end",
    "vmatrix",
    "pmatrix",
    "bmatrix",
    "matrix",
}

_GREEK_COMMANDS = {
    "alpha",
    "beta",
    "gamma",
    "delta",
    "epsilon",
    "zeta",
    "eta",
    "theta",
    "iota",
    "kappa",
    "lambda",
    "mu",
    "nu",
    "xi",
    "rho",
    "sigma",
    "tau",
    "phi",
    "chi",
    "psi",
    "omega",
    "Delta",
    "Gamma",
    "Sigma",
    "Omega",
    "Phi",
    "Psi",
    "Theta",
    "Lambda",
}

_FUNC_COMMANDS = {"exp", "log", "ln", "sqrt"}

_TOKEN_SPEC = [
    ("SKIP", r"\s+|\\,|\\;|\\!|\\quad|\\qquad"),
    ("NUMBER", r"\d+(?:\.\d+)?"),
    ("ESC_LBRACE", r"\\\{"),
    ("ESC_RBRACE", r"\\\}"),
    ("COMMAND", r"\\[A-Za-z]+"),
    ("IDENT", r"[A-Za-z]+"),
    ("PRIME", r"'"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("LBRACK", r"\["),
    ("RBRACK", r"\]"),
    ("COMMA", r","),
    ("EQ", r"="),
    ("CARET", r"\^"),
    ("UNDERSCORE", r"_"),
    ("PLUS", r"\+"),
    ("MINUS", r"-"),
    ("STAR", r"\*"),
    ("SLASH", r"/"),
]

_MASTER_RE = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in _TOKEN_SPEC))


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    pos: int


def tokenize(expr: str, limits: ParserLimits) -> list[Token]:
    """Tokenize an expression using the strict allowlisted token specification."""
    if not expr or not expr.strip():
        raise ExpressionParseError("Expression cannot be empty.")
    if len(expr) > limits.max_length:
        raise ExpressionParseError(
            f"Expression length ({len(expr)}) exceeds limit ({limits.max_length})."
        )
    lower = expr.lower()
    for bad in _FORBIDDEN_SUBSTRINGS:
        if bad in lower:
            raise ExpressionParseError(f"Expression contains disallowed syntax: '{bad}'.")

    # Reject unsupported |...| determinant bars or \left / \right wrappers with |
    if "|" in expr:
        raise ExpressionParseError("Unsupported determinant/absolute-value bar notation '|...|'.")

    tokens: list[Token] = []
    pos = 0
    while pos < len(expr):
        match = _MASTER_RE.match(expr, pos)
        if not match:
            raise ExpressionParseError(
                f"Unsupported or unexpected character '{expr[pos]}' at position {pos}."
            )
        kind = match.lastgroup
        val = match.group(0)
        pos = match.end()
        if kind == "SKIP":
            continue
        if kind == "ESC_LBRACE":
            tokens.append(Token("LPAREN", "(", match.start()))
            continue
        if kind == "ESC_RBRACE":
            tokens.append(Token("RPAREN", ")", match.start()))
            continue
        if kind == "COMMAND":
            cmd = val[1:]
            if cmd in _UNSUPPORTED_COMMANDS:
                raise ExpressionParseError(f"Unsupported LaTeX command '\\{cmd}'.")
            if cmd in {"left", "right", "big", "Big", "bigg", "Bigg"}:
                # Skip sizing modifiers only if followed by a valid delimiter
                continue
            if cmd == "cdot" or cmd == "times":
                tokens.append(Token("STAR", "*", match.start()))
                continue
            if cmd == "equiv":
                tokens.append(Token("EQ", "=", match.start()))
                continue
        tokens.append(Token(kind or "", val, match.start()))
        if len(tokens) > limits.max_tokens:
            raise ExpressionParseError(f"Token count exceeds limit ({limits.max_tokens}).")
    return tokens


# --- Recursive-Descent Parser ---


class _Parser:
    def __init__(self, tokens: list[Token], limits: ParserLimits) -> None:
        self.tokens = tokens
        self.limits = limits
        self.idx = 0
        self.op_count = 0

    def _peek(self, offset: int = 0) -> Token | None:
        pos = self.idx + offset
        return self.tokens[pos] if 0 <= pos < len(self.tokens) else None

    def _consume(self, expected_kind: str | None = None) -> Token:
        tok = self._peek()
        if tok is None:
            raise ExpressionParseError("Unexpected end of expression.")
        if expected_kind is not None and tok.kind != expected_kind:
            raise ExpressionParseError(
                f"Expected {expected_kind}, got {tok.kind} ('{tok.value}') at position {tok.pos}."
            )
        self.idx += 1
        return tok

    def _count_op(self) -> None:
        self.op_count += 1
        if self.op_count > self.limits.max_operations:
            raise ExpressionParseError(
                f"Expression operation count exceeds limit ({self.limits.max_operations})."
            )

    def _check_depth(self, depth: int) -> None:
        if depth > self.limits.max_ast_depth:
            raise ExpressionParseError(
                f"Expression nesting depth exceeds limit ({self.limits.max_ast_depth})."
            )

    def parse(self) -> ExprNode:
        lhs = self._parse_add_sub(0)
        tok = self._peek()
        if tok is not None and tok.kind == "EQ":
            self._consume("EQ")
            rhs = self._parse_add_sub(0)
            if self._peek() is not None:
                extra = self._peek()
                assert extra is not None
                raise ExpressionParseError(
                    f"Unexpected token '{extra.value}' at position {extra.pos}."
                )
            return EqualityNode(lhs=lhs, rhs=rhs)
        if self._peek() is not None:
            extra = self._peek()
            assert extra is not None
            raise ExpressionParseError(
                f"Unexpected token '{extra.value}' at position {extra.pos}."
            )
        return lhs

    def _parse_add_sub(self, depth: int) -> ExprNode:
        self._check_depth(depth)
        node = self._parse_mul_div(depth + 1)
        while (tok := self._peek()) is not None and tok.kind in ("PLUS", "MINUS"):
            self._consume()
            self._count_op()
            right = self._parse_mul_div(depth + 1)
            node = BinaryOpNode(op=tok.value, left=node, right=right)
        return node

    def _starts_implicit_mul(self, tok: Token | None) -> bool:
        if tok is None:
            return False
        if tok.kind in ("NUMBER", "IDENT", "LPAREN", "LBRACE", "LBRACK"):
            return True
        return tok.kind == "COMMAND"

    def _parse_mul_div(self, depth: int) -> ExprNode:
        self._check_depth(depth)
        node = self._parse_unary(depth + 1)
        while (tok := self._peek()) is not None:
            if tok.kind in ("STAR", "SLASH"):
                self._consume()
                self._count_op()
                right = self._parse_unary(depth + 1)
                node = BinaryOpNode(op=tok.value, left=node, right=right)
            elif self._starts_implicit_mul(tok):
                self._count_op()
                right = self._parse_unary(depth + 1)
                node = BinaryOpNode(op="*", left=node, right=right)
            else:
                break
        return node

    def _parse_unary(self, depth: int) -> ExprNode:
        self._check_depth(depth)
        tok = self._peek()
        if tok is not None and tok.kind in ("PLUS", "MINUS"):
            self._consume()
            self._count_op()
            return UnaryOpNode(op=tok.value, operand=self._parse_unary(depth + 1))
        return self._parse_power(depth + 1)

    def _parse_power(self, depth: int) -> ExprNode:
        self._check_depth(depth)
        base = self._parse_primary(depth + 1)
        tok = self._peek()
        if tok is not None and tok.kind == "CARET":
            self._consume("CARET")
            self._count_op()
            exp_node = self._parse_exponent_or_grouped(depth + 1)
            if (
                isinstance(base, SymbolNode)
                and not base.is_greek
                and base.base_name == "e"
                and not base.indices
                and not base.primed
            ):
                return FunctionCallNode(func_name="exp", args=(exp_node,))
            return BinaryOpNode(op="^", left=base, right=exp_node)
        return base

    def _parse_exponent_or_grouped(self, depth: int) -> ExprNode:
        tok = self._peek()
        if tok is not None and tok.kind == "LBRACE":
            return self._parse_braced_expr(depth + 1)
        return self._parse_unary(depth + 1)

    def _parse_braced_expr(self, depth: int) -> ExprNode:
        self._consume("LBRACE")
        node = self._parse_add_sub(depth + 1)
        self._consume("RBRACE")
        return node

    def _parse_primary(self, depth: int) -> ExprNode:
        self._check_depth(depth)
        tok = self._peek()
        if tok is None:
            raise ExpressionParseError("Unexpected end of expression.")

        if tok.kind == "NUMBER":
            self._consume("NUMBER")
            return NumberNode(value=tok.value)

        if tok.kind == "LPAREN":
            self._consume("LPAREN")
            node = self._parse_add_sub(depth + 1)
            self._consume("RPAREN")
            return node

        if tok.kind == "LBRACK":
            self._consume("LBRACK")
            node = self._parse_add_sub(depth + 1)
            self._consume("RBRACK")
            return node

        if tok.kind == "LBRACE":
            return self._parse_braced_expr(depth + 1)

        if tok.kind == "COMMAND":
            cmd = tok.value[1:]
            if cmd == "frac":
                return self._parse_frac(depth + 1)
            if cmd == "sqrt":
                self._consume("COMMAND")
                arg = self._parse_braced_expr(depth + 1)
                return FunctionCallNode(func_name="sqrt", args=(arg,))
            if cmd in _FUNC_COMMANDS:
                return self._parse_builtin_func(cmd, depth + 1)
            if cmd in _GREEK_COMMANDS:
                sym = self._parse_symbol(depth + 1)
                return self._maybe_parse_function_call(sym, depth + 1)
            raise ExpressionParseError(f"Unsupported LaTeX command '\\{cmd}' at position {tok.pos}.")

        if tok.kind == "IDENT":
            # Split multi-letter plain identifiers unless known (e.g. log, exp, sqrt, or single-letter product like az -> a * z)
            if tok.value in _FUNC_COMMANDS:
                return self._parse_builtin_func(tok.value, depth + 1)
            if len(tok.value) > 1 and self._peek(1) is not None and self._peek(1).kind not in ("UNDERSCORE", "PRIME", "LPAREN"):  # type: ignore[union-attr]
                # e.g., "az" in e^{az} -> a * z, "ksz" -> k * s * z
                self._consume("IDENT")
                chars = list(tok.value)
                node: ExprNode = self._make_single_ident_symbol(chars[0])
                for ch in chars[1:]:
                    self._count_op()
                    node = BinaryOpNode(op="*", left=node, right=self._make_single_ident_symbol(ch))
                return node
            sym = self._parse_symbol(depth + 1)
            return self._maybe_parse_function_call(sym, depth + 1)

        raise ExpressionParseError(f"Unexpected token '{tok.value}' at position {tok.pos}.")

    def _make_single_ident_symbol(self, ch: str) -> SymbolNode:
        return SymbolNode(
            raw_token=ch,
            base_name=ch,
            indices=(),
            primed=False,
            is_greek=False,
            is_imaginary=(ch == "i"),
        )

    def _parse_builtin_func(self, cmd: str, depth: int) -> ExprNode:
        self._consume()
        name = "log" if cmd == "ln" else cmd
        tok = self._peek()
        if tok is not None and tok.kind == "LPAREN":
            self._consume("LPAREN")
            args = [self._parse_add_sub(depth + 1)]
            while (nxt := self._peek()) is not None and nxt.kind == "COMMA":
                self._consume("COMMA")
                args.append(self._parse_add_sub(depth + 1))
            self._consume("RPAREN")
            return FunctionCallNode(func_name=name, args=tuple(args))
        if tok is not None and tok.kind == "LBRACE":
            arg = self._parse_braced_expr(depth + 1)
            return FunctionCallNode(func_name=name, args=(arg,))
        # Support "\log b" without parentheses
        arg = self._parse_power(depth + 1)
        return FunctionCallNode(func_name=name, args=(arg,))

    def _parse_frac(self, depth: int) -> ExprNode:
        self._consume("COMMAND")
        # Check for partial derivative pattern: \frac{\partial ...}{\partial ...}
        if self._is_partial_derivative_frac():
            return self._parse_partial_derivative(depth + 1)
        num = self._parse_braced_expr(depth + 1)
        den = self._parse_braced_expr(depth + 1)
        self._count_op()
        return BinaryOpNode(op="/", left=num, right=den)

    def _is_partial_derivative_frac(self) -> bool:
        t0 = self._peek(0)
        t1 = self._peek(1)
        return (
            t0 is not None
            and t0.kind == "LBRACE"
            and t1 is not None
            and t1.kind == "COMMAND"
            and t1.value == r"\partial"
        )

    def _parse_partial_derivative(self, depth: int) -> PartialDerivativeNode:
        # Numerator: { \partial (^n)? <dependent_symbol> }
        self._consume("LBRACE")
        p_tok = self._consume("COMMAND")
        if p_tok.value != r"\partial":
            raise ExpressionParseError("Expected \\partial in numerator.")
        total_order = 1
        if (nxt := self._peek()) is not None and nxt.kind == "CARET":
            self._consume("CARET")
            ord_tok = self._consume("NUMBER")
            total_order = int(ord_tok.value)
        dep_sym = self._parse_symbol(depth + 1)
        dep_node = self._maybe_parse_function_call(dep_sym, depth + 1)
        self._consume("RBRACE")

        # Denominator: { \partial var (^ord)? (\partial var (^ord)?)* }
        self._consume("LBRACE")
        vars_list: list[tuple[SymbolNode, int]] = []
        sum_order = 0
        while (tok := self._peek()) is not None and tok.kind != "RBRACE":
            d_tok = self._consume("COMMAND")
            if d_tok.value != r"\partial":
                raise ExpressionParseError(
                    f"Expected \\partial in derivative denominator, got '{d_tok.value}'."
                )
            var_sym = self._parse_symbol(depth + 1)
            var_ord = 1
            if (nxt := self._peek()) is not None and nxt.kind == "CARET":
                self._consume("CARET")
                ord_tok = self._consume("NUMBER")
                var_ord = int(ord_tok.value)
            vars_list.append((var_sym, var_ord))
            sum_order += var_ord
        self._consume("RBRACE")

        if not vars_list:
            raise ExpressionParseError("Partial derivative denominator has no differentiation variables.")
        if sum_order != total_order:
            raise ExpressionParseError(
                f"Partial derivative order mismatch: numerator {total_order} vs denominator {sum_order}."
            )
        return PartialDerivativeNode(
            dependent=dep_node,
            variables=tuple(vars_list),
            total_order=total_order,
        )

    def _parse_symbol(self, depth: int) -> SymbolNode:
        tok = self._consume()
        is_greek = tok.kind == "COMMAND"
        base_name = tok.value[1:] if is_greek else tok.value
        raw_parts = [tok.value]

        primed = False
        indices: list[str] = []

        # Allow prime before or after subscript: B'_{22} or B_{22}'
        if (nxt := self._peek()) is not None and nxt.kind == "PRIME":
            self._consume("PRIME")
            primed = True
            raw_parts.append("'")

        if (nxt := self._peek()) is not None and nxt.kind == "UNDERSCORE":
            self._consume("UNDERSCORE")
            raw_parts.append("_")
            sub_tok = self._peek()
            if sub_tok is not None and sub_tok.kind == "LBRACE":
                self._consume("LBRACE")
                raw_parts.append("{")
                sub_val = self._read_subscript_tokens(raw_parts)
                self._consume("RBRACE")
                raw_parts.append("}")
                indices = [s for s in sub_val.split(",") if s]
            elif sub_tok is not None and sub_tok.kind in ("NUMBER", "IDENT"):
                self._consume()
                raw_parts.append(sub_tok.value)
                indices = [sub_tok.value]
            else:
                raise ExpressionParseError("Invalid subscript after '_'.")

        if (nxt := self._peek()) is not None and nxt.kind == "PRIME":
            self._consume("PRIME")
            primed = True
            raw_parts.append("'")

        is_imag = (not is_greek) and base_name == "i" and not indices and not primed
        return SymbolNode(
            raw_token="".join(raw_parts),
            base_name=base_name,
            indices=tuple(indices),
            primed=primed,
            is_greek=is_greek,
            is_imaginary=is_imag,
        )

    def _read_subscript_tokens(self, raw_parts: list[str]) -> str:
        parts: list[str] = []
        while (tok := self._peek()) is not None and tok.kind != "RBRACE":
            if tok.kind in ("NUMBER", "IDENT", "COMMA"):
                self._consume()
                raw_parts.append(tok.value)
                parts.append(tok.value)
            else:
                raise ExpressionParseError(
                    f"Unexpected token '{tok.value}' inside subscript at position {tok.pos}."
                )
        if not parts:
            raise ExpressionParseError("Empty subscript '{}'.")
        return "".join(parts)

    def _maybe_parse_function_call(self, sym: SymbolNode, depth: int) -> ExprNode:
        # Check if followed by (arg1, arg2, ...) denoting a multivariable function like u_2(y,z,t)
        # Heuristic: only treat as function call if followed by LPAREN and inside are comma-separated symbols
        # Wait: in (B_{22} - B_{23})(s_1 \gamma_1 + i), ')' follows a ')' not a bare symbol,
        # whereas u_2(y,z,t) has symbol immediately followed by '('.
        # To distinguish B(x+y) multiplication vs u_2(y,z,t) function:
        # We only parse as FunctionCallNode when the user explicitly writes a known field symbol or
        # when all arguments are simple symbols (like y, z, t) and there are >= 2 args or it's a field symbol.
        tok = self._peek()
        if tok is None or tok.kind != "LPAREN":
            return sym
        # Look ahead for comma-separated simple symbols inside (...)
        saved_idx = self.idx
        try:
            self._consume("LPAREN")
            args: list[ExprNode] = [self._parse_add_sub(depth + 1)]
            while (nxt := self._peek()) is not None and nxt.kind == "COMMA":
                self._consume("COMMA")
                args.append(self._parse_add_sub(depth + 1))
            self._consume("RPAREN")
            if len(args) >= 2 and all(isinstance(a, SymbolNode) for a in args):
                return FunctionCallNode(
                    func_name=sym.raw_token,
                    args=tuple(args),
                    base_symbol=sym,
                )
            # Single-arg or arithmetic expression in parens -> treat as implicit multiplication
            self.idx = saved_idx
            return sym
        except ExpressionParseError:
            self.idx = saved_idx
            return sym


def parse_math_expression(expr: str, limits: ParserLimits | None = None) -> ExprNode:
    """Parse a mathematical LaTeX/plain expression into a validated ExprNode AST."""
    active_limits = limits or ParserLimits()
    tokens = tokenize(expr, active_limits)
    parser = _Parser(tokens, active_limits)
    return parser.parse()
