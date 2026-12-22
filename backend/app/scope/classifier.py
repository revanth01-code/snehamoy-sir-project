"""Stage 4: Scope and compatibility classification against the KnowledgeRegistry."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.input_pipeline.normalizer import normalize_expression
from app.knowledge.registry import KnowledgeRegistry, SymbolResolution
from app.schemas.common import ModelSelectionInput, ScopeClassification


@dataclass(frozen=True)
class ScopeResult:
    classification: ScopeClassification
    supported: bool
    matched_equation_ids: list[str]
    incompatibility_reasons: list[str]
    required_assumption_changes: list[str]


def _compact_latex(s: str) -> str:
    return re.sub(r"\s+", "", normalize_expression(s))


def _candidate_sub_expressions(latex_str: str) -> list[str]:
    """Return full expression and individual sub-equations (split by \\\\ or ,) for exact matching."""
    parts = [latex_str]
    for chunk in re.split(r"\\\\|,", latex_str):
        cleaned = chunk.strip().rstrip(".")
        if "=" in cleaned:
            parts.append(cleaned)
    return parts


def classify_scope(
    description: str,
    normalized_expressions: list[str],
    resolutions: list[SymbolResolution],
    model: ModelSelectionInput,
    registry: KnowledgeRegistry,
) -> ScopeResult:
    """Classify whether the request belongs to the foundation paper's framework."""
    incompatibilities: list[str] = []
    required_changes: list[str] = []

    # 1. Model compatibility checks (loaded dynamically from paper_metadata.yaml scope_rules)
    rules = registry.bundle.paper_metadata.scope_rules
    supported_upper = {s.lower() for s in rules.supported_upper_media}
    supported_lower = {s.lower() for s in rules.supported_lower_media}
    supported_locality = {s.lower() for s in rules.supported_locality}
    supported_grading = {s.lower() for s in rules.supported_grading}

    if model.upper_medium and model.upper_medium.lower() not in supported_upper:
        incompatibilities.append(
            f"Unsupported upper_medium '{model.upper_medium}'. Supported: {rules.supported_upper_media}."
        )
        required_changes.append("Use a supported upper medium from the paper metadata.")

    if model.lower_medium and model.lower_medium.lower() not in supported_lower:
        incompatibilities.append(
            f"Unsupported lower_medium '{model.lower_medium}'. Supported: {rules.supported_lower_media}."
        )
        required_changes.append("Use a supported lower medium from the paper metadata.")

    if model.locality and model.locality.lower() not in supported_locality:
        incompatibilities.append(f"Unsupported locality '{model.locality}'.")

    if model.grading and model.grading.lower() not in supported_grading:
        incompatibilities.append(f"Unsupported grading '{model.grading}'.")

    desc_lower = description.lower()
    for kw in rules.out_of_scope_keywords:
        if kw.lower() in desc_lower:
            incompatibilities.append(
                f"Description references '{kw}', which is outside the paper's nonlocal elastic Rayleigh-wave model."
            )

    if incompatibilities:
        return ScopeResult(
            classification=ScopeClassification.OUT_OF_SCOPE,
            supported=False,
            matched_equation_ids=[],
            incompatibility_reasons=incompatibilities,
            required_assumption_changes=required_changes,
        )

    # 2. Match expressions against registered equations dynamically
    exact_matches: list[str] = []
    symbol_matches: list[str] = []
    resolved_ids = {sid for r in resolutions if r.status == "resolved" for sid in r.symbol_ids}
    unknown_tokens = [r.token for r in resolutions if r.status == "unknown"]
    ambiguous_tokens = [r.token for r in resolutions if r.status == "ambiguous"]

    for expr in normalized_expressions:
        comp = _compact_latex(expr)
        for eq in registry.bundle.equations.values():
            candidates = [eq.latex]
            if eq.source_latex:
                candidates.append(eq.source_latex)
            if eq.computational_latex:
                candidates.append(eq.computational_latex)
            for cand in candidates:
                sub_parts = _candidate_sub_expressions(cand)
                if any(_compact_latex(p) == comp for p in sub_parts) and eq.id not in exact_matches:
                    exact_matches.append(eq.id)

    if not exact_matches and resolved_ids:
        # Require at least one non-coordinate, non-i_unit domain symbol to avoid false positives like x + y + z = 0
        domain_ids = {
            sid
            for sid in resolved_ids
            if sid != "i_unit"
            and registry.get_symbol(sid) is not None
            and registry.get_symbol(sid).role != "coordinate"  # type: ignore[union-attr]
        }
        if domain_ids:
            scored: list[tuple[int, float, str]] = []
            for eq in registry.bundle.equations.values():
                eq_syms = set(eq.symbols)
                overlap = len(resolved_ids & eq_syms)
                domain_overlap = len(domain_ids & eq_syms)
                if domain_overlap >= 1 and (
                    overlap >= 2 or (len(resolved_ids) == 1 and resolved_ids <= eq_syms and len(eq_syms) <= 2)
                ):
                    scored.append((overlap, overlap / max(len(eq_syms), 1), eq.id))
            scored.sort(reverse=True)
            if scored:
                top_overlap = scored[0][0]
                symbol_matches = [eid for ov, _, eid in scored if ov == top_overlap][:5]

    # Also allow matching by description dynamically via equation categories when no equations are provided
    if not normalized_expressions and description.strip():
        if "dispersion" in desc_lower or "rayleigh" in desc_lower or "phase velocity" in desc_lower:
            symbol_matches = [eq.id for eq in registry.search_equations(category="dispersion")][:1]
        elif "classical" in desc_lower or "isotropic" in desc_lower:
            symbol_matches = [eq.id for eq in registry.search_equations(category="validation")][:1]

    matched_ids = exact_matches or symbol_matches

    # 3. Reject if unknown symbols exist and no exact equation match was found
    if unknown_tokens and not exact_matches:
        return ScopeResult(
            classification=ScopeClassification.OUT_OF_SCOPE,
            supported=False,
            matched_equation_ids=[],
            incompatibility_reasons=[
                f"Unrecognized symbol(s) {unknown_tokens} cannot be mapped to the paper's symbol registry."
            ],
            required_assumption_changes=[
                "Express the problem using symbols and constitutive relations from the foundation paper."
            ],
        )

    # 4. Check for ambiguous symbols
    if ambiguous_tokens and not exact_matches:
        return ScopeResult(
            classification=ScopeClassification.AMBIGUOUS,
            supported=False,
            matched_equation_ids=matched_ids,
            incompatibility_reasons=[
                f"Ambiguous symbol(s) {ambiguous_tokens} map to multiple paper symbols depending on layer/context."
            ],
            required_assumption_changes=[],
        )

    if not matched_ids:
        return ScopeResult(
            classification=ScopeClassification.OUT_OF_SCOPE,
            supported=False,
            matched_equation_ids=[],
            incompatibility_reasons=[
                "Input could not be mapped to any registered equation or physical model in the foundation paper."
            ],
            required_assumption_changes=[],
        )

    # 5. Determine classification label
    if exact_matches:
        categories = {registry.bundle.equations[eid].category for eid in exact_matches}
        if categories & {"special_case", "validation"}:
            cls = ScopeClassification.SPECIAL_CASE
        else:
            cls = ScopeClassification.DIRECT_PAPER
    elif model.locality == "local" or model.grading == "gradient_free":
        cls = ScopeClassification.SPECIAL_CASE
    else:
        cls = ScopeClassification.PAPER_DERIVED

    return ScopeResult(
        classification=cls,
        supported=True,
        matched_equation_ids=matched_ids,
        incompatibility_reasons=[],
        required_assumption_changes=[],
    )
