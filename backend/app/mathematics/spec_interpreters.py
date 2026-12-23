"""Generic interpreters for declarative KB derivation specifications (Stage 5)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import sympy as sp

from app.knowledge.models import (
    BoundaryConditionSpec,
    DerivationSpecification,
    InertiaOperatorSpec,
    StrainConventionSpec,
)
from app.knowledge.registry import KnowledgeRegistry
from app.mathematics.provenance import DerivationTrace, TransformationStep
from app.mathematics.symbolic_engine import SymbolicEngine

DerivationMode = Literal["paper_faithful", "independent_audit"]


@dataclass(frozen=True)
class NormalizationRecord:
    """Provenance record for boundary/interface row normalization."""

    condition_id: str
    original_latex: str
    normalized_latex: str
    removed_factors: list[str]
    status: Literal["normalized", "unchanged", "inconclusive"]
    details: str


def require_derivation_spec(kb_registry: KnowledgeRegistry) -> DerivationSpecification:
    """Return the loaded DerivationSpecification or raise a clear error."""
    spec = kb_registry.bundle.derivation_spec
    if spec is None:
        raise ValueError("KnowledgeBaseBundle is missing required DerivationSpecification (derivation_spec.yaml).")
    return spec


def build_strain_substitutions(
    engine: SymbolicEngine,
    spec: StrainConventionSpec,
    displacement_exprs: dict[str, sp.Basic],
    trace: DerivationTrace,
) -> dict[sp.Basic, sp.Basic]:
    """Stage 5A: Construct strain-displacement substitutions from declarative StrainConventionSpec."""
    fn_args = {sym: tuple(spec.coordinates) for sym in spec.displacement_symbols}
    subs: dict[sp.Basic, sp.Basic] = {}
    fn_replacements: dict[sp.Basic, sp.Basic] = {}
    for sym in spec.displacement_symbols:
        if sym not in displacement_exprs:
            raise ValueError(f"Missing displacement expression for '{sym}' in strain spec '{spec.id}'.")
        fn_replacements[sp.Function(sym)(*(sp.Symbol(c) for c in spec.coordinates))] = displacement_exprs[sym]

    for strain_name, latex_expr in spec.definitions.items():
        parsed_expr, _ = engine.parse_to_sympy(latex_expr, extra_function_args=fn_args)
        expr_with_disp = parsed_expr.xreplace(fn_replacements)
        if not isinstance(next(iter(displacement_exprs.values())), sp.Function):
            expr_with_disp = expr_with_disp.doit()
        subs[sp.Symbol(strain_name)] = expr_with_disp

    trace.add_step(
        TransformationStep(
            step_id=f"SPEC_STRAIN_{spec.id.upper()}",
            operation=f"interpret_strain_spec:{spec.id}",
            input_latex=", ".join(sorted(spec.definitions.keys())),
            output_latex=", ".join(f"{k.name} = {sp.latex(v)}" for k, v in subs.items()),
            source_equation_ids=list(spec.source_equation_ids),
            assumptions_used=list(spec.assumptions),
            verification_status="verified",
        )
    )
    return subs


def build_inertia_term(
    engine: SymbolicEngine,
    spec: InertiaOperatorSpec,
    displacement_fn: sp.Basic,
    mode: DerivationMode,
    trace: DerivationTrace,
) -> sp.Basic:
    """Stage 5B: Construct nonlocal inertia operator from declarative InertiaOperatorSpec."""
    rho_sym = sp.Symbol(spec.density_symbol)
    eps_sym = sp.Symbol(spec.nonlocal_param_symbol)
    t_sym = sp.Symbol(spec.time_coordinate)
    nonlocal_sign = spec.nonlocal_sign_by_mode[mode]

    d2_dt2 = sp.diff(displacement_fn, t_sym, 2)
    lap_terms = sum(sp.diff(displacement_fn, sp.Symbol(c), 2, t_sym, 2) for c in spec.laplacian_coordinates)
    factor_val = sp.Integer(spec.factor) if float(spec.factor).is_integer() else sp.nsimplify(spec.factor)
    inertia_expr = factor_val * rho_sym * (d2_dt2 + nonlocal_sign * (eps_sym**2) * lap_terms)

    trace.add_step(
        TransformationStep(
            step_id=f"SPEC_INERTIA_{spec.id.upper()}",
            operation=f"interpret_inertia_spec:{spec.id}:{mode}",
            input_latex=sp.latex(displacement_fn),
            output_latex=sp.latex(inertia_expr),
            source_equation_ids=list(spec.source_equation_ids),
            assumptions_used=list(spec.assumptions),
            verification_status="conditional" if mode == "paper_faithful" else "verified",
        )
    )
    return inertia_expr


def evaluate_boundary_condition(
    engine: SymbolicEngine,
    spec: BoundaryConditionSpec,
    field_exprs: dict[str, sp.Basic],
    mode: DerivationMode,
    trace: DerivationTrace,
) -> sp.Basic:
    """Stage 5C: Evaluate a declarative BoundaryConditionSpec at its target coordinates."""
    expr_latex = spec.expression_by_mode[mode]
    parsed_expr, _ = engine.parse_to_sympy(expr_latex)
    placeholder_syms = {name: sp.Symbol(name) for name in field_exprs}
    substituted = parsed_expr.xreplace({placeholder_syms[k]: v for k, v in field_exprs.items()})

    eval_subs: dict[sp.Basic, sp.Basic] = {}
    for coord_name, val_latex in spec.evaluate_at.items():
        val_expr, _ = engine.parse_to_sympy(val_latex)
        eval_subs[sp.Symbol(coord_name)] = val_expr
    evaluated = sp.expand(substituted.subs(eval_subs))

    trace.add_step(
        TransformationStep(
            step_id=f"SPEC_BC_{spec.id}",
            operation=f"interpret_boundary_condition:{spec.id}:{mode}",
            input_latex=expr_latex,
            output_latex=sp.latex(evaluated),
            source_equation_ids=list(spec.source_equation_ids),
            assumptions_used=list(spec.assumptions),
            verification_status="conditional",
        )
    )
    return evaluated


def _divisor_covered_by_nonzero_assumptions(
    divisor: sp.Basic,
    nonzero_assumptions: list[str],
    kb_registry: KnowledgeRegistry,
) -> bool:
    """Return True if divisor is provably nonzero from numeric value or declared nonzero assumptions."""
    if divisor.is_number:
        return bool(divisor != 0)
    if not nonzero_assumptions:
        return False
    # Map declared KB symbol IDs (including tensor families like B_prime_ij) to allowed SymPy prefixes
    allowed_names = set(nonzero_assumptions)
    for sym_id in nonzero_assumptions:
        rec = kb_registry.get_symbol(sym_id)
        if rec and rec.id.endswith("_ij"):
            prefix = rec.id[:-2]
            for free in divisor.free_symbols:
                if free.name.startswith(prefix):
                    allowed_names.add(free.name)
    return bool(divisor.free_symbols) and all(s.name in allowed_names for s in divisor.free_symbols)


def normalize_condition_equation(
    kb_registry: KnowledgeRegistry,
    engine: SymbolicEngine,
    spec: BoundaryConditionSpec,
    expr: sp.Basic,
    trace: DerivationTrace,
) -> tuple[sp.Basic, NormalizationRecord]:
    """Stage 5D: Identify and remove provably nonzero scalar factors while preserving equivalence."""
    norm_spec = spec.normalization
    original_latex = sp.latex(expr)
    current = expr
    removed_factors: list[str] = []
    removed_product = sp.Integer(1)

    # 1. Remove nonzero exponential factors (exp(...) is never 0)
    if norm_spec.remove_exponential_factors:
        factored = sp.factor_terms(current)
        exp_factors: list[sp.Basic] = []
        # Collect common exp(...) factors across all additive terms
        terms = factored.as_ordered_terms()
        if terms:
            common_exps = None
            for term in terms:
                term_exps = {f for f in term.as_ordered_factors() if isinstance(f, sp.exp)}
                common_exps = term_exps if common_exps is None else (common_exps & term_exps)
            if common_exps:
                exp_factors = sorted(common_exps, key=str)
        # Also handle combined exp(A + B) by checking exp(I*k*(y - c*t)) / exp(...)
        for ef in exp_factors:
            current = sp.expand(current / ef)
            removed_factors.append(sp.latex(ef))
            removed_product *= ef

        # If terms share exp(I*k*(y - c*t)) inside exp(k*... + I*k*(y - c*t)), factor common exp
        remaining_exps = [f for f in current.atoms(sp.exp) if f.has(sp.Symbol("y"), sp.Symbol("t"))]
        if remaining_exps:
            harm_candidate = sp.exp(sp.I * sp.Symbol("k") * (sp.Symbol("y") - sp.Symbol("c") * sp.Symbol("t")))
            divided = sp.expand(current / harm_candidate)
            if not divided.has(sp.Symbol("y"), sp.Symbol("t")):
                current = divided
                removed_factors.append(sp.latex(harm_candidate))
                removed_product *= harm_candidate

        # Remove constant-in-(y,t) common exponential grading factor (e.g. exp(-a*H))
        z_free_exps = sorted(
            [f for f in current.atoms(sp.exp) if not f.has(sp.Symbol("D_11"), sp.Symbol("R_21"))],
            key=str,
        )
        for ef in z_free_exps:
            if all(sp.expand(t / ef).as_numer_denom()[1] == 1 for t in current.as_ordered_terms()):
                cand = sp.expand(current / ef)
                if cand != current and not cand.has(ef):
                    current = cand
                    removed_factors.append(sp.latex(ef))
                    removed_product *= ef

    # 2. Remove declared positive/nonzero symbol powers (e.g. k)
    for sym_name in norm_spec.remove_positive_power_symbols:
        sym = sp.Symbol(sym_name)
        terms = current.as_ordered_terms()
        if terms:
            powers: list[int] = []
            for term in terms:
                p = 0
                for factor in term.as_ordered_factors():
                    if isinstance(factor, sp.exp):
                        continue
                    if factor == sym:
                        p += 1
                    elif factor.is_Pow and factor.base == sym and factor.exp.is_Integer and factor.exp > 0:
                        p += int(factor.exp)
                powers.append(p)
            min_pow = min(powers)
            if min_pow > 0:
                factor = sym**min_pow
                current = sp.expand(current / factor)
                removed_factors.append(sp.latex(factor))
                removed_product *= factor

    # 3. Optional composite scalar divisor (only if provably nonzero under declared assumptions)
    if norm_spec.scalar_divisor_latex:
        divisor, _ = engine.parse_to_sympy(norm_spec.scalar_divisor_latex)
        if not _divisor_covered_by_nonzero_assumptions(divisor, norm_spec.nonzero_assumptions, kb_registry):
            rec = NormalizationRecord(
                condition_id=spec.id,
                original_latex=original_latex,
                normalized_latex=sp.latex(current),
                removed_factors=removed_factors,
                status="inconclusive",
                details=f"Cannot safely divide by '{norm_spec.scalar_divisor_latex}': nonzero assumption not established.",
            )
            trace.add_step(
                TransformationStep(
                    step_id=f"SPEC_NORM_{spec.id}",
                    operation=f"normalize_condition:{spec.id}",
                    input_latex=original_latex,
                    output_latex=sp.latex(current),
                    source_equation_ids=list(spec.source_equation_ids),
                    assumptions_used=list(spec.assumptions),
                    verification_status="inconclusive",
                )
            )
            return current, rec
        cand = sp.expand(sp.cancel(current / divisor))
        if sp.expand(cand * divisor - current) != 0:
            rec = NormalizationRecord(
                condition_id=spec.id,
                original_latex=original_latex,
                normalized_latex=sp.latex(current),
                removed_factors=removed_factors,
                status="inconclusive",
                details=f"Divisor '{norm_spec.scalar_divisor_latex}' did not factor cleanly.",
            )
            return current, rec
        current = cand
        removed_factors.append(sp.latex(divisor))
        removed_product *= divisor

    # Verify mathematical equivalence: current * removed_product == expr
    if sp.expand(current * removed_product - expr) != 0:
        rec = NormalizationRecord(
            condition_id=spec.id,
            original_latex=original_latex,
            normalized_latex=original_latex,
            removed_factors=[],
            status="inconclusive",
            details="Normalized expression failed equivalence check against original expression.",
        )
        return expr, rec

    status: Literal["normalized", "unchanged", "inconclusive"] = "normalized" if removed_factors else "unchanged"
    rec = NormalizationRecord(
        condition_id=spec.id,
        original_latex=original_latex,
        normalized_latex=sp.latex(current),
        removed_factors=removed_factors,
        status=status,
        details=f"Removed nonzero factors: {removed_factors}" if removed_factors else "No removable scalar factors.",
    )
    trace.add_step(
        TransformationStep(
            step_id=f"SPEC_NORM_{spec.id}",
            operation=f"normalize_condition:{spec.id}",
            input_latex=original_latex,
            output_latex=sp.latex(current),
            source_equation_ids=list(spec.source_equation_ids),
            assumptions_used=list(spec.assumptions),
            verification_status="verified",
        )
    )
    return current, rec
