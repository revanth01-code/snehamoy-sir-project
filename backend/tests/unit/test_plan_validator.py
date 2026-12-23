"""Unit tests for PlanValidator."""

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
from app.reasoning.derivation_planner import DerivationPlanner
from app.reasoning.plan_models import (
    DerivationPlan,
    DerivationRequest,
    DerivationStep,
    OperationType,
    PlannerCapabilities,
    PlanStatus,
    StepProvenance,
)
from app.reasoning.plan_validator import PlanValidator
from app.schemas.common import ParameterInput


@pytest.fixture(scope="module")
def real_registry() -> KnowledgeRegistry:
    kb_dir = Path(__file__).resolve().parents[3] / "knowledge_base"
    bundle = load_knowledge_base(kb_dir)
    return KnowledgeRegistry(bundle)


def _complete_inputs(
    registry: KnowledgeRegistry, eq_ids: list[str]
) -> tuple[dict[str, ParameterInput], list[str]]:
    params = {
        sym.id: ParameterInput(symbolic=True, layer=sym.layer)
        for sym in registry.get_required_input_symbols(eq_ids)
    }
    assumptions = [asm.id for asm in registry.get_required_assumptions(eq_ids)]
    return params, assumptions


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
        model_configuration=ModelConfiguration(geometry="layered", number_of_layers=2, layers=[]),
        main_mathematical_objective="Test",
        scope_rules=ScopeRules(
            supported_upper_media=["M1"],
            supported_lower_media=["M2"],
            supported_locality=["nonlocal"],
            supported_grading=["exponential"],
            out_of_scope_keywords=["heat"],
        ),
    )
    bundle = KnowledgeBaseBundle(
        paper_metadata=meta,
        equations={eq.id: eq for eq in equations},
        dispersion_matrix=None,
        symbols={},
        aliases=[],
        assumptions={},
        materials={},
        derivation_graph={n.id: n for n in (graph_nodes or [])},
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


def test_valid_ready_plan_and_determinism(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)
    validator = PlanValidator(real_registry)
    params, assumptions = _complete_inputs(real_registry, ["PAPER_EQ_006"])

    plan = planner.plan(
        DerivationRequest(
            target_equation_id="PAPER_EQ_006",
            parameters=params,
            assumptions=assumptions,
        )
    )
    res1 = validator.validate(plan)
    res2 = validator.validate(plan)

    assert res1.valid is True
    assert res1.enforced_status == PlanStatus.READY
    assert res1.errors == []
    assert res1 == res2


def test_malformed_plan_fields_and_verified_bypass_rejected(
    real_registry: KnowledgeRegistry,
) -> None:
    validator = PlanValidator(real_registry)

    # Empty plan_id on READY plan
    empty_id_plan = DerivationPlan.model_construct(
        plan_id="   ",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_001",
        ordered_equation_ids=["PAPER_EQ_001"],
        steps=[],
        is_verified_derivation=False,
    )
    r1 = validator.validate(empty_id_plan)
    assert r1.valid is False
    assert r1.enforced_status == PlanStatus.INVALID

    # is_verified_derivation=True bypassed via model_construct must be rejected
    tampered_verified = DerivationPlan.model_construct(
        plan_id="plan-x",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_001",
        ordered_equation_ids=["PAPER_EQ_001"],
        steps=[],
        is_verified_derivation=True,
    )
    r2 = validator.validate(tampered_verified)
    assert r2.valid is False
    assert r2.enforced_status == PlanStatus.INVALID
    assert any("is_verified_derivation" in e for e in r2.errors)


def test_duplicate_and_invalid_step_references(real_registry: KnowledgeRegistry) -> None:
    validator = PlanValidator(real_registry)
    prov = StepProvenance(
        original_equation_number="(1)",
        source_page=3,
        layer="layered_system",
        verification_status="verified",
    )
    plan = DerivationPlan(
        plan_id="plan-dup",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_001",
        ordered_equation_ids=["PAPER_EQ_001"],
        steps=[
            DerivationStep(
                step_index=1,
                step_id="STEP_001",
                operation=OperationType.LOAD_AXIOM,
                input_equation_ids=["NON_EXISTENT_EQ"],
                output_equation_id="PAPER_EQ_001",
                required_symbols=["UNKNOWN_SYM"],
                provenance=prov,
            ),
            DerivationStep(
                step_index=2,
                step_id="STEP_001",  # duplicate step_id
                operation=OperationType.SIMPLIFY,
                input_equation_ids=[],
                output_equation_id="PAPER_EQ_001",  # duplicate output
                provenance=prov,
            ),
        ],
    )
    res = validator.validate(plan)
    assert res.valid is False
    assert res.enforced_status == PlanStatus.INVALID
    assert any("Duplicate step_id" in e for e in res.errors)
    assert any("unknown input_equation_id" in e for e in res.errors)
    assert any("unknown symbol" in e for e in res.errors)


def test_incorrect_dependency_ordering_and_missing_closure_step(
    real_registry: KnowledgeRegistry,
) -> None:
    planner = DerivationPlanner(real_registry)
    validator = PlanValidator(real_registry)
    params, assumptions = _complete_inputs(real_registry, ["PAPER_EQ_005"])

    plan = planner.plan(
        DerivationRequest(
            target_equation_id="PAPER_EQ_005",
            parameters=params,
            assumptions=assumptions,
        )
    )
    # Remove steps so closure equation is omitted from READY plan
    omitted = plan.model_copy(update={"steps": []})
    res_omitted = validator.validate(omitted)
    assert res_omitted.valid is False
    assert res_omitted.enforced_status == PlanStatus.INVALID

    # Reverse step order on PAPER_EQ_003 (depends on PAPER_EQ_004)
    params3, asm3 = _complete_inputs(real_registry, ["PAPER_EQ_003"])
    plan3 = planner.plan(
        DerivationRequest(
            target_equation_id="PAPER_EQ_003",
            parameters=params3,
            assumptions=asm3,
        )
    )
    reversed_steps = list(reversed(plan3.steps))
    bad_order = plan3.model_copy(
        update={
            "ordered_equation_ids": list(reversed(plan3.ordered_equation_ids)),
            "steps": [
                s.model_copy(update={"step_index": i}) for i, s in enumerate(reversed_steps, 1)
            ],
        }
    )
    res_order = validator.validate(bad_order)
    assert res_order.valid is False
    assert res_order.enforced_status == PlanStatus.INVALID


def test_cycle_detection_in_validator() -> None:
    reg = _make_synthetic_registry(
        equations=[_eq("EQ_A", deps=["EQ_B"]), _eq("EQ_B", deps=["EQ_A"])],
        graph_nodes=[
            DerivationNode(id="EQ_A", stage="s1", depends_on=["EQ_B"]),
            DerivationNode(id="EQ_B", stage="s2", depends_on=["EQ_A"]),
        ],
    )
    validator = PlanValidator(reg)
    plan = DerivationPlan(
        plan_id="plan-cyc",
        status=PlanStatus.READY,
        target_equation_id="EQ_A",
    )
    res = validator.validate(plan)
    assert res.valid is False
    assert res.enforced_status == PlanStatus.INVALID
    assert any("Circular dependency" in e for e in res.errors)


def test_correction_blockers_cannot_be_bypassed_in_m1_or_m2(
    real_registry: KnowledgeRegistry,
) -> None:
    m1_validator = PlanValidator(real_registry)
    m2_validator = PlanValidator(
        real_registry,
        capabilities=PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system")),
    )

    # Direct M1 blocker (CORR_001) marked READY -> caught and enforced BLOCKED
    tampered_m1 = DerivationPlan(
        plan_id="plan-b1",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_013",
        ordered_equation_ids=["PAPER_EQ_013"],
    )
    r1 = m1_validator.validate(tampered_m1)
    assert r1.valid is False
    assert r1.enforced_status == PlanStatus.BLOCKED

    # Indirect M1 blocker (PAPER_EQ_014 depends on PAPER_EQ_013)
    tampered_ind = DerivationPlan(
        plan_id="plan-b2",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_014",
        ordered_equation_ids=["PAPER_EQ_014"],
    )
    r2 = m1_validator.validate(tampered_ind)
    assert r2.valid is False
    assert r2.enforced_status == PlanStatus.BLOCKED

    # M2 blocker (PAPER_EQ_021 / CORR_013) even when M2 is enabled -> still BLOCKED
    tampered_m2 = DerivationPlan(
        plan_id="plan-b3",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_021",
        ordered_equation_ids=["PAPER_EQ_021"],
    )
    r3 = m2_validator.validate(tampered_m2)
    assert r3.valid is False
    assert r3.enforced_status == PlanStatus.BLOCKED


def test_disabled_layer_marked_ready_vs_valid_not_implemented(
    real_registry: KnowledgeRegistry,
) -> None:
    planner = DerivationPlanner(real_registry)
    validator = PlanValidator(real_registry)

    # Valid NOT_IMPLEMENTED plan for clean M2 equation PAPER_EQ_019
    ni_plan = planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_019"))
    assert ni_plan.status == PlanStatus.NOT_IMPLEMENTED
    res_valid_ni = validator.validate(ni_plan)
    assert res_valid_ni.valid is True
    assert res_valid_ni.enforced_status == PlanStatus.NOT_IMPLEMENTED

    # Same M2 equation falsely marked READY -> rejected, enforced NOT_IMPLEMENTED
    tampered_ready = ni_plan.model_copy(update={"status": PlanStatus.READY})
    res_bad_ready = validator.validate(tampered_ready)
    assert res_bad_ready.valid is False
    assert res_bad_ready.enforced_status == PlanStatus.NOT_IMPLEMENTED


def test_missing_inputs_or_dependencies_cannot_be_ready(
    real_registry: KnowledgeRegistry,
) -> None:
    planner = DerivationPlanner(real_registry)
    validator = PlanValidator(real_registry)

    inc_plan = planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_005"))
    assert inc_plan.status == PlanStatus.INCOMPLETE
    res_inc = validator.validate(inc_plan)
    assert res_inc.valid is True
    assert res_inc.enforced_status == PlanStatus.INCOMPLETE

    tampered_ready = inc_plan.model_copy(update={"status": PlanStatus.READY})
    res_bad = validator.validate(tampered_ready)
    assert res_bad.valid is False
    assert res_bad.enforced_status == PlanStatus.INCOMPLETE
