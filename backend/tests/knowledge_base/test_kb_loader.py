"""Tests for dynamic knowledge-base loading, schema validation, and correction blocking."""

import shutil
from pathlib import Path

import pytest

from app.config import get_settings
from app.knowledge.loader import KnowledgeBaseLoadError, load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry


def test_load_real_knowledge_base() -> None:
    kb_dir = get_settings().knowledge_base_dir
    bundle = load_knowledge_base(kb_dir)

    assert len(bundle.equations) == 56
    assert bundle.dispersion_matrix is not None
    assert len(bundle.dispersion_matrix.elements) == 36
    assert len(bundle.symbols) == 93
    assert len(bundle.assumptions) == 16
    assert len(bundle.derivation_graph) == 56
    assert "CORR_005" in bundle.corrections


def test_source_and_computational_latex_preserved_separately() -> None:
    kb_dir = get_settings().knowledge_base_dir
    bundle = load_knowledge_base(kb_dir)
    eq13 = bundle.equations["PAPER_EQ_013"]

    assert eq13.source_latex is not None
    assert eq13.computational_latex is not None
    assert eq13.source_latex != eq13.computational_latex
    assert eq13.review_status == "correction_justified"


def test_correction_status_blocks_unresolved_equations() -> None:
    kb_dir = get_settings().knowledge_base_dir
    registry = KnowledgeRegistry(load_knowledge_base(kb_dir))

    # PAPER_EQ_049 depends on PAPER_EQ_045 (CORR_005) and matrix elements Delta_35, Delta_36
    blockers = registry.get_blocking_corrections(["PAPER_EQ_049"])
    assert len(blockers) > 0
    blocker_ids = {b.affected_record_id for b in blockers}
    corr_ids = {b.correction_id for b in blockers if b.correction_id}
    assert "PAPER_EQ_045" in blocker_ids
    assert "Delta_35" in blocker_ids
    assert "Delta_36" in blocker_ids
    assert "CORR_005" in corr_ids


def test_dynamic_loading_of_newly_added_kb_record(tmp_path: Path) -> None:
    """Verify adding a new equation YAML file in knowledge_base/equations/ works with zero code changes."""
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    extra_yaml = tmp_kb / "equations" / "dynamic_test_extension.yaml"
    extra_yaml.write_text(
        """schema_version: "1.0"
paper_id: "PRADHAN_2023_EPJP_138_410"
equations:
  - id: "PAPER_EQ_999"
    original_equation_number: "(999)"
    source_page: 1
    category: "auxiliary"
    layer: "M1"
    latex: "a H = 0"
    symbols: ["a", "H"]
    assumptions: ["ASM_001"]
    dependencies: ["PAPER_EQ_005"]
    description: "Dynamically added test equation."
    verification_status: "verified"
""",
        encoding="utf-8",
    )

    bundle = load_knowledge_base(tmp_kb)
    assert "PAPER_EQ_999" in bundle.equations
    assert bundle.equations["PAPER_EQ_999"].latex == "a H = 0"


def test_indirect_dependency_blocks_verified_special_case() -> None:
    """PAPER_EQ_050 itself is verified, but depends on PAPER_EQ_049 -> PAPER_EQ_045 (CORR_005)."""
    registry = KnowledgeRegistry(load_knowledge_base(get_settings().knowledge_base_dir))
    blockers = registry.get_blocking_corrections(["PAPER_EQ_050"])
    assert any(b.affected_record_id == "PAPER_EQ_045" and b.correction_id == "CORR_005" for b in blockers)


def test_malformed_cyclic_dependency_graph_fails_safely(tmp_path: Path) -> None:
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    graph_path = tmp_kb / "dependencies" / "derivation_graph.yaml"
    text = graph_path.read_text(encoding="utf-8")
    text = text.replace(
        '  - id: "PAPER_EQ_001"\n    stage: "kinematics"\n    depends_on: []',
        '  - id: "PAPER_EQ_001"\n    stage: "kinematics"\n    depends_on: ["PAPER_EQ_002"]',
    )
    text = text.replace(
        '  - id: "PAPER_EQ_002"\n    stage: "governing"\n    depends_on: []',
        '  - id: "PAPER_EQ_002"\n    stage: "governing"\n    depends_on: ["PAPER_EQ_001"]',
    )
    graph_path.write_text(text, encoding="utf-8")

    with pytest.raises(KnowledgeBaseLoadError, match="Cyclic dependency"):
        load_knowledge_base(tmp_kb)


def test_missing_scope_rules_fails_safely(tmp_path: Path) -> None:
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    meta_path = tmp_kb / "paper" / "paper_metadata.yaml"
    text = meta_path.read_text(encoding="utf-8")
    meta_path.write_text(text.split("scope_rules:")[0], encoding="utf-8")

    with pytest.raises(KnowledgeBaseLoadError, match="Invalid paper_metadata.yaml"):
        load_knowledge_base(tmp_kb)


def test_invalid_component_pattern_regex_fails_safely(tmp_path: Path) -> None:
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    sym_path = tmp_kb / "symbols" / "symbols.yaml"
    text = sym_path.read_text(encoding="utf-8")
    sym_path.write_text(text.replace('"^B\'_[0-9]{2}$"', '"^B\'_[invalid"'), encoding="utf-8")

    with pytest.raises(KnowledgeBaseLoadError, match="Invalid component_pattern regex"):
        load_knowledge_base(tmp_kb)


def test_changing_yaml_component_patterns_changes_resolution(tmp_path: Path) -> None:
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    sym_path = tmp_kb / "symbols" / "symbols.yaml"
    text = sym_path.read_text(encoding="utf-8")
    sym_path.write_text(
        text.replace('component_patterns: ["^B\'_[0-9]{2}$"]', 'component_patterns: ["^B\'_[0-9]{2}$", "^B\'_custom$"]'),
        encoding="utf-8",
    )

    reg = KnowledgeRegistry(load_knowledge_base(tmp_kb))
    res = reg.resolve_symbol_token("B'_custom")
    assert res.status == "resolved"
    assert res.symbol_ids == ["B_prime_ij"]


def test_corr_012_and_corr_013_block_direct_and_indirect_dependents() -> None:
    registry = KnowledgeRegistry(load_knowledge_base(get_settings().knowledge_base_dir))

    # Direct blocking on PAPER_EQ_021 (CORR_013) and PAPER_EQ_026..028 (CORR_012)
    b21 = registry.get_blocking_corrections(["PAPER_EQ_021"])
    assert any(b.affected_record_id == "PAPER_EQ_021" and b.correction_id == "CORR_013" for b in b21)

    for eid in ("PAPER_EQ_026", "PAPER_EQ_027", "PAPER_EQ_028"):
        b_eq = registry.get_blocking_corrections([eid])
        assert any(b.affected_record_id == eid and b.correction_id == "CORR_012" for b in b_eq)

    # Indirect blocking: PAPER_EQ_024 depends on PAPER_EQ_021; PAPER_EQ_029 depends on PAPER_EQ_028
    b24 = registry.get_blocking_corrections(["PAPER_EQ_024"])
    assert any(b.affected_record_id == "PAPER_EQ_021" and b.correction_id == "CORR_013" for b in b24)

    b29 = registry.get_blocking_corrections(["PAPER_EQ_029"])
    b29_corrs = {b.correction_id for b in b29}
    assert {"CORR_012", "CORR_013"} <= b29_corrs


def test_correction_registry_sync_mismatch_fails_safely(tmp_path: Path) -> None:
    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    # Copy correction_registry.md into tmp_path/research/extraction/ and mark PAPER_EQ_021 as verified in tmp_kb
    reg_dir = tmp_path / "research" / "extraction"
    reg_dir.mkdir(parents=True, exist_ok=True)
    src_reg = src_kb.parent / "research" / "extraction" / "correction_registry.md"
    tmp_reg = reg_dir / "correction_registry.md"
    shutil.copy2(src_reg, tmp_reg)

    gov_m2 = tmp_kb / "equations" / "governing_m2.yaml"
    gov_m2.write_text(
        gov_m2.read_text(encoding="utf-8").replace('verification_status: "needs_review"', 'verification_status: "verified"', 1),
        encoding="utf-8",
    )

    with pytest.raises(KnowledgeBaseLoadError, match="Correction registry sync error"):
        load_knowledge_base(tmp_kb, correction_registry_path=tmp_reg)
