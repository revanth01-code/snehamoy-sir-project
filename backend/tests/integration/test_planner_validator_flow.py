"""Integration tests for the end-to-end Planner -> Validator workflow."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.derivation_planner import DerivationPlanner
from app.reasoning.plan_models import (
    DerivationPlan,
    DerivationRequest,
    PlannerCapabilities,
    PlanStatus,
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


def test_valid_m1_request_end_to_end(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)
    params, assumptions = _complete_inputs(real_registry, ["PAPER_EQ_006"])
    req = DerivationRequest(
        target_equation_id="PAPER_EQ_006",
        parameters=params,
        assumptions=assumptions,
    )

    plan, validation = planner.plan_and_validate(req)

    assert plan.status == PlanStatus.READY
    assert plan.is_verified_derivation is False
    assert validation.valid is True
    assert validation.enforced_status == PlanStatus.READY
    assert validation.errors == []


def test_missing_parameters_and_missing_assumptions(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)

    # Missing parameters
    req_no_params = DerivationRequest(target_equation_id="PAPER_EQ_005")
    plan1, val1 = planner.plan_and_validate(req_no_params)
    assert plan1.status == PlanStatus.INCOMPLETE
    assert len(plan1.missing_inputs) > 0
    assert val1.valid is True
    assert val1.enforced_status == PlanStatus.INCOMPLETE

    # Parameters provided, assumptions missing
    params, _ = _complete_inputs(real_registry, ["PAPER_EQ_005"])
    req_no_asm = DerivationRequest(target_equation_id="PAPER_EQ_005", parameters=params)
    plan2, val2 = planner.plan_and_validate(req_no_asm)
    assert plan2.status == PlanStatus.INCOMPLETE
    assert plan2.missing_inputs == []
    assert len(plan2.missing_assumptions) > 0
    assert val2.valid is True
    assert val2.enforced_status == PlanStatus.INCOMPLETE


def test_invalid_equation_id(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)
    req = DerivationRequest(target_equation_id="PAPER_EQ_DOES_NOT_EXIST")

    plan, val = planner.plan_and_validate(req)
    assert plan.status == PlanStatus.INVALID
    assert val.valid is False
    assert val.enforced_status == PlanStatus.INVALID


def test_direct_and_indirect_correction_blockers(real_registry: KnowledgeRegistry) -> None:
    planner = DerivationPlanner(real_registry)

    # Direct: PAPER_EQ_013 (CORR_001)
    plan_dir, val_dir = planner.plan_and_validate(
        DerivationRequest(target_equation_id="PAPER_EQ_013")
    )
    assert plan_dir.status == PlanStatus.BLOCKED
    assert val_dir.valid is True
    assert val_dir.enforced_status == PlanStatus.BLOCKED

    # Indirect: PAPER_EQ_014 depends on PAPER_EQ_013
    plan_ind, val_ind = planner.plan_and_validate(
        DerivationRequest(target_equation_id="PAPER_EQ_014")
    )
    assert plan_ind.status == PlanStatus.BLOCKED
    assert val_ind.valid is True
    assert val_ind.enforced_status == PlanStatus.BLOCKED


def test_m2_disabled_vs_enabled_and_m2_blocker(real_registry: KnowledgeRegistry) -> None:
    # M2 disabled -> clean M2 equation returns NOT_IMPLEMENTED
    m1_planner = DerivationPlanner(real_registry)
    plan_disabled, val_disabled = m1_planner.plan_and_validate(
        DerivationRequest(target_equation_id="PAPER_EQ_019")
    )
    assert plan_disabled.status == PlanStatus.NOT_IMPLEMENTED
    assert plan_disabled.unimplemented_layers == ["M2"]
    assert val_disabled.valid is True
    assert val_disabled.enforced_status == PlanStatus.NOT_IMPLEMENTED

    # M2 enabled -> PAPER_EQ_019 becomes READY
    m2_caps = PlannerCapabilities(enabled_layers=("M1", "M2", "layered_system"))
    m2_planner = DerivationPlanner(real_registry, capabilities=m2_caps)
    params, assumptions = _complete_inputs(real_registry, ["PAPER_EQ_019"])
    plan_enabled, val_enabled = m2_planner.plan_and_validate(
        DerivationRequest(
            target_equation_id="PAPER_EQ_019",
            parameters=params,
            assumptions=assumptions,
        )
    )
    assert plan_enabled.status == PlanStatus.READY
    assert val_enabled.valid is True
    assert val_enabled.enforced_status == PlanStatus.READY

    # M2 enabled -> PAPER_EQ_021 (CORR_013) MUST still be BLOCKED
    plan_m2_blocked, val_m2_blocked = m2_planner.plan_and_validate(
        DerivationRequest(target_equation_id="PAPER_EQ_021")
    )
    assert plan_m2_blocked.status == PlanStatus.BLOCKED
    assert any(b.correction_id == "CORR_013" for b in plan_m2_blocked.blocking_corrections)
    assert val_m2_blocked.valid is True
    assert val_m2_blocked.enforced_status == PlanStatus.BLOCKED


def test_tampered_planner_outputs_caught_by_independent_validator(
    real_registry: KnowledgeRegistry,
) -> None:
    planner = DerivationPlanner(real_registry)
    validator = PlanValidator(real_registry)

    # 1. Tamper INCOMPLETE plan by clearing missing_* fields and forcing READY
    req_inc = DerivationRequest(target_equation_id="PAPER_EQ_005")
    inc_plan = planner.plan(req_inc)
    tampered_inc = inc_plan.model_copy(
        update={
            "status": PlanStatus.READY,
            "missing_inputs": [],
            "missing_assumptions": [],
            "missing_dependencies": [],
            "parameter_issues": [],
        }
    )
    val_inc = validator.validate(tampered_inc, request=req_inc)
    assert val_inc.valid is False
    assert val_inc.enforced_status == PlanStatus.INCOMPLETE

    # 2. Tamper BLOCKED plan by clearing blocking_corrections and forcing READY
    req_blk = DerivationRequest(target_equation_id="PAPER_EQ_013")
    blk_plan = planner.plan(req_blk)
    tampered_blk = blk_plan.model_copy(
        update={"status": PlanStatus.READY, "blocking_corrections": []}
    )
    val_blk = validator.validate(tampered_blk, request=req_blk)
    assert val_blk.valid is False
    assert val_blk.enforced_status == PlanStatus.BLOCKED

    # 3. Tamper is_verified_derivation=True via model_construct
    params, assumptions = _complete_inputs(real_registry, ["PAPER_EQ_005"])
    req_ok = DerivationRequest(
        target_equation_id="PAPER_EQ_005",
        parameters=params,
        assumptions=assumptions,
    )
    ready_plan = planner.plan(req_ok)
    tampered_verified = DerivationPlan.model_construct(
        **{**ready_plan.model_dump(), "is_verified_derivation": True}
    )
    val_ver = validator.validate(tampered_verified, request=req_ok)
    assert val_ver.valid is False
    assert val_ver.enforced_status == PlanStatus.INVALID


def test_missing_dependency_and_deterministic_repeated_planning(
    real_registry: KnowledgeRegistry,
) -> None:
    planner = DerivationPlanner(real_registry)
    params, assumptions = _complete_inputs(real_registry, ["PAPER_EQ_006"])

    # Missing dependency
    req_dep = DerivationRequest(
        target_equation_id="PAPER_EQ_006",
        supplied_equation_ids=["PAPER_EQ_001"],
        parameters=params,
        assumptions=assumptions,
    )
    plan_dep, val_dep = planner.plan_and_validate(req_dep)
    assert plan_dep.status == PlanStatus.INCOMPLETE
    assert plan_dep.missing_dependencies == ["PAPER_EQ_002", "PAPER_EQ_004", "PAPER_EQ_005"]
    assert val_dep.valid is True
    assert val_dep.enforced_status == PlanStatus.INCOMPLETE

    # Deterministic repeated planning
    req_full = DerivationRequest(
        target_equation_id="PAPER_EQ_011",
        parameters={
            sym.id: ParameterInput(symbolic=True, layer=sym.layer)
            for sym in real_registry.get_required_input_symbols(["PAPER_EQ_011"])
        },
        assumptions=[asm.id for asm in real_registry.get_required_assumptions(["PAPER_EQ_011"])],
    )
    p1, v1 = planner.plan_and_validate(req_full)
    p2, v2 = planner.plan_and_validate(req_full)

    assert p1.status == PlanStatus.READY and p2.status == PlanStatus.READY
    assert p1.ordered_equation_ids == p2.ordered_equation_ids
    assert [s.output_equation_id for s in p1.steps] == [s.output_equation_id for s in p2.steps]
    assert v1 == v2
