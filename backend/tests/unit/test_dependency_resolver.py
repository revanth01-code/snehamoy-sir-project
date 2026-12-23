"""Unit tests for the layer-agnostic DependencyResolver."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.loader import load_knowledge_base
from app.knowledge.models import (
    DerivationNode,
    EquationRecord,
    KnowledgeBaseBundle,
    ModelConfiguration,
    PaperMetadata,
    ScopeRules,
)
from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.dependency_resolver import DependencyResolver
from app.reasoning.plan_models import PlannerCapabilities


@pytest.fixture(scope="module")
def real_registry() -> KnowledgeRegistry:
    kb_dir = Path(__file__).resolve().parents[3] / "knowledge_base"
    bundle = load_knowledge_base(kb_dir)
    return KnowledgeRegistry(bundle)


def _make_synthetic_registry(
    equations: list[EquationRecord],
    graph_nodes: list[DerivationNode] | None = None,
) -> KnowledgeRegistry:
    meta = PaperMetadata(
        schema_version="1.0",
        paper_id="TEST_PAPER",
        title="Synthetic Test Paper",
        authors=["Tester"],
        publication_year=2026,
        journal="Test Journal",
        source_pdf="test.pdf",
        total_pages=1,
        extraction_status="complete",
        physical_problem="Test",
        model_configuration=ModelConfiguration(
            geometry="layered",
            number_of_layers=2,
            layers=[],
        ),
        main_mathematical_objective="Test",
        scope_rules=ScopeRules(
            supported_upper_media=["M1"],
            supported_lower_media=["M2"],
            supported_locality=["nonlocal"],
            supported_grading=["exponential"],
            out_of_scope_keywords=["heat"],
        ),
    )
    eq_dict = {eq.id: eq for eq in equations}
    node_dict = {n.id: n for n in (graph_nodes or [])}
    bundle = KnowledgeBaseBundle(
        paper_metadata=meta,
        equations=eq_dict,
        dispersion_matrix=None,
        symbols={},
        aliases=[],
        assumptions={},
        materials={},
        derivation_graph=node_dict,
        corrections={},
    )
    return KnowledgeRegistry(bundle)


def _eq(eq_id: str, layer: str = "M1", deps: list[str] | None = None) -> EquationRecord:
    return EquationRecord(
        id=eq_id,
        original_equation_number=f"({eq_id})",
        source_page=1,
        category="governing",
        layer=layer,
        latex=f"{eq_id} = 0",
        dependencies=deps or [],
        description=f"Synthetic {eq_id}",
        verification_status="verified",
    )


def test_valid_m1_dependency_chain_and_topological_order(real_registry: KnowledgeRegistry) -> None:
    resolver = DependencyResolver(real_registry)
    res = resolver.resolve("PAPER_EQ_006")

    assert res.valid is True
    assert res.target_equation_id == "PAPER_EQ_006"
    assert res.cycle_path == []
    assert res.unknown_equation_ids == []
    assert res.unimplemented_layers == []
    assert set(res.layers_involved) == {"layered_system", "M1"}
    assert res.ordered_equation_ids[-1] == "PAPER_EQ_006"

    # Every dependency appears strictly before its dependent
    pos = {eid: idx for idx, eid in enumerate(res.ordered_equation_ids)}
    for eid, deps in res.direct_dependencies.items():
        for dep in deps:
            assert pos[dep] < pos[eid]


def test_transitive_closure_and_multiple_dependencies(real_registry: KnowledgeRegistry) -> None:
    resolver = DependencyResolver(real_registry)
    res = resolver.resolve("PAPER_EQ_011")

    assert res.valid is True
    # PAPER_EQ_011 -> 007, 008 -> 006 -> 001..005
    for expected in ("PAPER_EQ_001", "PAPER_EQ_003", "PAPER_EQ_004", "PAPER_EQ_007", "PAPER_EQ_008"):
        assert expected in res.ordered_equation_ids
    assert res.ordered_equation_ids[-1] == "PAPER_EQ_011"


def test_deterministic_ordering(real_registry: KnowledgeRegistry) -> None:
    resolver = DependencyResolver(real_registry)
    first = resolver.resolve("PAPER_EQ_018")
    second = resolver.resolve("PAPER_EQ_018")

    assert first.valid is True
    assert first.ordered_equation_ids == second.ordered_equation_ids
    assert first.layers_involved == second.layers_involved


def test_empty_dependency_list_root_equation(real_registry: KnowledgeRegistry) -> None:
    resolver = DependencyResolver(real_registry)
    res = resolver.resolve("PAPER_EQ_001")

    assert res.valid is True
    assert res.ordered_equation_ids == ["PAPER_EQ_001"]
    assert res.direct_dependencies == {"PAPER_EQ_001": []}
    assert res.layers_involved == ["layered_system"]
    assert res.unimplemented_layers == []


def test_unknown_target_and_supplied_equations(real_registry: KnowledgeRegistry) -> None:
    resolver = DependencyResolver(real_registry)

    bad_target = resolver.resolve("PAPER_EQ_999")
    assert bad_target.valid is False
    assert "PAPER_EQ_999" in bad_target.unknown_equation_ids
    assert len(bad_target.invalid_reasons) >= 1

    bad_supplied = resolver.resolve("PAPER_EQ_006", supplied_equation_ids=["NON_EXISTENT"])
    assert bad_supplied.valid is False
    assert "NON_EXISTENT" in bad_supplied.unknown_equation_ids


def test_m2_equation_is_valid_and_flagged_unimplemented_by_default(
    real_registry: KnowledgeRegistry,
) -> None:
    resolver = DependencyResolver(real_registry)
    res = resolver.resolve("PAPER_EQ_019")

    # Must NOT be rejected as INVALID
    assert res.valid is True
    assert res.ordered_equation_ids == ["PAPER_EQ_004", "PAPER_EQ_019"]
    assert set(res.layers_involved) == {"layered_system", "M2"}
    assert res.unimplemented_layers == ["M2"]

    # Enabling M2 via capabilities clears unimplemented_layers without code changes
    m2_resolver = DependencyResolver(
        real_registry,
        capabilities=PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system")),
    )
    res_m2 = m2_resolver.resolve("PAPER_EQ_019")
    assert res_m2.valid is True
    assert res_m2.unimplemented_layers == []


def test_multiple_layers_in_dispersion_closure(real_registry: KnowledgeRegistry) -> None:
    resolver = DependencyResolver(real_registry)
    res = resolver.resolve("PAPER_EQ_049")

    assert res.valid is True
    assert set(res.layers_involved) == {"layered_system", "M1", "M2", "interface"}
    assert set(res.unimplemented_layers) == {"M2", "interface"}


def test_missing_dependencies_when_supplied_set_is_insufficient(
    real_registry: KnowledgeRegistry,
) -> None:
    resolver = DependencyResolver(real_registry)
    # PAPER_EQ_006 needs roots 001, 002, 004, 005; supplying only 001 leaves 002, 004, 005 missing
    res = resolver.resolve("PAPER_EQ_006", supplied_equation_ids=["PAPER_EQ_001"])

    assert res.valid is True
    assert res.missing_dependencies == ["PAPER_EQ_002", "PAPER_EQ_004", "PAPER_EQ_005"]


def test_synthetic_circular_dependency_detection() -> None:
    reg = _make_synthetic_registry(
        equations=[_eq("EQ_A"), _eq("EQ_B"), _eq("EQ_C")],
        graph_nodes=[
            DerivationNode(id="EQ_A", stage="s1", depends_on=["EQ_B"]),
            DerivationNode(id="EQ_B", stage="s2", depends_on=["EQ_C"]),
            DerivationNode(id="EQ_C", stage="s3", depends_on=["EQ_A"]),
        ],
    )
    resolver = DependencyResolver(reg)
    res = resolver.resolve("EQ_A")

    assert res.valid is False
    assert res.cycle_path == ["EQ_A", "EQ_B", "EQ_C", "EQ_A"]
    assert any("Circular dependency" in r for r in res.invalid_reasons)


def test_synthetic_unknown_dependency_in_graph() -> None:
    reg = _make_synthetic_registry(
        equations=[_eq("EQ_A", deps=["EQ_MISSING"])],
        graph_nodes=[
            DerivationNode(id="EQ_A", stage="s1", depends_on=["EQ_MISSING"]),
        ],
    )
    resolver = DependencyResolver(reg)
    res = resolver.resolve("EQ_A")

    assert res.valid is False
    assert res.unknown_equation_ids == ["EQ_MISSING"]


def test_synthetic_m1_to_m2_and_limiting_case_layers() -> None:
    reg = _make_synthetic_registry(
        equations=[
            _eq("EQ_KIN", layer="layered_system"),
            _eq("EQ_M1", layer="M1", deps=["EQ_KIN"]),
            _eq("EQ_M2", layer="M2", deps=["EQ_M1"]),
            _eq("EQ_LIM", layer="limiting_case", deps=["EQ_M2"]),
        ],
        graph_nodes=[
            DerivationNode(id="EQ_KIN", stage="kin", depends_on=[]),
            DerivationNode(id="EQ_M1", stage="m1", depends_on=["EQ_KIN"]),
            DerivationNode(id="EQ_M2", stage="m2", depends_on=["EQ_M1"]),
            DerivationNode(id="EQ_LIM", stage="lim", depends_on=["EQ_M2"]),
        ],
    )
    resolver = DependencyResolver(reg)
    res = resolver.resolve("EQ_LIM")

    assert res.valid is True
    assert res.ordered_equation_ids == ["EQ_KIN", "EQ_M1", "EQ_M2", "EQ_LIM"]
    assert res.layers_involved == ["layered_system", "M1", "M2", "limiting_case"]
    assert res.unimplemented_layers == ["M2", "limiting_case"]
