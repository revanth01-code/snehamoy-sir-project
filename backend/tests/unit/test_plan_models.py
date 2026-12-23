"""Focused unit tests for Member 2 derivation planner Pydantic models."""

import pytest
from pydantic import ValidationError

from app.reasoning.plan_models import (
    DEFAULT_ENABLED_LAYERS,
    DerivationPlan,
    DerivationRequest,
    DerivationStep,
    EquationProvenance,
    OperationType,
    PlanExecutionResult,
    PlannerCapabilities,
    PlanStatus,
    StepExecutionResult,
    StepProvenance,
    ValidationResult,
)
from app.schemas.common import ParameterInput
from app.schemas.responses import (
    BlockingCorrectionInfo,
    MissingInputInfo,
    ParameterValidationIssue,
)


def test_plan_status_enum_values() -> None:
    assert {s.value for s in PlanStatus} == {
        "ready",
        "incomplete",
        "blocked",
        "invalid",
        "not_implemented",
    }


def test_planner_capabilities_default_m1_first_and_extensible() -> None:
    default_caps = PlannerCapabilities()
    assert default_caps.enabled_layers == DEFAULT_ENABLED_LAYERS
    assert default_caps.enabled_layers == ("M1", "layered_system")
    assert default_caps.allow_symbolic_unknowns is True

    # Layer-agnostic: can enable M2, interface, limiting_case via config
    extended_caps = PlannerCapabilities(
        enabled_layers=("M1", "M2", "layered_system", "interface", "limiting_case", "M1")
    )
    assert extended_caps.enabled_layers == (
        "M1",
        "M2",
        "layered_system",
        "interface",
        "limiting_case",
    )

    with pytest.raises(ValidationError):
        PlannerCapabilities(enabled_layers=())


def test_derivation_request_reuses_parameter_input() -> None:
    req = DerivationRequest(
        target_equation_id="PAPER_EQ_011",
        supplied_equation_ids=["PAPER_EQ_007", "PAPER_EQ_008"],
        parameters={"a": ParameterInput(value=0.1, unit="1/m", layer="M1")},
        assumptions=["ASM_001"],
    )
    assert req.target_equation_id == "PAPER_EQ_011"
    assert req.parameters["a"].unit == "1/m"
    assert req.mode == "paper_defined"


def test_derivation_plan_never_marked_as_verified_derivation() -> None:
    step = DerivationStep(
        step_index=1,
        step_id="STEP_001",
        operation=OperationType.LOAD_AXIOM,
        input_equation_ids=[],
        output_equation_id="PAPER_EQ_001",
        required_symbols=["u", "v", "w"],
        required_assumptions=["ASM_001"],
        provenance=StepProvenance(
            original_equation_number="(1)",
            source_page=3,
            layer="layered_system",
            verification_status="verified",
        ),
    )
    plan = DerivationPlan(
        plan_id="plan-123",
        status=PlanStatus.READY,
        target_equation_id="PAPER_EQ_001",
        ordered_equation_ids=["PAPER_EQ_001"],
        steps=[step],
        layers_involved=["layered_system"],
        provenance_summary={
            "PAPER_EQ_001": EquationProvenance(
                equation_id="PAPER_EQ_001",
                original_equation_number="(1)",
                source_page=3,
                layer="layered_system",
                verification_status="verified",
            )
        },
    )
    assert plan.is_verified_derivation is False

    with pytest.raises(ValidationError):
        DerivationPlan(
            plan_id="plan-123",
            status=PlanStatus.READY,
            target_equation_id="PAPER_EQ_001",
            is_verified_derivation=True,  # type: ignore[arg-type]
        )


def test_plan_reuses_existing_response_models_and_execution_models() -> None:
    plan = DerivationPlan(
        plan_id="plan-456",
        status=PlanStatus.BLOCKED,
        target_equation_id="PAPER_EQ_021",
        layers_involved=["M2", "layered_system"],
        unimplemented_layers=["M2"],
        missing_dependencies=["PAPER_EQ_019"],
        missing_inputs=[
            MissingInputInfo(
                symbol="rho_prime_2",
                layer="M2",
                expected_unit="kg/m^3",
                reason="Missing density.",
            )
        ],
        parameter_issues=[ParameterValidationIssue(symbol="b", issue="Missing unit.")],
        blocking_corrections=[
            BlockingCorrectionInfo(
                correction_id="CORR_013",
                affected_record_id="PAPER_EQ_021",
                record_type="equation",
                verification_status="needs_review",
                review_status="human_review_required",
                reason="Nonlocal inertia sign audit pending.",
            )
        ],
        rejection_reasons=["Blocked by CORR_013."],
    )
    assert plan.blocking_corrections[0].correction_id == "CORR_013"
    assert plan.unimplemented_layers == ["M2"]

    val = ValidationResult(valid=True, enforced_status=PlanStatus.BLOCKED)
    assert val.valid is True

    exec_res = PlanExecutionResult(
        plan_id="plan-456",
        success=True,
        step_results=[
            StepExecutionResult(
                step_id="STEP_001",
                output_equation_id="PAPER_EQ_001",
                success=True,
                result_latex="u = 0",
            )
        ],
        final_equation_id="PAPER_EQ_001",
        verified=False,
    )
    assert exec_res.verified is False
