"""Stage 3: Symbol extraction and resolution against the KnowledgeRegistry."""

from __future__ import annotations

import re

from app.knowledge.registry import KnowledgeRegistry, SymbolResolution

# Structural LaTeX commands that are operators/formatting rather than physical symbols
_LATEX_KEYWORDS = {
    "frac", "partial", "text", "sqrt", "left", "right", "begin", "end",
    "vmatrix", "lim", "to", "infty", "at", "log", "exp", "sin", "cos",
    "equiv", "times", "cdot", "le", "ge", "neq", "in",
}

# Token pattern capturing primed/subscripted LaTeX symbols, Greek letters, and plain identifiers
_TOKEN_RE = re.compile(
    r"\\nabla\^2"
    r"|\\[A-Za-z]+(?:'|_\{?[A-Za-z0-9,]+\}?)*"
    r"|[A-Za-z]+(?:'|_\{?[A-Za-z0-9,]+\}?)*"
)


def _canonicalize_subscript_token(token: str) -> str:
    """Normalize braces and primes in extracted tokens for registry matching."""
    t = token.strip()
    if t == r"\nabla^2":
        return "nabla_sq"
    if t == "i":
        return "i_unit"
    # Normalize \epsilon_{1} -> \epsilon_1
    t = re.sub(r"_\{([A-Za-z0-9,]+)\}", r"_\1", t)
    # Normalize B'_{22} or B'_{ij} -> B_prime_ij if matching family, or keep exact
    return t


def extract_symbol_tokens(normalized_expression: str) -> list[str]:
    """Extract unique candidate mathematical symbol tokens in appearance order."""
    tokens: list[str] = []
    seen: set[str] = set()

    for match in _TOKEN_RE.finditer(normalized_expression):
        raw = match.group(0)
        if raw.startswith("\\"):
            cmd = raw[1:].split("_")[0].split("^")[0]
            if cmd in _LATEX_KEYWORDS:
                continue
        # Skip pure environment names after \begin{...} / \end{...}
        if raw in _LATEX_KEYWORDS:
            continue

        norm = _canonicalize_subscript_token(raw)
        if norm not in seen:
            seen.add(norm)
            tokens.append(norm)

    return tokens


def resolve_tokens(tokens: list[str], registry: KnowledgeRegistry) -> list[SymbolResolution]:
    """Resolve extracted tokens dynamically against the KnowledgeRegistry."""
    resolutions: list[SymbolResolution] = []
    for tok in tokens:
        norm = _canonicalize_subscript_token(tok)
        res = registry.resolve_symbol_token(norm)
        resolutions.append(
            SymbolResolution(token=tok, status=res.status, symbol_ids=res.symbol_ids, reason=res.reason)
        )
    return resolutions
