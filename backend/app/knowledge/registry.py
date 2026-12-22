"""Query, symbol resolution, dependency traversal, and correction-blocking registry."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.knowledge.loader import extract_correction_id_from_text
from app.knowledge.models import (
    AssumptionRecord,
    CorrectionEntry,
    DispersionMatrixElement,
    EquationRecord,
    KnowledgeBaseBundle,
    SymbolRecord,
)


@dataclass(frozen=True)
class SymbolResolution:
    token: str
    status: str  # "resolved", "ambiguous", "unknown"
    symbol_ids: list[str]
    reason: str = ""


@dataclass(frozen=True)
class BlockingCorrection:
    correction_id: str | None
    affected_record_id: str
    record_type: str  # "equation" or "matrix_element"
    verification_status: str
    review_status: str | None
    reason: str


class KnowledgeRegistry:
    """Provides deterministic, read-only access to the loaded knowledge base."""

    def __init__(self, bundle: KnowledgeBaseBundle) -> None:
        self.bundle = bundle
        self._alias_map: dict[str, list[str]] = {}
        self._latex_map: dict[str, list[str]] = {}
        self._component_patterns: list[tuple[re.Pattern[str], str]] = []
        self._build_lookup_indices()

    def _build_lookup_indices(self) -> None:
        for sym in self.bundle.symbols.values():
            for key in (sym.id, sym.canonical_symbol, sym.latex, sym.latex.lstrip("\\")):
                norm = key.strip()
                if norm:
                    self._latex_map.setdefault(norm, [])
                    if sym.id not in self._latex_map[norm]:
                        self._latex_map[norm].append(sym.id)
            for pat in sym.component_patterns:
                self._component_patterns.append((re.compile(pat), sym.id))

        for alias_rec in self.bundle.aliases:
            for alias in alias_rec.aliases:
                norm = alias.strip()
                self._alias_map.setdefault(norm, [])
                if alias_rec.canonical_id not in self._alias_map[norm]:
                    self._alias_map[norm].append(alias_rec.canonical_id)

    def get_equation(self, eq_id: str) -> EquationRecord | None:
        return self.bundle.equations.get(eq_id)

    def search_equations(
        self,
        query: str | None = None,
        category: str | None = None,
        layer: str | None = None,
    ) -> list[EquationRecord]:
        results: list[EquationRecord] = []
        q_lower = query.lower().strip() if query else None
        for eq in self.bundle.equations.values():
            if category and eq.category != category:
                continue
            if layer and eq.layer != layer:
                continue
            if q_lower:
                haystack = f"{eq.id} {eq.original_equation_number} {eq.description} {eq.latex}".lower()
                if q_lower not in haystack:
                    continue
            results.append(eq)
        return results

    def get_symbol(self, sym_id: str) -> SymbolRecord | None:
        return self.bundle.symbols.get(sym_id)

    def search_symbols(self, query: str | None = None, layer: str | None = None) -> list[SymbolRecord]:
        results: list[SymbolRecord] = []
        q_lower = query.lower().strip() if query else None
        for sym in self.bundle.symbols.values():
            if layer and sym.layer != layer:
                continue
            if q_lower:
                haystack = f"{sym.id} {sym.canonical_symbol} {sym.description} {sym.latex}".lower()
                if q_lower not in haystack:
                    continue
            results.append(sym)
        return results

    def resolve_symbol_token(self, token: str) -> SymbolResolution:
        """Resolve a mathematical symbol token against registered symbols and aliases."""
        clean = token.strip()
        alias_matches = self._alias_map.get(clean, [])
        if len(alias_matches) > 1:
            combined = list(dict.fromkeys(([clean] if clean in self.bundle.symbols else []) + alias_matches))
            return SymbolResolution(
                token=token,
                status="ambiguous",
                symbol_ids=combined,
                reason=f"Symbol '{token}' is context-dependent and maps to {combined}",
            )

        if clean in self.bundle.symbols:
            return SymbolResolution(token=token, status="resolved", symbol_ids=[clean])

        direct_matches = self._latex_map.get(clean, [])
        if len(direct_matches) == 1:
            return SymbolResolution(token=token, status="resolved", symbol_ids=direct_matches)
        if len(direct_matches) > 1:
            return SymbolResolution(
                token=token,
                status="ambiguous",
                symbol_ids=direct_matches,
                reason=f"Symbol '{token}' matches multiple registered symbols: {direct_matches}",
            )

        if len(alias_matches) == 1:
            return SymbolResolution(token=token, status="resolved", symbol_ids=alias_matches)

        for compiled_pat, sym_id in self._component_patterns:
            if compiled_pat.match(clean):
                return SymbolResolution(
                    token=token,
                    status="resolved",
                    symbol_ids=[sym_id],
                    reason=f"Resolved '{token}' as component of '{sym_id}'.",
                )

        return SymbolResolution(
            token=token,
            status="unknown",
            symbol_ids=[],
            reason=f"Symbol '{token}' is not registered in the paper knowledge base.",
        )

    def get_dependency_closure(self, eq_ids: list[str]) -> list[str]:
        """Return ordered transitive dependencies (including root eq_ids) from the derivation graph."""
        visited: set[str] = set()
        ordered: list[str] = []

        def dfs(eid: str) -> None:
            if eid in visited or eid not in self.bundle.equations:
                return
            visited.add(eid)
            node = self.bundle.derivation_graph.get(eid)
            deps = node.depends_on if node else self.bundle.equations[eid].dependencies
            for dep in deps:
                dfs(dep)
            ordered.append(eid)

        for eid in eq_ids:
            dfs(eid)
        return ordered

    def get_required_assumptions(self, eq_ids: list[str]) -> list[AssumptionRecord]:
        closure = self.get_dependency_closure(eq_ids)
        seen: set[str] = set()
        result: list[AssumptionRecord] = []
        for eid in closure:
            eq = self.bundle.equations.get(eid)
            if not eq:
                continue
            for asm_id in eq.assumptions:
                if asm_id not in seen and asm_id in self.bundle.assumptions:
                    seen.add(asm_id)
                    result.append(self.bundle.assumptions[asm_id])
        return result

    def get_required_input_symbols(self, eq_ids: list[str]) -> list[SymbolRecord]:
        """Return input symbols required by the equations in the dependency closure."""
        closure = self.get_dependency_closure(eq_ids)
        seen: set[str] = set()
        inputs: list[SymbolRecord] = []
        for eid in closure:
            eq = self.bundle.equations.get(eid)
            if not eq:
                continue
            for sym_id in eq.symbols:
                sym = self.bundle.symbols.get(sym_id)
                if sym and sym.role == "input" and sym_id not in seen:
                    seen.add(sym_id)
                    inputs.append(sym)
        return inputs

    def _find_correction_id(
        self,
        record_id: str,
        orig_eq_num: str | None,
        correction_reason: str | None,
        notes: str | None,
    ) -> str | None:
        cid = extract_correction_id_from_text(correction_reason) or extract_correction_id_from_text(notes)
        if cid:
            return cid
        for corr_id, entry in self.bundle.corrections.items():
            ref = entry.source_reference
            if orig_eq_num and orig_eq_num in ref:
                return corr_id
            if record_id in ref:
                return corr_id
        return None

    def get_blocking_corrections(self, eq_ids: list[str]) -> list[BlockingCorrection]:
        """Identify any equations or dispersion matrix elements in the path that are not verified."""
        closure = self.get_dependency_closure(eq_ids)
        blockers: list[BlockingCorrection] = []

        for eid in closure:
            eq = self.bundle.equations.get(eid)
            if not eq:
                continue
            if eq.verification_status != "verified" or eq.review_status == "human_review_required":
                corr_id = self._find_correction_id(
                    eq.id, eq.original_equation_number, eq.correction_reason, eq.notes
                )
                corr_entry: CorrectionEntry | None = self.bundle.corrections.get(corr_id) if corr_id else None
                reason = eq.correction_reason or eq.notes or (
                    corr_entry.mathematical_analysis if corr_entry else "Equation requires mathematical review."
                )
                blockers.append(
                    BlockingCorrection(
                        correction_id=corr_id,
                        affected_record_id=eq.id,
                        record_type="equation",
                        verification_status=eq.verification_status,
                        review_status=eq.review_status,
                        reason=reason,
                    )
                )

        # If the dispersion matrix equation is in the path, check all 36 matrix elements
        if (
            self.bundle.dispersion_matrix is not None
            and self.bundle.dispersion_matrix.equation_id in closure
        ):
            elem: DispersionMatrixElement
            for elem in self.bundle.dispersion_matrix.elements:
                if elem.verification_status != "verified" or elem.review_status == "human_review_required":
                    corr_id = self._find_correction_id(
                        elem.symbol, None, elem.correction_reason, elem.notes
                    )
                    reason = elem.correction_reason or elem.notes or "Matrix element requires review."
                    blockers.append(
                        BlockingCorrection(
                            correction_id=corr_id,
                            affected_record_id=elem.symbol,
                            record_type="matrix_element",
                            verification_status=elem.verification_status,
                            review_status=elem.review_status,
                            reason=reason,
                        )
                    )

        return blockers
