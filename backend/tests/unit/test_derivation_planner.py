"""Unit tests for the capability-driven DerivationPlanner."""

from __future__ import annotations

from pathlib import Path
from typing import Any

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
    PlanExecutionResult,
    PlannerCapabilities,
    PlanStatus,
    StepExecutionResult,
    SymbolicExecutorProtocol,
)
from app.schemas.common import ParameterInput


class MockSymbolicExecutor:
    """Mock executor implementing SymbolicExecutorProtocol for independent Member 2 tests."""

    def execute_step(
        self,
        step: DerivationStep,
        context: dict[str, Any],
    ) -> StepExecutionResult:
        return StepExecutionResult(
            step_id=step.step_id,
            output_equation_id=step.output_equation_id,
            success=True,
            result_latex=f"{step.output_equation_id}_result = 0",
        )

    def execute_plan(
        self,
        plan: DerivationPlan,
        parameters: dict[str, ParameterInput],
    ) -> PlanExecutionResult:
        assert plan.status == PlanStatus.READY
        results = [self.execute_step(s, {"parameters": parameters}) for s in plan.steps]
        return PlanExecutionResult(
            plan_id=plan.plan_id,
            success=True,
            step_results=results,
            final_equation_id=plan.target_equation_id,
            final_latex=results[-1].result_latex if results else None,
            verified=False,
        )


@pytest.fixture(scope="module")
def real_registry() -> KnowledgeRegistry:
    kb_dir = Path(__file__).resolve().parents[3] / "knowledge_base"
    bundle = load_knowledge_base(kb_dir)
    return KnowledgeRegistry(bundle)


def _complete_inputs_for_closure(
    registry: KnowledgeRegistry, eq_ids: list[str]
) -> tuple[dict[str, ParameterInput], list[str]]:
    """Build valid symbolic ParameterInput and assumption IDs from the KB."""
    params: dict[str, ParameterInput] = {}
    for sym in registry.get_required_input_symbols(eq_ids):
        params[sym.id] = ParameterInput(symbolic=True, layer=sym.layer)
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


def _eq(
    eq_id: str,
    layer: str = "M1",
    deps: list[str] | None = None,
    verification_status: str = "verified",
    review_status: str | None = None,
    category: str = "governing",
) -> EquationRecord:
    return EquationRecord(
        id=eq_id,
        original_equation_number=f"({eq_id})",
        source_page=1,
        category=category,
        layer=layer,
        latex=f"{eq_id} = 0",
        dependencies=deps or [],
        description=f"Synthetic {eq_id}",
        verification_status=verification_status,
        review_status=review_status,
    )


def test_ready_m1_equation_and_mock_executor(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)
    params, assumptions = _complete_inputs_for_closure(real_registry, ["PAPER_EQ_006"])

    plan = planner.plan(
        DerivationRequest(
            target_equation_id="PAPER_EQ_006",
            parameters=params,
            assumptions=assumptions,
        )
    )

    assert plan.status == PlanStatus.READY
    assert plan.is_verified_derivation is False
    assert plan.ordered_equation_ids[-1] == "PAPER_EQ_006"
    assert len(plan.steps) == len(plan.ordered_equation_ids)
    assert [s.step_index for s in plan.steps] == list(range(1, len(plan.steps) + 1))

    # Provenance preserved on every step and summary
    for step in plan.steps:
        assert step.output_equation_id in plan.provenance_summary
        assert step.provenance.source_page >= 1
        assert step.provenance.verification_status == "verified"

    # Compatible with SymbolicExecutorProtocol mock
    executor: SymbolicExecutorProtocol = MockSymbolicExecutor()
    exec_result = executor.execute_plan(plan, params)
    assert exec_result.success is True
    assert exec_result.final_equation_id == "PAPER_EQ_006"
    assert exec_result.verified is False


def test_deterministic_step_ordering(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)
    params, assumptions = _complete_inputs_for_closure(real_registry, ["PAPER_EQ_011"])
    req = DerivationRequest(
        target_equation_id="PAPER_EQ_011",
        parameters=params,
        assumptions=assumptions,
    )
    p1 = planner.plan(req)
    p2 = planner.plan(req)

    assert p1.status == PlanStatus.READY
    assert p1.ordered_equation_ids == p2.ordered_equation_ids
    assert [s.output_equation_id for s in p1.steps] == [s.output_equation_id for s in p2.steps]
    assert [s.operation for s in p1.steps] == [s.operation for s in p2.steps]


def test_missing_user_parameters_and_assumptions(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)

    # Missing both parameters and assumptions
    plan_missing = planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_005"))
    assert plan_missing.status == PlanStatus.INCOMPLETE
    assert len(plan_missing.missing_inputs) > 0
    assert len(plan_missing.missing_assumptions) > 0
    assert plan_missing.is_verified_derivation is False

    # Provide parameters, omit assumptions -> still INCOMPLETE
    params, _ = _complete_inputs_for_closure(real_registry, ["PAPER_EQ_005"])
    plan_no_asm = planner.plan(
        DerivationRequest(target_equation_id="PAPER_EQ_005", parameters=params)
    )
    assert plan_no_asm.status == PlanStatus.INCOMPLETE
    assert plan_no_asm.missing_inputs == []
    assert len(plan_no_asm.missing_assumptions) > 0


def test_missing_dependencies_reported(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)
    params, assumptions = _complete_inputs_for_closure(real_registry, ["PAPER_EQ_006"])

    plan = planner.plan(
        DerivationRequest(
            target_equation_id="PAPER_EQ_006",
            supplied_equation_ids=["PAPER_EQ_001"],
            parameters=params,
            assumptions=assumptions,
        )
    )
    assert plan.status == PlanStatus.INCOMPLETE
    assert plan.missing_dependencies == ["PAPER_EQ_002", "PAPER_EQ_004", "PAPER_EQ_005"]


def test_unknown_target_unknown_dependency_and_cycle() -> None:
    reg = _make_synthetic_registry(
        equations=[
            _eq("EQ_A", deps=["EQ_B"]),
            _eq("EQ_B", deps=["EQ_A"]),
            _eq("EQ_BAD_DEP", deps=["EQ_DOES_NOT_EXIST"]),
        ],
        graph_nodes=[
            DerivationNode(id="EQ_A", stage="s1", depends_on=["EQ_B"]),
            DerivationNode(id="EQ_B", stage="s2", depends_on=["EQ_A"]),
            DerivationNode(id="EQ_BAD_DEP", stage="s3", depends_on=["EQ_DOES_NOT_EXIST"]),
        ],
    )
    planner = DerivationPlanner(reg)

    unknown_target = planner.plan(DerivationRequest(target_equation_id="NO_SUCH_EQ"))
    assert unknown_target.status == PlanStatus.INVALID

    unknown_dep = planner.plan(DerivationRequest(target_equation_id="EQ_BAD_DEP"))
    assert unknown_dep.status == PlanStatus.INVALID

    cyclic = planner.plan(DerivationRequest(target_equation_id="EQ_A"))
    assert cyclic.status == PlanStatus.INVALID
    assert any("Circular dependency" in r for r in cyclic.rejection_reasons)


def test_correction_blocked_direct_and_indirect(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)

    # Direct blocker: PAPER_EQ_013 (CORR_001)
    direct = planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_013"))
    assert direct.status == PlanStatus.BLOCKED
    assert any(b.correction_id == "CORR_001" for b in direct.blocking_corrections)
    assert direct.is_verified_derivation is False

    # Indirect blocker: PAPER_EQ_014 depends on PAPER_EQ_013
    indirect = planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_014"))
    assert indirect.status == PlanStatus.BLOCKED
    assert any(b.affected_record_id == "PAPER_EQ_013" for b in indirect.blocking_corrections)

    # Human-review-required blocker in M2: PAPER_EQ_021 (CORR_013) must still BLOCK
    m2_blocked = planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_021"))
    assert m2_blocked.status == PlanStatus.BLOCKED
    assert any(b.correction_id == "CORR_013" for b in m2_blocked.blocking_corrections)


def test_valid_m2_equation_returns_not_implemented_and_enables_via_config(
    real_registry: KnowledgeRegistry,
) -> None:
    m1_planner = DerivationPlanner(real_registry)
    m2_plan = m1_planner.plan(DerivationRequest(target_equation_id="PAPER_EQ_019"))

    assert m2_plan.status == PlanStatus.NOT_IMPLEMENTED
    assert m2_plan.unimplemented_layers == ["M2"]
    assert set(m2_plan.layers_involved) == {"layered_system", "M2"}
    assert m2_plan.is_verified_derivation is False

    # Enable M2 via configuration only
    m2_planner = DerivationPlanner(
        real_registry,
        capabilities=PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system")),
    )
    params, assumptions = _complete_inputs_for_closure(real_registry, ["PAPER_EQ_019"])
    enabled_plan = m2_planner.plan(
        DerivationRequest(
            target_equation_id="PAPER_EQ_019",
            parameters=params,
            assumptions=assumptions,
        )
    )
    assert enabled_plan.status == PlanStatus.READY
    assert enabled_plan.unimplemented_layers == []
    assert enabled_plan.steps[-1].output_equation_id == "PAPER_EQ_019"
    assert enabled_plan.steps[-1].operation == OperationType.SUBSTITUTE


def test_mixed_layer_dependency_chain_synthetic() -> None:
    reg = _make_synthetic_registry(
        equations=[
            _eq("EQ_SHARED", layer="layered_system", category="kinematics"),
            _eq("EQ_M1", layer="M1", deps=["EQ_SHARED"], category="governing"),
            _eq("EQ_M2", layer="M2", deps=["EQ_M1"], category="governing"),
        ],
        graph_nodes=[
            DerivationNode(id="EQ_SHARED", stage="kin", depends_on=[]),
            DerivationNode(id="EQ_M1", stage="m1", depends_on=["EQ_SHARED"]),
            DerivationNode(id="EQ_M2", stage="m2", depends_on=["EQ_M1"]),
        ],
    )
    m1_planner = DerivationPlanner(reg)
    res_m1 = m1_planner.plan(DerivationRequest(target_equation_id="EQ_M2"))
    assert res_m1.status == PlanStatus.NOT_IMPLEMENTED
    assert res_m1.unimplemented_layers == ["M2"]

    full_planner = DerivationPlanner(
        reg,
        capabilities=PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system")),
    )
    res_full = full_planner.plan(DerivationRequest(target_equation_id="EQ_M2"))
    assert res_full.status == PlanStatus.READY
    assert [s.output_equation_id for s in res_full.steps] == ["EQ_SHARED", "EQ_M1", "EQ_M2"]
    assert res_full.is_verified_derivation is False
