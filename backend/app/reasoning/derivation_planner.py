"""Capability-driven, deterministic Derivation Planner (M1-first, layer-agnostic)."""

from __future__ import annotations

import uuid

from app.input_pipeline.input_validator import validate_parameters_and_inputs
from app.knowledge.models import EquationRecord
from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.dependency_resolver import DependencyResolver
from app.reasoning.plan_models import (
    DerivationPlan,
    DerivationRequest,
    DerivationStep,
    EquationProvenance,
    OperationType,
    PlannerCapabilities,
    PlanStatus,
    StepProvenance,
    ValidationResult,
)
from app.reasoning.plan_validator import PlanValidator
from app.schemas.responses import BlockingCorrectionInfo

_CATEGORY_TO_OPERATION: dict[str, OperationType] = {
    "kinematics": OperationType.LOAD_AXIOM,
    "constitutive": OperationType.SUBSTITUTE,
    "functional_grading": OperationType.LOAD_AXIOM,
    "governing": OperationType.SUBSTITUTE,
    "displacement_solution": OperationType.APPLY_TRIAL_SOLUTION,
    "algebraic_system": OperationType.COLLECT_COEFFICIENTS,
    "characteristic": OperationType.ELIMINATE_VARIABLE,
    "boundary": OperationType.APPLY_BOUNDARY_CONDITION,
    "interface": OperationType.APPLY_BOUNDARY_CONDITION,
    "auxiliary": OperationType.SIMPLIFY,
    "dispersion": OperationType.SIMPLIFY,
    "special_case": OperationType.SIMPLIFY,
    "validation": OperationType.SIMPLIFY,
}


class DerivationPlanner:
    """Builds validated, traceable equation-to-equation derivation plans."""

    def __init__(
        self,
        registry: KnowledgeRegistry,
        capabilities: PlannerCapabilities | None = None,
    ) -> None:
        self.registry = registry
        self.capabilities = capabilities or PlannerCapabilities()
        self.resolver = DependencyResolver(registry=registry, capabilities=self.capabilities)

    def _build_provenance_summary(
        self, ordered_equation_ids: list[str]
    ) -> dict[str, EquationProvenance]:
        summary: dict[str, EquationProvenance] = {}
        for eid in ordered_equation_ids:
            eq = self.registry.get_equation(eid)
            if eq is None:
                continue
            summary[eid] = EquationProvenance(
                equation_id=eq.id,
                original_equation_number=eq.original_equation_number,
                source_page=eq.source_page,
                layer=eq.layer,
                verification_status=eq.verification_status,
                review_status=eq.review_status,
            )
        return summary

    @staticmethod
    def _select_operation(
        eq: EquationRecord,
        deps: list[str],
        is_supplied: bool,
    ) -> OperationType:
        if is_supplied or not deps:
            return OperationType.LOAD_AXIOM
        return _CATEGORY_TO_OPERATION.get(eq.category, OperationType.SIMPLIFY)

    def _build_steps(
        self,
        ordered_equation_ids: list[str],
        direct_dependencies: dict[str, list[str]],
        supplied_equation_ids: list[str],
    ) -> list[DerivationStep]:
        supplied_set = set(supplied_equation_ids)
        eq_to_step_id: dict[str, str] = {}
        steps: list[DerivationStep] = []

        for idx, eid in enumerate(ordered_equation_ids, start=1):
            eq = self.registry.get_equation(eid)
            if eq is None:
                continue
            step_id = f"STEP_{idx:03d}"
            eq_to_step_id[eid] = step_id

            deps = direct_dependencies.get(eid, [])
            is_supplied = eid in supplied_set
            operation = self._select_operation(eq, deps, is_supplied)
            input_eq_ids = [] if is_supplied else list(deps)
            parent_step_ids = [eq_to_step_id[d] for d in input_eq_ids if d in eq_to_step_id]

            steps.append(
                DerivationStep(
                    step_index=idx,
                    step_id=step_id,
                    operation=operation,
                    input_equation_ids=input_eq_ids,
                    output_equation_id=eq.id,
                    required_symbols=list(eq.symbols),
                    required_assumptions=list(eq.assumptions),
                    latex_preference="computational_latex" if eq.computational_latex else "latex",
                    provenance=StepProvenance(
                        original_equation_number=eq.original_equation_number,
                        source_page=eq.source_page,
                        layer=eq.layer,
                        verification_status=eq.verification_status,
                        parent_step_ids=parent_step_ids,
                    ),
                )
            )
        return steps

    def plan(self, request: DerivationRequest) -> DerivationPlan:
        """Convert a DerivationRequest into a capability- and correction-gated DerivationPlan."""
        plan_id = str(uuid.uuid4())

        # 1-3. Validate IDs, resolve transitive closure, and detect cycles
        resolution = self.resolver.resolve(
            target_equation_id=request.target_equation_id,
            supplied_equation_ids=request.supplied_equation_ids,
            capabilities=self.capabilities,
        )
        if not resolution.valid:
            return DerivationPlan(
                plan_id=plan_id,
                status=PlanStatus.INVALID,
                target_equation_id=request.target_equation_id,
                rejection_reasons=resolution.invalid_reasons,
            )

        provenance_summary = self._build_provenance_summary(resolution.ordered_equation_ids)

        # 4. Enforce correction-status blocking across the entire dependency closure
        blockers = self.registry.get_blocking_corrections([request.target_equation_id])
        blocking_info = [
            BlockingCorrectionInfo(
                correction_id=b.correction_id,
                affected_record_id=b.affected_record_id,
                record_type=b.record_type,
                verification_status=b.verification_status,
                review_status=b.review_status,
                reason=b.reason,
            )
            for b in blockers
        ]
        if blocking_info:
            reasons = [
                f"Blocked by {b.correction_id or b.verification_status} on {b.affected_record_id}: {b.reason}"
                for b in blocking_info
            ]
            return DerivationPlan(
                plan_id=plan_id,
                status=PlanStatus.BLOCKED,
                target_equation_id=request.target_equation_id,
                ordered_equation_ids=resolution.ordered_equation_ids,
                layers_involved=resolution.layers_involved,
                unimplemented_layers=resolution.unimplemented_layers,
                blocking_corrections=blocking_info,
                rejection_reasons=reasons,
                provenance_summary=provenance_summary,
            )

        # 5. Check capability enablement (M1-first: M2/interface return NOT_IMPLEMENTED, not INVALID)
        if resolution.unimplemented_layers:
            layers_str = ", ".join(resolution.unimplemented_layers)
            reasons = [f"Execution capability is not enabled for layer(s): {layers_str}."]
            return DerivationPlan(
                plan_id=plan_id,
                status=PlanStatus.NOT_IMPLEMENTED,
                target_equation_id=request.target_equation_id,
                ordered_equation_ids=resolution.ordered_equation_ids,
                layers_involved=resolution.layers_involved,
                unimplemented_layers=resolution.unimplemented_layers,
                rejection_reasons=reasons,
                provenance_summary=provenance_summary,
            )

        # 6-7. Validate parameters, units, assumptions, and missing dependencies
        param_issues, missing_inputs, missing_assumptions = validate_parameters_and_inputs(
            parameters=request.parameters,
            matched_equation_ids=resolution.ordered_equation_ids,
            registry=self.registry,
            provided_assumptions=request.assumptions,
        )

        incomplete_reasons: list[str] = []
        if resolution.missing_dependencies:
            incomplete_reasons.append(
                f"Missing required upstream equations: {', '.join(resolution.missing_dependencies)}."
            )
        if missing_inputs:
            incomplete_reasons.append(
                f"Missing required input parameter(s): {', '.join(m.symbol for m in missing_inputs)}."
            )
        if param_issues:
            incomplete_reasons.extend(issue.issue for issue in param_issues)
        if missing_assumptions:
            incomplete_reasons.append(
                f"Missing required assumption(s): {len(missing_assumptions)}."
            )

        if incomplete_reasons:
            return DerivationPlan(
                plan_id=plan_id,
                status=PlanStatus.INCOMPLETE,
                target_equation_id=request.target_equation_id,
                ordered_equation_ids=resolution.ordered_equation_ids,
                layers_involved=resolution.layers_involved,
                missing_dependencies=resolution.missing_dependencies,
                missing_inputs=missing_inputs,
                missing_assumptions=missing_assumptions,
                parameter_issues=param_issues,
                rejection_reasons=incomplete_reasons,
                provenance_summary=provenance_summary,
            )

        # 8-10. Build ordered steps with full provenance; is_verified_derivation remains False
        steps = self._build_steps(
            ordered_equation_ids=resolution.ordered_equation_ids,
            direct_dependencies=resolution.direct_dependencies,
            supplied_equation_ids=request.supplied_equation_ids,
        )
        return DerivationPlan(
            plan_id=plan_id,
            status=PlanStatus.READY,
            target_equation_id=request.target_equation_id,
            ordered_equation_ids=resolution.ordered_equation_ids,
            steps=steps,
            layers_involved=resolution.layers_involved,
            provenance_summary=provenance_summary,
            is_verified_derivation=False,
        )

    def plan_and_validate(
        self, request: DerivationRequest
    ) -> tuple[DerivationPlan, ValidationResult]:
        """Run the end-to-end planning + independent validation workflow."""
        plan = self.plan(request)
        validator = PlanValidator(registry=self.registry, capabilities=self.capabilities)
        validation = validator.validate(plan, request=request)
        return plan, validation
