"""Stage 1: Request and mathematical input normalization."""

from __future__ import annotations

import re


def normalize_expression(expression: str) -> str:
    """Normalize whitespace and formatting while preserving mathematical tokens."""
    collapsed = re.sub(r"\s+", " ", expression.strip())
    # Remove decorative spacing commands that do not alter semantics
    for cmd in (r"\,", r"\;", r"\!", r"\quad", r"\qquad"):
        collapsed = collapsed.replace(cmd, " ")
    return re.sub(r"\s+", " ", collapsed).strip()
