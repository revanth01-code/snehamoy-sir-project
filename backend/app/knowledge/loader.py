"""Dynamic loader for the structured YAML/JSON knowledge base and correction registry."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from app.knowledge.models import (
    AliasRecord,
    AssumptionRecord,
    CorrectionEntry,
    DerivationNode,
    DispersionMatrix,
    EquationRecord,
    KnowledgeBaseBundle,
    MaterialRecord,
    PaperMetadata,
    SymbolRecord,
)


class KnowledgeBaseLoadError(RuntimeError):
    """Raised when the knowledge base fails structural or reference validation."""


def _load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _parse_correction_registry(path: Path) -> dict[str, CorrectionEntry]:
    """Parse markdown table rows from research/extraction/correction_registry.md."""
    if not path.exists():
        return {}

    corrections: dict[str, CorrectionEntry] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("| `CORR_"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 9:
            continue
        issue_id = cells[0].strip("`")
        corrections[issue_id] = CorrectionEntry(
            issue_id=issue_id,
            source_reference=cells[1],
            mathematical_analysis=cells[4],
            proposed_correction=cells[5],
            confidence=cells[7].strip("`"),
            final_status=cells[8].strip("`"),
        )
    return corrections


def _validate_correction_registry_sync(
    registry_path: Path,
    equations: dict[str, EquationRecord],
    dispersion_matrix: DispersionMatrix | None,
) -> None:
    """Ensure records requiring human/domain-expert approval in correction_registry.md are not 'verified' in YAML."""
    if not registry_path.exists():
        return

    matrix_by_sym = {e.symbol: e for e in dispersion_matrix.elements} if dispersion_matrix else {}
    in_mapping_table = False
    for raw_line in registry_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("## Status Mapping Table"):
            in_mapping_table = True
            continue
        if in_mapping_table and line.startswith("##"):
            break
        if not in_mapping_table or not line.startswith("| `CORR_"):
            continue

        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 7:
            continue
        corr_id = cells[0].strip("`")
        affected_eq_cell = cells[1]
        affected_mat_cell = cells[2]
        approval_required = cells[5].lower().startswith("yes")
        if not approval_required:
            continue

        for eq_id in re.findall(r"PAPER_EQ_[0-9A-Z_]+", affected_eq_cell):
            if re.search(rf"{re.escape(eq_id)}`?\s*\(\s*`?verified`?\s*\)", affected_eq_cell):
                continue
            eq = equations.get(eq_id)
            if eq is None:
                raise KnowledgeBaseLoadError(
                    f"Correction registry {corr_id} references unknown equation '{eq_id}'"
                )
            if eq.verification_status == "verified":
                raise KnowledgeBaseLoadError(
                    f"Correction registry sync error: {corr_id} requires approval for {eq_id}, "
                    f"but {eq_id} has verification_status='verified' in YAML."
                )

        for mat_sym in re.findall(r"Delta_[0-9]+", affected_mat_cell):
            elem = matrix_by_sym.get(mat_sym)
            if elem is None:
                raise KnowledgeBaseLoadError(
                    f"Correction registry {corr_id} references unknown matrix element '{mat_sym}'"
                )
            if elem.verification_status == "verified":
                raise KnowledgeBaseLoadError(
                    f"Correction registry sync error: {corr_id} requires approval for {mat_sym}, "
                    f"but {mat_sym} has verification_status='verified' in YAML."
                )


def load_knowledge_base(
    kb_dir: Path,
    correction_registry_path: Path | None = None,
) -> KnowledgeBaseBundle:
    """Dynamically load and validate all knowledge-base files from disk."""
    kb_dir = kb_dir.resolve()
    if not kb_dir.exists():
        raise KnowledgeBaseLoadError(f"Knowledge base directory not found: {kb_dir}")

    # Validate JSON schemas are parseable
    schemas_dir = kb_dir / "schemas"
    if not schemas_dir.exists():
        raise KnowledgeBaseLoadError(f"Schemas directory not found: {schemas_dir}")
    for schema_file in sorted(schemas_dir.glob("*.json")):
        try:
            _load_json(schema_file)
        except Exception as exc:
            raise KnowledgeBaseLoadError(f"Invalid JSON schema {schema_file.name}: {exc}") from exc

    # Paper metadata
    meta_path = kb_dir / "paper" / "paper_metadata.yaml"
    try:
        paper_metadata = PaperMetadata.model_validate(_load_yaml(meta_path))
    except Exception as exc:
        raise KnowledgeBaseLoadError(f"Invalid paper_metadata.yaml: {exc}") from exc

    # Symbols & aliases
    symbols_raw = _load_yaml(kb_dir / "symbols" / "symbols.yaml")
    symbols: dict[str, SymbolRecord] = {}
    for item in symbols_raw.get("symbols", []):
        rec = SymbolRecord.model_validate(item)
        if rec.id in symbols:
            raise KnowledgeBaseLoadError(f"Duplicate symbol id: {rec.id}")
        for pat in rec.component_patterns:
            try:
                re.compile(pat)
            except re.error as exc:
                raise KnowledgeBaseLoadError(
                    f"Invalid component_pattern regex '{pat}' on symbol '{rec.id}': {exc}"
                ) from exc
        symbols[rec.id] = rec

    aliases_raw = _load_yaml(kb_dir / "symbols" / "aliases.yaml")
    aliases = [AliasRecord.model_validate(a) for a in aliases_raw.get("aliases", [])]

    # Assumptions
    assumptions_raw = _load_yaml(kb_dir / "assumptions" / "assumptions.yaml")
    assumptions: dict[str, AssumptionRecord] = {}
    for item in assumptions_raw.get("assumptions", []):
        rec = AssumptionRecord.model_validate(item)
        if rec.id in assumptions:
            raise KnowledgeBaseLoadError(f"Duplicate assumption id: {rec.id}")
        assumptions[rec.id] = rec

    # Materials (discover all *.yaml dynamically)
    materials: dict[str, MaterialRecord] = {}
    for mat_file in sorted((kb_dir / "materials").glob("*.yaml")):
        mat = MaterialRecord.model_validate(_load_yaml(mat_file))
        if mat.layer_id in materials:
            raise KnowledgeBaseLoadError(f"Duplicate material layer_id: {mat.layer_id}")
        materials[mat.layer_id] = mat

    # Equations & dispersion matrix (discover all *.yaml dynamically)
    equations: dict[str, EquationRecord] = {}
    dispersion_matrix: DispersionMatrix | None = None
    for eq_file in sorted((kb_dir / "equations").glob("*.yaml")):
        data = _load_yaml(eq_file)
        if "equations" in data:
            for item in data["equations"]:
                eq = EquationRecord.model_validate(item)
                if eq.id in equations:
                    raise KnowledgeBaseLoadError(f"Duplicate equation id: {eq.id}")
                equations[eq.id] = eq
        elif "elements" in data:
            dispersion_matrix = DispersionMatrix.model_validate(data)
        else:
            raise KnowledgeBaseLoadError(f"Unrecognized equation file structure: {eq_file.name}")

    # Derivation graph
    graph_raw = _load_yaml(kb_dir / "dependencies" / "derivation_graph.yaml")
    derivation_graph: dict[str, DerivationNode] = {}
    for node_raw in graph_raw.get("nodes", []):
        node = DerivationNode.model_validate(node_raw)
        derivation_graph[node.id] = node

    # Cross-reference validation
    for eq_id, eq in equations.items():
        for sym_id in eq.symbols:
            if sym_id not in symbols:
                raise KnowledgeBaseLoadError(f"{eq_id} references unknown symbol '{sym_id}'")
        for asm_id in eq.assumptions:
            if asm_id not in assumptions:
                raise KnowledgeBaseLoadError(f"{eq_id} references unknown assumption '{asm_id}'")
        for dep_id in eq.dependencies:
            if dep_id not in equations:
                raise KnowledgeBaseLoadError(f"{eq_id} references unknown dependency '{dep_id}'")

    for node_id, node in derivation_graph.items():
        if node_id not in equations:
            raise KnowledgeBaseLoadError(f"Derivation graph node '{node_id}' not in equations")
        for dep_id in node.depends_on:
            if dep_id not in equations:
                raise KnowledgeBaseLoadError(f"Derivation graph '{node_id}' depends on unknown '{dep_id}'")

    # Detect cycles in derivation_graph
    visiting: set[str] = set()
    visited: set[str] = set()

    def _check_cycle(nid: str) -> None:
        if nid in visited:
            return
        if nid in visiting:
            raise KnowledgeBaseLoadError(f"Cyclic dependency detected in derivation graph at '{nid}'")
        visiting.add(nid)
        node = derivation_graph.get(nid)
        if node:
            for dep in node.depends_on:
                _check_cycle(dep)
        visiting.remove(nid)
        visited.add(nid)

    for nid in derivation_graph:
        _check_cycle(nid)

    if dispersion_matrix is not None:
        if len(dispersion_matrix.elements) != 36:
            raise KnowledgeBaseLoadError(
                f"Dispersion matrix must have 36 elements, found {len(dispersion_matrix.elements)}"
            )
        for elem in dispersion_matrix.elements:
            for sym_id in elem.symbols:
                if sym_id not in symbols:
                    raise KnowledgeBaseLoadError(
                        f"Dispersion matrix {elem.symbol} references unknown symbol '{sym_id}'"
                    )
            for dep_id in elem.dependencies:
                if dep_id not in equations:
                    raise KnowledgeBaseLoadError(
                        f"Dispersion matrix {elem.symbol} references unknown dependency '{dep_id}'"
                    )

    if correction_registry_path is None:
        correction_registry_path = kb_dir.parent / "research" / "extraction" / "correction_registry.md"
    corrections = _parse_correction_registry(correction_registry_path)
    _validate_correction_registry_sync(correction_registry_path, equations, dispersion_matrix)

    return KnowledgeBaseBundle(
        paper_metadata=paper_metadata,
        equations=equations,
        dispersion_matrix=dispersion_matrix,
        symbols=symbols,
        aliases=aliases,
        assumptions=assumptions,
        materials=materials,
        derivation_graph=derivation_graph,
        corrections=corrections,
    )


def extract_correction_id_from_text(text: str | None) -> str | None:
    """Extract a CORR_XXX identifier from notes or correction_reason if present."""
    if not text:
        return None
    match = re.search(r"CORR_\d+", text)
    return match.group(0) if match else None
