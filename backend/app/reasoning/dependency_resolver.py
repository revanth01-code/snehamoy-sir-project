"""Layer-agnostic dependency resolver with cycle detection and capability inspection."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.plan_models import PlannerCapabilities


class DependencyResolutionResult(BaseModel):
    """Structured output of resolving a target equation's transitive dependencies."""

    valid: bool
    target_equation_id: str
    ordered_equation_ids: list[str] = Field(default_factory=list)
    direct_dependencies: dict[str, list[str]] = Field(default_factory=dict)
    layers_involved: list[str] = Field(default_factory=list)
    unimplemented_layers: list[str] = Field(default_factory=list)
    missing_dependencies: list[str] = Field(default_factory=list)
    unknown_equation_ids: list[str] = Field(default_factory=list)
    cycle_path: list[str] = Field(default_factory=list)
    invalid_reasons: list[str] = Field(default_factory=list)


class DependencyResolver:
    """Resolves transitive equation dependencies dynamically across all KB layers."""

    def __init__(
        self,
        registry: KnowledgeRegistry,
        capabilities: PlannerCapabilities | None = None,
    ) -> None:
        self.registry = registry
        self.capabilities = capabilities or PlannerCapabilities()

    def _get_direct_dependencies(self, eq_id: str) -> list[str]:
        """Read dependencies from derivation_graph first, falling back to EquationRecord."""
        node = self.registry.bundle.derivation_graph.get(eq_id)
        if node is not None:
            return list(node.depends_on)
        eq = self.registry.get_equation(eq_id)
        if eq is not None:
            return list(eq.dependencies)
        return []

    def resolve(
        self,
        target_equation_id: str,
        supplied_equation_ids: list[str] | None = None,
        capabilities: PlannerCapabilities | None = None,
    ) -> DependencyResolutionResult:
        """Resolve, validate, and topologically order dependencies for a target equation."""
        active_caps = capabilities or self.capabilities
        supplied_list = list(dict.fromkeys(supplied_equation_ids or []))
        equations = self.registry.bundle.equations

        unknown_ids: list[str] = []
        invalid_reasons: list[str] = []

        if not target_equation_id or target_equation_id not in equations:
            unknown_ids.append(target_equation_id)
            invalid_reasons.append(
                f"Target equation '{target_equation_id}' does not exist in the knowledge base."
            )

        for sup_id in supplied_list:
            if sup_id not in equations and sup_id not in unknown_ids:
                unknown_ids.append(sup_id)
                invalid_reasons.append(
                    f"Supplied equation '{sup_id}' does not exist in the knowledge base."
                )

        if unknown_ids:
            return DependencyResolutionResult(
                valid=False,
                target_equation_id=target_equation_id,
                unknown_equation_ids=unknown_ids,
                invalid_reasons=invalid_reasons,
            )

        # 3-color DFS: 0 = unvisited, 1 = visiting, 2 = visited
        state: dict[str, int] = {}
        stack: list[str] = []
        ordered: list[str] = []
        direct_deps_map: dict[str, list[str]] = {}
        cycle_path: list[str] = []

        def dfs(eid: str) -> None:
            if eid not in equations:
                if eid not in unknown_ids:
                    unknown_ids.append(eid)
                    invalid_reasons.append(
                        f"Referenced dependency '{eid}' does not exist in the knowledge base."
                    )
                return

            cur_state = state.get(eid, 0)
            if cur_state == 1:
                if not cycle_path:
                    idx = stack.index(eid)
                    cycle_path.extend(stack[idx:] + [eid])
                    invalid_reasons.append(
                        f"Circular dependency detected: {' -> '.join(cycle_path)}."
                    )
                return
            if cur_state == 2:
                return

            state[eid] = 1
            stack.append(eid)

            deps = self._get_direct_dependencies(eid)
            direct_deps_map[eid] = deps
            for dep in deps:
                dfs(dep)

            stack.pop()
            state[eid] = 2
            ordered.append(eid)

        dfs(target_equation_id)

        if unknown_ids or cycle_path:
            return DependencyResolutionResult(
                valid=False,
                target_equation_id=target_equation_id,
                unknown_equation_ids=unknown_ids,
                cycle_path=cycle_path,
                invalid_reasons=invalid_reasons,
            )

        # Collect all layers involved across the closure (preserving deterministic order)
        layers_involved: list[str] = []
        for eid in ordered:
            eq = equations[eid]
            layer = eq.layer or "unspecified"
            if layer not in layers_involved:
                layers_involved.append(layer)

        enabled_set = set(active_caps.enabled_layers)
        unimplemented_layers = [layer for layer in layers_involved if layer not in enabled_set]

        # Check sufficiency when user explicitly supplies a non-empty starting equation set
        missing_dependencies: list[str] = []
        if supplied_list:
            supplied_set = set(supplied_list)
            covered: dict[str, bool] = {}
            for eid in ordered:
                if eid in supplied_set:
                    covered[eid] = True
                else:
                    deps = direct_deps_map[eid]
                    if deps and all(covered.get(d, False) for d in deps):
                        covered[eid] = True
                    else:
                        covered[eid] = False
                        if not deps and eid not in missing_dependencies:
                            missing_dependencies.append(eid)

        return DependencyResolutionResult(
            valid=True,
            target_equation_id=target_equation_id,
            ordered_equation_ids=ordered,
            direct_dependencies=direct_deps_map,
            layers_involved=layers_involved,
            unimplemented_layers=unimplemented_layers,
            missing_dependencies=missing_dependencies,
        )
