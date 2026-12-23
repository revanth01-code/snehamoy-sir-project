"""Independent post-construction validator for DerivationPlan objects."""

from __future__ import annotations

from app.input_pipeline.input_validator import validate_parameters_and_inputs
from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.dependency_resolver import DependencyResolver
from app.reasoning.plan_models import (
    DerivationPlan,
    DerivationRequest,
    PlannerCapabilities,
    PlanStatus,
    ValidationResult,
)


class PlanValidator:
    """Independently validates structure, dependencies, blockers, capabilities, and safety."""

    def __init__(
        self,
        registry: KnowledgeRegistry,
        capabilities: PlannerCapabilities | None = None,
    ) -> None:
        self.registry = registry
        self.capabilities = capabilities or PlannerCapabilities()
        self.resolver = DependencyResolver(registry=registry, capabilities=self.capabilities)

    def _validate_structure_and_steps(
        self,
        plan: DerivationPlan,
        direct_dependencies: dict[str, list[str]],
        expected_closure: list[str],
    ) -> list[str]:
        errors: list[str] = []
        equations = self.registry.bundle.equations
        symbols = self.registry.bundle.symbols

        if not plan.plan_id.strip():
            errors.append("plan_id must be a non-empty string.")

        # Validate ordered_equation_ids references and topological ordering
        pos: dict[str, int] = {}
        for idx, eid in enumerate(plan.ordered_equation_ids):
            if eid not in equations:
                errors.append(f"ordered_equation_ids contains unknown equation '{eid}'.")
            if eid in pos:
                errors.append(f"ordered_equation_ids contains duplicate equation '{eid}'.")
            pos[eid] = idx

        for eid, deps in direct_dependencies.items():
            if eid in pos:
                for dep in deps:
                    if dep in pos and pos[dep] >= pos[eid]:
                        errors.append(
                            f"ordered_equation_ids violates dependency order: '{dep}' must precede '{eid}'."
                        )

        # Validate steps if present
        seen_step_ids: set[str] = set()
        seen_outputs: set[str] = set()
        for expected_idx, step in enumerate(plan.steps, start=1):
            if step.step_index != expected_idx:
                errors.append(
                    f"Step '{step.step_id}' has step_index={step.step_index}, expected {expected_idx}."
                )
            if step.step_id in seen_step_ids:
                errors.append(f"Duplicate step_id '{step.step_id}' in plan steps.")
            seen_step_ids.add(step.step_id)

            out_id = step.output_equation_id
            if out_id not in equations:
                errors.append(f"Step '{step.step_id}' references unknown output_equation_id '{out_id}'.")
            if out_id in seen_outputs:
                errors.append(f"Duplicate output_equation_id '{out_id}' across steps.")

            for sym_id in step.required_symbols:
                if sym_id not in symbols:
                    errors.append(
                        f"Step '{step.step_id}' references unknown symbol '{sym_id}'."
                    )

            for in_id in step.input_equation_ids:
                if in_id not in equations:
                    errors.append(
                        f"Step '{step.step_id}' references unknown input_equation_id '{in_id}'."
                    )
                elif in_id not in seen_outputs:
                    errors.append(
                        f"Step '{step.step_id}' consumes '{in_id}' before any earlier step produces it."
                    )

            # Verify dependency graph ordering when step consumes inputs
            if step.input_equation_ids and out_id in direct_dependencies:
                missing_step_deps = [
                    d for d in direct_dependencies[out_id] if d not in seen_outputs
                ]
                if missing_step_deps:
                    errors.append(
                        f"Step '{step.step_id}' for '{out_id}' executes before dependencies {missing_step_deps}."
                    )

            seen_outputs.add(out_id)

        if plan.steps and plan.status == PlanStatus.READY:
            missing_from_steps = [eid for eid in expected_closure if eid not in seen_outputs]
            if missing_from_steps:
                errors.append(
                    f"READY plan omits required closure equations from steps: {missing_from_steps}."
                )
            if plan.target_equation_id not in seen_outputs:
                errors.append(
                    f"READY plan does not produce target equation '{plan.target_equation_id}'."
                )

        return errors

    def validate(
        self,
        plan: DerivationPlan,
        request: DerivationRequest | None = None,
    ) -> ValidationResult:
        """Independently validate a DerivationPlan using precedence INVALID > BLOCKED > NOT_IMPLEMENTED > INCOMPLETE > READY."""
        errors: list[str] = []

        # 1. Verification safety (catches model_construct bypasses)
        if plan.is_verified_derivation is not False:
            errors.append(
                "is_verified_derivation must be False; a plan is never a verified derivation."
            )
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.INVALID,
                errors=errors,
            )

        if request is not None and plan.target_equation_id != request.target_equation_id:
            errors.append(
                f"Plan target '{plan.target_equation_id}' does not match request target "
                f"'{request.target_equation_id}'."
            )
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.INVALID,
                errors=errors,
            )

        # 2. Dependency integrity & cycle check via DependencyResolver
        resolution = self.resolver.resolve(
            target_equation_id=plan.target_equation_id,
            supplied_equation_ids=request.supplied_equation_ids if request is not None else None,
            capabilities=self.capabilities,
        )
        if not resolution.valid:
            errors.extend(resolution.invalid_reasons)
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.INVALID,
                errors=errors,
            )

        # 3. Structural & step-ordering checks
        struct_errors = self._validate_structure_and_steps(
            plan=plan,
            direct_dependencies=resolution.direct_dependencies,
            expected_closure=resolution.ordered_equation_ids,
        )
        if struct_errors:
            errors.extend(struct_errors)
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.INVALID,
                errors=errors,
            )

        # 4. Correction safety across the full transitive closure (non-bypassable for all layers)
        blockers = self.registry.get_blocking_corrections([plan.target_equation_id])
        if blockers:
            if plan.status != PlanStatus.BLOCKED:
                blocker_ids = [b.correction_id or b.affected_record_id for b in blockers]
                errors.append(
                    f"Plan has status '{plan.status.value}' but must be 'blocked' due to corrections: {blocker_ids}."
                )
            return ValidationResult(
                valid=len(errors) == 0,
                enforced_status=PlanStatus.BLOCKED,
                errors=errors,
            )

        # 5. Capability consistency (valid unenabled layers -> NOT_IMPLEMENTED, never READY or INVALID)
        if resolution.unimplemented_layers:
            if plan.status != PlanStatus.NOT_IMPLEMENTED:
                errors.append(
                    f"Plan has status '{plan.status.value}' but requires unenabled layer(s) "
                    f"{resolution.unimplemented_layers}; must be 'not_implemented'."
                )
            return ValidationResult(
                valid=len(errors) == 0,
                enforced_status=PlanStatus.NOT_IMPLEMENTED,
                errors=errors,
            )

        # 6. Input & dependency completeness (independently re-evaluated when request is provided)
        if request is not None:
            param_issues, missing_inputs, missing_assumptions = validate_parameters_and_inputs(
                parameters=request.parameters,
                matched_equation_ids=resolution.ordered_equation_ids,
                registry=self.registry,
                provided_assumptions=request.assumptions,
            )
            has_incomplete_items = bool(
                resolution.missing_dependencies
                or param_issues
                or missing_inputs
                or missing_assumptions
            )
        else:
            has_incomplete_items = bool(
                plan.missing_dependencies
                or plan.missing_inputs
                or plan.missing_assumptions
                or plan.parameter_issues
            )
        if has_incomplete_items:
            if plan.status != PlanStatus.INCOMPLETE:
                errors.append(
                    f"Plan has status '{plan.status.value}' but has missing inputs/assumptions/dependencies; "
                    "must be 'incomplete'."
                )
            return ValidationResult(
                valid=len(errors) == 0,
                enforced_status=PlanStatus.INCOMPLETE,
                errors=errors,
            )

        # 7. READY check (must have steps covering the target & closure)
        if not plan.steps:
            errors.append("A READY plan must contain at least one DerivationStep.")
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.INVALID,
                errors=errors,
            )

        step_outputs = {s.output_equation_id for s in plan.steps}
        missing_from_steps = [
            eid for eid in resolution.ordered_equation_ids if eid not in step_outputs
        ]
        if missing_from_steps:
            errors.append(
                f"READY plan omits required closure equations from steps: {missing_from_steps}."
            )
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.INVALID,
                errors=errors,
            )

        if plan.status != PlanStatus.READY:
            errors.append(
                f"Plan has status '{plan.status.value}' when all checks pass; expected 'ready'."
            )
            return ValidationResult(
                valid=False,
                enforced_status=PlanStatus.READY,
                errors=errors,
            )

        return ValidationResult(
            valid=True,
            enforced_status=PlanStatus.READY,
            errors=[],
        )
