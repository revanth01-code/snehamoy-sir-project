"""Knowledge-base-driven symbolic derivation pipeline from selected inputs to Eq. (49).

Stage 1 architecture:
- Dynamically loads equations, symbols, assumptions, and correction statuses from KnowledgeRegistry.
- Executes transformations through Phase 4.1 SymbolicEngine APIs with full TransformationStep provenance.
- Preserves correction gates (never silently approving needs_review records).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Literal

import sympy as sp

from app.knowledge.registry import BlockingCorrection, KnowledgeRegistry
from app.mathematics.provenance import DerivationTrace, TransformationStep
from app.mathematics.spec_interpreters import (
    DerivationMode,
    NormalizationRecord,
    build_inertia_term,
    build_strain_substitutions,
    evaluate_boundary_condition,
    normalize_condition_equation,
    require_derivation_spec,
)
from app.mathematics.symbolic_engine import BlockedDerivationError, SymbolicEngine
from app.verification.symbolic_checks import EquivalenceResult, check_symbolic_equivalence


@dataclass(frozen=True)
class DiscrepancyRecord:
    """Explicit record of a divergence between paper-faithful and independent derivation."""

    equation_id: str
    correction_id: str | None
    description: str
    verification_status: str
    difference_latex: str


@dataclass
class MatrixComparisonEntry:
    row: int
    col: int
    symbol: str
    verification_status: str
    vs_source: EquivalenceResult
    vs_computational: EquivalenceResult | None = None


@dataclass(frozen=True)
class ClassicalLimitResult:
    """Classical isotropic half-space reduction result derived from `derived_matrix`."""

    status: Literal["equivalent", "not_equivalent", "inconclusive"]
    assumptions: list[str]
    block_triangular_verified: bool
    numeric_full_det_matches_product: bool
    rayleigh_check: EquivalenceResult
    details: str


@dataclass
class FullDerivationResult:
    mode: DerivationMode
    dependency_closure: list[str]
    selected_inputs: list[str]
    missing_intermediate_inputs: list[str]
    blocking_corrections: list[BlockingCorrection]
    m1_trace: DerivationTrace
    m2_trace: DerivationTrace
    bc_trace: DerivationTrace
    matrix_trace: DerivationTrace
    derived_matrix: sp.Matrix | None
    matrix_comparisons: list[MatrixComparisonEntry]
    status: Literal["completed", "blocked"] = "completed"
    blocked_reason: str | None = None
    derived_determinant: sp.Basic | None = None
    eq49_condition: sp.Equality | None = None
    classical_limit: ClassicalLimitResult | None = None
    m1_checks: dict[str, EquivalenceResult] = field(default_factory=dict)
    m2_checks: dict[str, EquivalenceResult] = field(default_factory=dict)
    bc_checks: dict[str, EquivalenceResult] = field(default_factory=dict)
    normalizations: list[NormalizationRecord] = field(default_factory=list)
    discrepancies: list[DiscrepancyRecord] = field(default_factory=list)


@dataclass
class DualModeDerivationResult:
    """Strictly separate outputs and traces for Mode A (paper_faithful) and Mode B (independent_audit)."""

    paper_faithful: FullDerivationResult
    independent_audit: FullDerivationResult


def build_derivation_dependency_map(
    kb_registry: KnowledgeRegistry,
    selected_inputs: list[str] | None = None,
    target_eq: str = "PAPER_EQ_049",
) -> tuple[list[str], list[str], list[BlockingCorrection]]:
    """Compute dependency closure to `target_eq`, missing intermediate inputs, and blockers."""
    selected = selected_inputs or [
        "PAPER_EQ_001",
        "PAPER_EQ_002",
        "PAPER_EQ_005",
        "PAPER_EQ_019",
        "PAPER_EQ_020",
        "PAPER_EQ_037",
        "PAPER_EQ_038",
    ]
    closure = kb_registry.get_dependency_closure([target_eq])
    selected_set = set(selected)
    missing_intermediates = [eid for eid in closure if eid not in selected_set and eid != target_eq]
    blockers = kb_registry.get_blocking_corrections([target_eq])
    return closure, missing_intermediates, blockers


def _split_kb_equation_lines(latex_str: str) -> list[str]:
    """Split a KB LaTeX block into individual equations while joining wrapped continuations."""
    # First split on \\ (display line breaks), then split single-line ", \quad" equation pairs
    raw_lines: list[str] = []
    for chunk in latex_str.split(r"\\"):
        chunk = chunk.strip()
        if not chunk:
            continue
        for sep in (r",\quad", r", \quad", r",\;", r", \;"):
            if sep in chunk:
                sub = [s.strip() for s in chunk.split(sep) if s.strip()]
                if all("=" in s for s in sub):
                    raw_lines.extend(sub)
                    break
        else:
            raw_lines.append(chunk)

    parts: list[str] = []
    for line in raw_lines:
        if parts and (line[0] in "+-=" or "=" not in parts[-1]):
            parts[-1] = f"{parts[-1]} {line}"
        else:
            parts.append(line)
    return [p.rstrip(".,;") for p in parts if p.strip()]


def _normalize_kb_latex(latex_str: str) -> str:
    """Normalize KB LaTeX quirks (implicit exponent products and primed powers) consistently."""
    normalized = (
        latex_str.replace("e^{ksz}", "e^{k s z}")
        .replace("e^{-ksz}", "e^{-k s z}")
        .replace("e^{kqz}", "e^{k q z}")
        .replace("e^{-kqz}", "e^{-k q z}")
        .replace("e^{ik(", "e^{i k(")
    )
    return re.sub(
        r"(\\[A-Za-z]+|[A-Za-z]+)_(\{[^}]+\}|[A-Za-z0-9]+)\^\{\\prime\s*(\d+)\}",
        r"(\1'_\2)^\3",
        normalized,
    )


def load_kb_equation_system(
    engine: SymbolicEngine,
    kb_registry: KnowledgeRegistry,
    eq_id: str,
    *,
    use_computational: bool = False,
    allow_blocked_for_audit: bool = False,
    rhs_only: bool = False,
    extra_function_args: dict[str, tuple[str, ...]] | None = None,
) -> tuple[list[sp.Basic | sp.Equality], list[str]]:
    """Dynamically load and parse a (possibly multi-line) KB equation record.

    Enforces `engine.assert_equations_unblocked([eq_id])` unless `allow_blocked_for_audit=True`.
    Returns `(parsed_expressions, blocking_correction_ids)`.
    """
    rec = kb_registry.get_equation(eq_id)
    if rec is None:
        raise KeyError(f"Missing KB equation: {eq_id}")

    blockers = kb_registry.get_blocking_corrections([eq_id])
    blocker_ids = sorted({b.correction_id for b in blockers if b.correction_id})
    if blockers and not allow_blocked_for_audit:
        engine.assert_equations_unblocked([eq_id])

    latex_str = rec.computational_latex if (use_computational and rec.computational_latex) else rec.latex
    assert latex_str is not None

    parsed: list[sp.Basic | sp.Equality] = []
    for part in _split_kb_equation_lines(latex_str):
        target = part.split("=", 1)[1].strip() if (rhs_only and "=" in part) else part
        target = _normalize_kb_latex(target)
        expr, _ = engine.parse_to_sympy(target, extra_function_args=extra_function_args)
        parsed.append(expr)
    return parsed, blocker_ids


def _to_residual(engine: SymbolicEngine, expr: sp.Basic | sp.Equality, eq_id: str, allow_blocked: bool = False) -> sp.Basic:
    if isinstance(expr, sp.Equality):
        if allow_blocked:
            return sp.expand(expr.lhs - expr.rhs)
        return engine.rearrange_to_residual(expr, source_equation_ids=[eq_id]).expr
    return expr


def _record_check(
    trace: DerivationTrace,
    step_id: str,
    operation: str,
    source_eqs: list[str],
    derived: sp.Basic,
    reference: sp.Basic,
    res: EquivalenceResult,
    blocking_ids: list[str] | None = None,
) -> None:
    trace.add_step(
        TransformationStep(
            step_id=step_id,
            operation=operation,
            input_latex=sp.latex(derived),
            output_latex=sp.latex(reference),
            source_equation_ids=source_eqs,
            verification_status=res.status,
            blocking_correction_ids=list(blocking_ids or []),
        )
    )


def _instantiate_grading_subs(
    engine: SymbolicEngine,
    kb_registry: KnowledgeRegistry,
    eq_id: str,
    index_pairs: list[tuple[str, str]],
    base_prefix: str,
    prime_prefix: str,
) -> tuple[dict[sp.Basic, sp.Basic], sp.Basic]:
    """Load grading law (Eq. 5 or Eq. 20) from KB and instantiate component substitutions."""
    eqs, _ = load_kb_equation_system(engine, kb_registry, eq_id)
    # First eq: B_ij = B'_ij * factor(z); Second eq: rho_k = rho'_k * factor(z)
    stiff_eq = eqs[0]
    dens_eq = eqs[1]
    assert isinstance(stiff_eq, sp.Equality) and isinstance(dens_eq, sp.Equality)

    base_sym = sp.Symbol(f"{base_prefix}_ij")
    prime_sym = sp.Symbol(f"{prime_prefix}_prime_ij")
    subs: dict[sp.Basic, sp.Basic] = {dens_eq.lhs: dens_eq.rhs}
    for i, j in index_pairs:
        c_base = sp.Symbol(f"{base_prefix}_{i}{j}")
        c_prime = sp.Symbol(f"{prime_prefix}_prime_{i}{j}")
        subs[c_base] = stiff_eq.rhs.subs({base_sym: c_base, prime_sym: c_prime})
    return subs, sp.simplify(dens_eq.rhs / sp.Symbol(str(dens_eq.lhs).replace("rho_", "rho_prime_")))


_DOMAIN_POSITIVE = ("k", "H", "b", "rho_prime_1", "rho_prime_2", "s_1", "s_2")
_DOMAIN_NONZERO = ("k", "H", "B_prime_22", "B_prime_23", "B_prime_33", "beta_1")


def _parse_chained_ratios(engine: SymbolicEngine, latex_str: str) -> tuple[sp.Basic, sp.Basic]:
    """Parse `<lhs> \\equiv <ratio_1> = <ratio_2>` into SymPy `(ratio_1, ratio_2)`."""
    cleaned = " ".join(line.strip() for line in latex_str.splitlines() if line.strip()).replace(r"\\", " ")
    if r"\equiv" not in cleaned:
        raise ValueError(f"Expected \\equiv in chained ratio equation: {cleaned}")
    _, rhs_chain = cleaned.split(r"\equiv", 1)
    r1_str, r2_str = rhs_chain.split("=", 1)
    r1, _ = engine.parse_to_sympy(_normalize_kb_latex(r1_str.strip()))
    r2, _ = engine.parse_to_sympy(_normalize_kb_latex(r2_str.strip()))
    return r1, r2


def derive_m1_chain(
    kb_registry: KnowledgeRegistry,
    engine: SymbolicEngine,
    *,
    mode: DerivationMode = "independent_audit",
) -> tuple[DerivationTrace, dict[str, EquivalenceResult], list[DiscrepancyRecord]]:
    """Derive M1 Eqs. (6)-(17) and App. A F1-F5 dynamically from verified KB Eqs. (1)-(12).

    Note: M1 Eqs. (1)-(12) and (17) are all `verified` in the KB with no
    discrepancies between the printed paper and independent derivation, so
    their mathematical derivations are identical in both `paper_faithful` and
    `independent_audit` modes (while each mode records its own `DerivationTrace`).
    Discrepancies in printed Eq. (13) (`CORR_001`) and App. A `F_1..F_5`
    (`CORR_009`) are flagged in `independent_audit` mode.
    """
    trace = DerivationTrace()
    checks: dict[str, EquivalenceResult] = {}
    discrepancies: list[DiscrepancyRecord] = []

    y, z, t = sp.symbols("y z t")
    u2_fn = sp.Function("u_2")(t, y, z)
    u3_fn = sp.Function("u_3")(t, y, z)

    spec = require_derivation_spec(kb_registry)

    # 1. Load M1 constitutive RHS from KB Eq. (3) and grading law from KB Eq. (5)
    eq3_rhs_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_003", rhs_only=True)
    # eq3_rhs_list order: tau11, tau22, tau33, tau23, tau13, tau12
    tau22_rhs, tau33_rhs, tau23_rhs = eq3_rhs_list[1], eq3_rhs_list[2], eq3_rhs_list[3]

    # Stage 5A: Interpret M1 strain-displacement convention from declarative KB spec
    strain_subs = build_strain_substitutions(
        engine, spec.strain_conventions["m1_pde"], {"u_2": u2_fn, "u_3": u3_fn}, trace
    )
    m1_grading_subs, grad_m1 = _instantiate_grading_subs(
        engine, kb_registry, "PAPER_EQ_005", [("2", "2"), ("2", "3"), ("3", "3")], "B", "B"
    )

    # Use SymbolicEngine.substitute with valid KB IDs
    res_tau22 = engine.substitute(tau22_rhs, {**strain_subs, **m1_grading_subs}, source_equation_ids=["PAPER_EQ_003", "PAPER_EQ_004", "PAPER_EQ_005"])
    res_tau33 = engine.substitute(tau33_rhs, {**strain_subs, **m1_grading_subs}, source_equation_ids=["PAPER_EQ_003", "PAPER_EQ_004", "PAPER_EQ_005"])
    res_tau23 = engine.substitute(tau23_rhs, {**strain_subs, **m1_grading_subs}, source_equation_ids=["PAPER_EQ_003", "PAPER_EQ_004", "PAPER_EQ_005"])
    trace.add_step(res_tau22.step)
    trace.add_step(res_tau33.step)
    trace.add_step(res_tau23.step)

    # 2. Differentiate stresses via SymbolicEngine to obtain spatial momentum operators
    d_tau22_dy = engine.differentiate(res_tau22.expr, y, source_equation_ids=["PAPER_EQ_002"])
    d_tau23_dz = engine.differentiate(res_tau23.expr, z, source_equation_ids=["PAPER_EQ_002"])
    d_tau23_dy = engine.differentiate(res_tau23.expr, y, source_equation_ids=["PAPER_EQ_002"])
    d_tau33_dz = engine.differentiate(res_tau33.expr, z, source_equation_ids=["PAPER_EQ_002"])

    pde_y_spatial = engine.expand((d_tau22_dy.expr + d_tau23_dz.expr) / grad_m1, source_equation_ids=["PAPER_EQ_002", "PAPER_EQ_005"])
    pde_z_spatial = engine.expand((d_tau23_dy.expr + d_tau33_dz.expr) / grad_m1, source_equation_ids=["PAPER_EQ_002", "PAPER_EQ_005"])
    trace.add_step(pde_y_spatial.step)
    trace.add_step(pde_z_spatial.step)

    # Stage 5B: Construct full M1 PDEs (Eqs. 6 & 7) using declarative inertia specs
    rho1_p = sp.Symbol("rho_prime_1")
    inertia_m1_y = build_inertia_term(engine, spec.inertia_specs["m1_y"], u2_fn, mode, trace)
    inertia_m1_z = build_inertia_term(engine, spec.inertia_specs["m1_z"], u3_fn, mode, trace)
    eq6_derived = sp.expand(pde_y_spatial.expr - inertia_m1_y)
    eq7_derived = sp.expand(pde_z_spatial.expr - inertia_m1_z)

    # Load KB Eqs. (6) and (7) dynamically and compare both spatial and full PDEs
    m1_fn_args = {"u_2": ("t", "y", "z"), "u_3": ("t", "y", "z")}
    eq6_kb_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_006", extra_function_args=m1_fn_args)
    eq7_kb_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_007", extra_function_args=m1_fn_args)
    eq6_kb = _to_residual(engine, eq6_kb_list[0], "PAPER_EQ_006")
    eq7_kb = _to_residual(engine, eq7_kb_list[0], "PAPER_EQ_007")

    checks["eq6_spatial"] = check_symbolic_equivalence(pde_y_spatial.expr, eq6_kb.subs(rho1_p, 0))
    checks["eq7_spatial"] = check_symbolic_equivalence(pde_z_spatial.expr, eq7_kb.subs(rho1_p, 0))
    checks["eq6_full"] = check_symbolic_equivalence(eq6_derived, eq6_kb)
    checks["eq7_full"] = check_symbolic_equivalence(eq7_derived, eq7_kb)
    _record_check(trace, "M1_VER_EQ6", "verify_eq6_full", ["PAPER_EQ_006"], eq6_derived, eq6_kb, checks["eq6_full"])
    _record_check(trace, "M1_VER_EQ7", "verify_eq7_full", ["PAPER_EQ_007"], eq7_derived, eq7_kb, checks["eq7_full"])

    # 3. Load harmonic trial solution Eq. (8) from KB and substitute into independently derived Eqs. (6) & (7)
    eq8_kb_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_008")
    u2_eq8, u3_eq8 = eq8_kb_list[0], eq8_kb_list[1]
    assert isinstance(u2_eq8, sp.Equality) and isinstance(u3_eq8, sp.Equality)

    trial_subs = {u2_fn: u2_eq8.rhs, u3_fn: u3_eq8.rhs}
    eq6_sub = engine.substitute(eq6_derived, trial_subs, source_equation_ids=["PAPER_EQ_002", "PAPER_EQ_003", "PAPER_EQ_005", "PAPER_EQ_008"])
    eq7_sub = engine.substitute(eq7_derived, trial_subs, source_equation_ids=["PAPER_EQ_002", "PAPER_EQ_003", "PAPER_EQ_005", "PAPER_EQ_008"])
    trace.add_step(eq6_sub.step)
    trace.add_step(eq7_sub.step)

    k, s, c = sp.symbols("k s c")
    harm = sp.exp(sp.I * k * (y - c * t))
    eq6_harm = sp.expand(eq6_sub.expr.doit() / (k**2 * harm))
    eq7_harm = sp.expand(eq7_sub.expr.doit() / (k**2 * harm))

    eq9_derived = sp.expand(eq6_harm.coeff(sp.exp(k * s * z)))
    eq10_derived = sp.expand(eq6_harm.coeff(sp.exp(-k * s * z)))
    eq11_derived = sp.expand(eq7_harm.coeff(sp.exp(k * s * z)))
    eq12_derived = sp.expand(eq7_harm.coeff(sp.exp(-k * s * z)))

    for name, derived, eq_id in [
        ("eq9", eq9_derived, "PAPER_EQ_009"),
        ("eq10", eq10_derived, "PAPER_EQ_010"),
        ("eq11", eq11_derived, "PAPER_EQ_011"),
        ("eq12", eq12_derived, "PAPER_EQ_012"),
    ]:
        kb_eqs, _ = load_kb_equation_system(engine, kb_registry, eq_id)
        ref = _to_residual(engine, kb_eqs[0], eq_id)
        checks[name] = check_symbolic_equivalence(
            derived, ref, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )
        _record_check(trace, f"M1_VER_{name.upper()}", f"verify_{name}", [eq_id], derived, ref, checks[name])

    # 4. Characteristic & amplitude ratios (Eqs. 13, 14, 17, App. A F1-F5)
    A1, D1, A2, D2 = sp.symbols("A_1 D_1 A_2 D_2")
    s1, s2 = sp.symbols("s_1 s_2")
    M11, M12 = sp.expand(eq9_derived.coeff(A1)), sp.expand(eq9_derived.coeff(D1))
    M21, M22 = sp.expand(eq11_derived.coeff(A1)), sp.expand(eq11_derived.coeff(D1))
    M10_11, M10_12 = sp.expand(eq10_derived.coeff(A2)), sp.expand(eq10_derived.coeff(D2))

    ratio_9 = sp.cancel(-M12 / M11)
    ratio_11 = sp.cancel(-M22 / M21)
    ratio_10 = sp.cancel(-M10_12 / M10_11)

    # Verify Eq. (13) against KB source_latex (CORR_001)
    eq13_rec = kb_registry.get_equation("PAPER_EQ_013")
    assert eq13_rec is not None
    eq13_r1, eq13_r2 = _parse_chained_ratios(engine, eq13_rec.source_latex or eq13_rec.latex)
    checks["eq13_first_ratio"] = check_symbolic_equivalence(
        ratio_9, eq13_r1, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
    )
    checks["eq13_second_ratio_vs_source"] = check_symbolic_equivalence(
        ratio_11, eq13_r2, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
    )
    _record_check(
        trace, "M1_VER_EQ13_R2", "verify_eq13_second_ratio", ["PAPER_EQ_013"],
        ratio_11, eq13_r2, checks["eq13_second_ratio_vs_source"], blocking_ids=["CORR_001"]
    )
    if mode == "independent_audit" and checks["eq13_second_ratio_vs_source"].status != "equivalent":
        discrepancies.append(
            DiscrepancyRecord(
                equation_id="PAPER_EQ_013",
                correction_id="CORR_001",
                description="Printed Eq. (13) second ratio has sign/coefficient typos relative to Eq. (11).",
                verification_status=checks["eq13_second_ratio_vs_source"].status,
                difference_latex=checks["eq13_second_ratio_vs_source"].difference_latex,
            )
        )

    det_m1 = sp.expand(M11 * M22 - M12 * M21)
    det_m1_poly = sp.Poly(det_m1, s)
    checks["eq14_quartic_degree"] = EquivalenceResult(
        status="equivalent" if det_m1_poly.degree() == 4 else "not_equivalent",
        difference_latex=str(det_m1_poly.degree() - 4),
        details=f"M1 characteristic determinant degree in s is {det_m1_poly.degree()}.",
    )

    # Verify all four gamma_1..gamma_4 against KB Eq. (17)
    eq17_lines = _split_kb_equation_lines(kb_registry.get_equation("PAPER_EQ_017").latex)
    eq17_1, _ = engine.parse_to_sympy(_normalize_kb_latex(eq17_lines[0].replace("_{1,2}", "_1")))
    eq17_2, _ = engine.parse_to_sympy(_normalize_kb_latex(eq17_lines[0].replace("_{1,2}", "_2")))
    eq17_3, _ = engine.parse_to_sympy(_normalize_kb_latex(eq17_lines[1].replace("_{3,4}", "_3").replace("s_{1,2}", "s_1")))
    eq17_4, _ = engine.parse_to_sympy(_normalize_kb_latex(eq17_lines[1].replace("_{3,4}", "_4").replace("s_{1,2}", "s_2")))
    for gname, gderived, gref in [
        ("eq17_gamma1", ratio_9.subs(s, s1), eq17_1.rhs),
        ("eq17_gamma2", ratio_9.subs(s, s2), eq17_2.rhs),
        ("eq17_gamma3", ratio_10.subs(s, s1), eq17_3.rhs),
        ("eq17_gamma4", ratio_10.subs(s, s2), eq17_4.rhs),
    ]:
        checks[gname] = check_symbolic_equivalence(
            gderived, gref, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )
        _record_check(trace, f"M1_VER_{gname.upper()}", f"verify_{gname}", ["PAPER_EQ_009", "PAPER_EQ_010", "PAPER_EQ_017"], gderived, gref, checks[gname])

    # Verify Appendix A F_1..F_5 against det_m1 coefficients (CORR_009)
    H, beta1, B22_p = sp.symbols("H beta_1 B_prime_22")
    det_m1_scaled = sp.Poly(sp.expand(det_m1.subs(rho1_p, B22_p / beta1**2) * k**2 * H**2), s)
    f_derived_coeffs = [det_m1_scaled.coeff_monomial(s**deg) for deg in (4, 3, 2, 1, 0)]
    app_f_eqs, app_f_blk = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_APP_A_F", allow_blocked_for_audit=True)
    for idx, (f_der, f_kb) in enumerate(zip(f_derived_coeffs, app_f_eqs), start=1):
        assert isinstance(f_kb, sp.Equality)
        chk = check_symbolic_equivalence(
            f_der, f_kb.rhs, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )
        checks[f"app_a_f{idx}"] = chk
        _record_check(trace, f"M1_VER_APP_F{idx}", f"verify_app_a_f{idx}", ["PAPER_EQ_APP_A_F"], f_der, f_kb.rhs, chk, blocking_ids=app_f_blk)
        if mode == "independent_audit" and chk.status != "equivalent":
            discrepancies.append(
                DiscrepancyRecord(
                    equation_id="PAPER_EQ_APP_A_F",
                    correction_id="CORR_009",
                    description=f"Appendix A F_{idx} does not match expanded M1 characteristic determinant.",
                    verification_status=chk.status,
                    difference_latex=chk.difference_latex,
                )
            )

    return trace, checks, discrepancies


def derive_m2_chain(
    kb_registry: KnowledgeRegistry,
    engine: SymbolicEngine,
    *,
    mode: DerivationMode = "independent_audit",
) -> tuple[DerivationTrace, dict[str, EquivalenceResult], list[DiscrepancyRecord]]:
    """Derive M2 Eqs. (21)-(36) dynamically from KB Eqs. (19)-(20), (23), (32)."""
    trace = DerivationTrace()
    checks: dict[str, EquivalenceResult] = {}
    discrepancies: list[DiscrepancyRecord] = []

    y, z, t = sp.symbols("y z t")
    v2_fn = sp.Function("v_2")(t, y, z)
    v3_fn = sp.Function("v_3")(t, y, z)

    spec = require_derivation_spec(kb_registry)

    # 1. Load M2 constitutive RHS from KB Eq. (19) and grading law from KB Eq. (20)
    eq19_rhs_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_019", rhs_only=True)
    # eq19_rhs_list order: sig11, sig22, sig33, sig23, sig13, sig12
    sig22_rhs, sig33_rhs, sig23_rhs = eq19_rhs_list[1], eq19_rhs_list[2], eq19_rhs_list[3]

    # Stage 5A: Interpret M2 strain-displacement convention from declarative KB spec
    strain_subs = build_strain_substitutions(
        engine, spec.strain_conventions["m2_pde"], {"v_2": v2_fn, "v_3": v3_fn}, trace
    )
    m2_grading_subs, grad_m2 = _instantiate_grading_subs(
        engine, kb_registry, "PAPER_EQ_020", [("2", "2"), ("2", "3"), ("2", "4"), ("3", "3"), ("3", "4"), ("4", "4")], "C", "C"
    )

    res_sig22 = engine.substitute(sig22_rhs, {**strain_subs, **m2_grading_subs}, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    res_sig33 = engine.substitute(sig33_rhs, {**strain_subs, **m2_grading_subs}, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    res_sig23 = engine.substitute(sig23_rhs, {**strain_subs, **m2_grading_subs}, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    trace.add_step(res_sig22.step)
    trace.add_step(res_sig33.step)
    trace.add_step(res_sig23.step)

    d_sig22_dy = engine.differentiate(res_sig22.expr, y, source_equation_ids=["PAPER_EQ_019"])
    d_sig23_dz = engine.differentiate(res_sig23.expr, z, source_equation_ids=["PAPER_EQ_019"])
    d_sig23_dy = engine.differentiate(res_sig23.expr, y, source_equation_ids=["PAPER_EQ_019"])
    d_sig33_dz = engine.differentiate(res_sig33.expr, z, source_equation_ids=["PAPER_EQ_019"])

    pde_y_res = engine.expand((d_sig22_dy.expr + d_sig23_dz.expr) / grad_m2, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    pde_z_res = engine.expand((d_sig23_dy.expr + d_sig33_dz.expr) / grad_m2, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    trace.add_step(pde_y_res.step)
    trace.add_step(pde_z_res.step)
    pde_y_spatial = pde_y_res.expr
    pde_z_spatial = pde_z_res.expr

    # Load KB Eqs. (21) & (22) (Eq. 21 is blocked by CORR_013, so audit mode)
    m2_fn_args = {"v_2": ("t", "y", "z"), "v_3": ("t", "y", "z")}
    eq21_kb_list, blk_21 = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_021", allow_blocked_for_audit=True, extra_function_args=m2_fn_args)
    eq22_kb_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_022", allow_blocked_for_audit=True, extra_function_args=m2_fn_args)
    eq21_kb = _to_residual(engine, eq21_kb_list[0], "PAPER_EQ_021", allow_blocked=True)
    eq22_kb = _to_residual(engine, eq22_kb_list[0], "PAPER_EQ_022", allow_blocked=True)

    rho2_p = sp.Symbol("rho_prime_2")
    checks["eq21_spatial"] = check_symbolic_equivalence(pde_y_spatial, eq21_kb.subs(rho2_p, 0))
    checks["eq22_spatial"] = check_symbolic_equivalence(pde_z_spatial, eq22_kb.subs(rho2_p, 0))
    _record_check(trace, "M2_VER_EQ21", "verify_eq21_spatial", ["PAPER_EQ_021"], pde_y_spatial, eq21_kb.subs(rho2_p, 0), checks["eq21_spatial"], blocking_ids=blk_21)
    _record_check(trace, "M2_VER_EQ22", "verify_eq22_spatial", ["PAPER_EQ_022"], pde_z_spatial, eq22_kb.subs(rho2_p, 0), checks["eq22_spatial"])

    # Stage 5B: Construct M2 inertia operators from declarative KB spec (preserving CORR_013 mode difference)
    inertia_m2_y = build_inertia_term(engine, spec.inertia_specs["m2_y"], v2_fn, mode, trace)
    inertia_m2_z = build_inertia_term(engine, spec.inertia_specs["m2_z"], v3_fn, mode, trace)
    eq21_derived = sp.expand(pde_y_spatial - inertia_m2_y)
    eq22_derived = sp.expand(pde_z_spatial - inertia_m2_z)

    if mode == "independent_audit":
        eq21_full_chk = check_symbolic_equivalence(eq21_derived, eq21_kb)
        checks["eq21_full_vs_printed_corr013"] = eq21_full_chk
        if eq21_full_chk.status != "equivalent":
            discrepancies.append(
                DiscrepancyRecord(
                    equation_id="PAPER_EQ_021",
                    correction_id="CORR_013",
                    description="Printed Eq. (21) has '-' sign on nonlocal inertia term instead of '+'.",
                    verification_status=eq21_full_chk.status,
                    difference_latex=eq21_full_chk.difference_latex,
                )
            )
    else:
        checks["eq21_full_paper_faithful"] = check_symbolic_equivalence(eq21_derived, eq21_kb)
    checks["eq22_full"] = check_symbolic_equivalence(eq22_derived, eq22_kb)

    # 2. Load harmonic trial solution Eq. (23) from KB and substitute
    eq23_kb_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_023", allow_blocked_for_audit=True)
    v2_eq23, v3_eq23 = eq23_kb_list[0], eq23_kb_list[1]
    assert isinstance(v2_eq23, sp.Equality) and isinstance(v3_eq23, sp.Equality)

    k, q, c = sp.symbols("k q c")
    harm = sp.exp(sp.I * k * (y - c * t))
    eq21_harm = sp.expand(eq21_derived.subs({v2_fn: v2_eq23.rhs, v3_fn: v3_eq23.rhs}).doit() / (k**2 * harm))
    eq22_harm = sp.expand(eq22_derived.subs({v2_fn: v2_eq23.rhs, v3_fn: v3_eq23.rhs}).doit() / (k**2 * harm))

    eq24_derived = sp.expand(eq21_harm.coeff(sp.exp(k * q * z)))
    eq25_derived = sp.expand(eq21_harm.coeff(sp.exp(-k * q * z)))
    eq26_derived = sp.expand(eq22_harm.coeff(sp.exp(k * q * z)))
    eq27_derived = sp.expand(eq22_harm.coeff(sp.exp(-k * q * z)))

    for name, derived, eq_id in [
        ("eq24", eq24_derived, "PAPER_EQ_024"),
        ("eq25", eq25_derived, "PAPER_EQ_025"),
        ("eq26_vs_printed_corr012", eq26_derived, "PAPER_EQ_026"),
        ("eq27_vs_printed_corr012", eq27_derived, "PAPER_EQ_027"),
    ]:
        kb_eqs, blk = load_kb_equation_system(engine, kb_registry, eq_id, allow_blocked_for_audit=True)
        ref = _to_residual(engine, kb_eqs[0], eq_id, allow_blocked=True)
        checks[name] = check_symbolic_equivalence(derived, ref)
        _record_check(trace, f"M2_VER_{name.upper()}", f"verify_{name}", [eq_id], derived, ref, checks[name], blocking_ids=blk)
        if mode == "independent_audit" and checks[name].status != "equivalent":
            discrepancies.append(
                DiscrepancyRecord(
                    equation_id=eq_id,
                    correction_id="CORR_012",
                    description=f"Printed {eq_id} swaps C'_33 and C'_34 in (log b)/k terms relative to Eq. (22).",
                    verification_status=checks[name].status,
                    difference_latex=checks[name].difference_latex,
                )
            )

    # 3. Verify eta_1..eta_4 (Eq. 32), Eq. (28), Eq. (29), and App. A J_1..J_5
    L1, R1, L2, R2 = sp.symbols("L_1 R_1 L_2 R_2")
    q1, q2 = sp.symbols("q_1 q_2")
    N1_11, N1_12 = sp.expand(eq24_derived.coeff(L1)), sp.expand(eq24_derived.coeff(R1))
    N2_11, N2_12 = sp.expand(eq25_derived.coeff(L2)), sp.expand(eq25_derived.coeff(R2))
    N26_21, N26_22 = sp.expand(eq26_derived.coeff(L1)), sp.expand(eq26_derived.coeff(R1))

    eta12_expr = sp.cancel(-N1_12 / N1_11)
    eta34_expr = sp.cancel(-N2_12 / N2_11)

    eq32_lines = _split_kb_equation_lines(kb_registry.get_equation("PAPER_EQ_032").latex)
    eq32_1, _ = engine.parse_to_sympy(_normalize_kb_latex(eq32_lines[0].replace("_{1,2}", "_1")))
    eq32_2, _ = engine.parse_to_sympy(_normalize_kb_latex(eq32_lines[0].replace("_{1,2}", "_2")))
    eq32_3, _ = engine.parse_to_sympy(_normalize_kb_latex(eq32_lines[1].replace("_{3,4}", "_3").replace("_{1,2}", "_1")))
    eq32_4, _ = engine.parse_to_sympy(_normalize_kb_latex(eq32_lines[1].replace("_{3,4}", "_4").replace("_{1,2}", "_2")))
    for ename, eder, eref in [
        ("eq32_eta1", eta12_expr.subs(q, q1), eq32_1.rhs),
        ("eq32_eta2", eta12_expr.subs(q, q2), eq32_2.rhs),
        ("eq32_eta3", eta34_expr.subs(q, q1), eq32_3.rhs),
        ("eq32_eta4", eta34_expr.subs(q, q2), eq32_4.rhs),
    ]:
        checks[ename] = check_symbolic_equivalence(
            eder, eref, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )
        _record_check(trace, f"M2_VER_{ename.upper()}", f"verify_{ename}", ["PAPER_EQ_024", "PAPER_EQ_025", "PAPER_EQ_032"], eder, eref, checks[ename])

    # Eq. (28) L_1/R_1 vs KB source_latex (CORR_012)
    eq28_rec = kb_registry.get_equation("PAPER_EQ_028")
    assert eq28_rec is not None
    eq28_r1, eq28_r2 = _parse_chained_ratios(engine, eq28_rec.source_latex or eq28_rec.latex)
    ratio_26 = sp.cancel(-N26_22 / N26_21)
    checks["eq28_first_ratio"] = check_symbolic_equivalence(
        eta12_expr, eq28_r1, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
    )
    checks["eq28_second_ratio_vs_source"] = check_symbolic_equivalence(
        ratio_26, eq28_r2, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
    )
    if mode == "independent_audit" and checks["eq28_second_ratio_vs_source"].status != "equivalent":
        discrepancies.append(
            DiscrepancyRecord(
                equation_id="PAPER_EQ_028",
                correction_id="CORR_012",
                description="Printed Eq. (28) second ratio inherits C'_33/C'_34 swap from Eq. (26).",
                verification_status=checks["eq28_second_ratio_vs_source"].status,
                difference_latex=checks["eq28_second_ratio_vs_source"].difference_latex,
            )
        )

    # Eq. (29) quartic degree & Appendix A J_1..J_5
    det_m2 = sp.expand(N1_11 * N26_22 - N1_12 * N26_21)
    det_m2_poly = sp.Poly(det_m2, q)
    checks["eq29_quartic_degree"] = EquivalenceResult(
        status="equivalent" if det_m2_poly.degree() == 4 else "not_equivalent",
        difference_latex=str(det_m2_poly.degree() - 4),
        details=f"M2 characteristic determinant degree in q is {det_m2_poly.degree()}.",
    )

    H, k_sym, beta1, B22_p, rho1_p = sp.symbols("H k beta_1 B_prime_22 rho_prime_1")
    j1_line = _split_kb_equation_lines(kb_registry.get_equation("PAPER_EQ_APP_A_J").latex)[0]
    j1_eq, _ = engine.parse_to_sympy(_normalize_kb_latex(j1_line))
    assert isinstance(j1_eq, sp.Equality)
    j1_derived = sp.expand(det_m2_poly.coeff_monomial(q**4).subs(rho2_p, sp.Symbol("rho_prime_2")) * k_sym**2 * H**2 * rho1_p**2)
    j1_derived = sp.expand(j1_derived.subs(rho1_p * sp.Symbol("c")**2, B22_p * (sp.Symbol("c") / beta1)**2))
    checks["app_a_j1"] = check_symbolic_equivalence(
        j1_derived, j1_eq.rhs, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
    )
    for j_idx in (2, 3, 4, 5):
        checks[f"app_a_j{j_idx}"] = EquivalenceResult(
            status="inconclusive",
            difference_latex="",
            details=f"KB record PAPER_EQ_APP_A_J for J_{j_idx} is truncated with ellipsis in source KB; cannot verify algebraically.",
        )

    return trace, checks, discrepancies


def derive_boundary_and_6x6_matrix(
    kb_registry: KnowledgeRegistry,
    engine: SymbolicEngine,
    *,
    mode: DerivationMode = "independent_audit",
    strict_kb_gates: bool = False,
) -> tuple[DerivationTrace, DerivationTrace, sp.Matrix, dict[str, EquivalenceResult], list[MatrixComparisonEntry], list[DiscrepancyRecord], list[NormalizationRecord]]:
    """Derive Eqs. (43)-(48) and the 6x6 dispersion matrix dynamically from KB Eqs. (3), (8)-(10), (19), (36).

    When `strict_kb_gates=False` (default), M1's 4-mode displacement field is
    constructed directly from verified, unblocked KB equations (`PAPER_EQ_008`,
    `PAPER_EQ_009`, `PAPER_EQ_010`) rather than `PAPER_EQ_015`/`PAPER_EQ_016`
    (which are transitively blocked by `CORR_001` via `PAPER_EQ_013`).
    When `strict_kb_gates=True`, the literal KB path through `PAPER_EQ_015`
    and `PAPER_EQ_016` is enforced without bypassing `CORR_001`.
    """
    bc_trace = DerivationTrace()
    mat_trace = DerivationTrace()
    bc_checks: dict[str, EquivalenceResult] = {}
    discrepancies: list[DiscrepancyRecord] = []

    y, z, t = sp.symbols("y z t")
    k, H, c = sp.symbols("k H c")
    unknowns = list(sp.symbols("D_11 D_12 D_21 D_22 R_21 R_22"))

    if strict_kb_gates:
        # Strict KB path: enforce PAPER_EQ_015 / PAPER_EQ_016 gates (blocked by CORR_001)
        eq15_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_015")
        eq16_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_016")
        eq16_subs = {eq.lhs: eq.rhs for eq in eq16_list if isinstance(eq, sp.Equality)}
        u2_res = engine.substitute(eq15_list[0].rhs, eq16_subs, source_equation_ids=["PAPER_EQ_015", "PAPER_EQ_016"])
        bc_trace.add_step(u2_res.step)
        u2_expr = u2_res.expr
        u3_expr = eq15_list[1].rhs
        blk_m1_disp: list[str] = []
    else:
        # Unblocked alternative path: superpose verified Eq. (8) over roots s_1, s_2
        # with amplitude ratios from verified Eqs. (9) and (10) (avoids CORR_001 in Eq. 13).
        eq8_list, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_008")
        u2_template = eq8_list[0].rhs
        u3_template = eq8_list[1].rhs
        A1, A2, D1, D2, s = sp.symbols("A_1 A_2 D_1 D_2 s")
        s1, s2 = sp.symbols("s_1 s_2")
        D11, D12, D21, D22 = sp.symbols("D_11 D_12 D_21 D_22")
        g1, g2, g3, g4 = sp.symbols("gamma_1 gamma_2 gamma_3 gamma_4")

        u2_mode1 = engine.substitute(
            u2_template,
            {s: s1, A1: g1 * D11, A2: g3 * D21},
            source_equation_ids=["PAPER_EQ_008", "PAPER_EQ_009", "PAPER_EQ_010"],
        )
        u2_mode2 = engine.substitute(
            u2_template,
            {s: s2, A1: g2 * D12, A2: g4 * D22},
            source_equation_ids=["PAPER_EQ_008", "PAPER_EQ_009", "PAPER_EQ_010"],
        )
        u3_mode1 = engine.substitute(
            u3_template,
            {s: s1, D1: D11, D2: D21},
            source_equation_ids=["PAPER_EQ_008"],
        )
        u3_mode2 = engine.substitute(
            u3_template,
            {s: s2, D1: D12, D2: D22},
            source_equation_ids=["PAPER_EQ_008"],
        )
        bc_trace.add_step(u2_mode1.step)
        bc_trace.add_step(u2_mode2.step)
        bc_trace.add_step(u3_mode1.step)
        bc_trace.add_step(u3_mode2.step)
        u2_expr = sp.expand(u2_mode1.expr + u2_mode2.expr)
        u3_expr = sp.expand(u3_mode1.expr + u3_mode2.expr)
        blk_m1_disp = []

    eq36_list, blk_36 = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_036", allow_blocked_for_audit=True)
    v2_expr, v3_expr = eq36_list[0].rhs, eq36_list[1].rhs

    spec = require_derivation_spec(kb_registry)

    # Load M1 (Eq. 3) and M2 (Eq. 19) constitutive stresses + grading laws (Eq. 5, Eq. 20) from KB
    eq3_rhs, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_003", rhs_only=True)
    eq19_rhs, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_019", rhs_only=True)
    m1_grad, _ = _instantiate_grading_subs(engine, kb_registry, "PAPER_EQ_005", [("2", "2"), ("2", "3"), ("3", "3")], "B", "B")
    m2_grad, _ = _instantiate_grading_subs(engine, kb_registry, "PAPER_EQ_020", [("2", "3"), ("2", "4"), ("3", "3"), ("3", "4"), ("4", "4")], "C", "C")

    # Stage 5A: Interpret M1 and M2 boundary strain-displacement conventions from declarative KB spec
    m1_strain_subs = build_strain_substitutions(
        engine, spec.strain_conventions["m1_boundary"], {"u_2": u2_expr, "u_3": u3_expr}, bc_trace
    )
    m2_strain_subs = build_strain_substitutions(
        engine, spec.strain_conventions["m2_boundary"], {"v_2": v2_expr, "v_3": v3_expr}, bc_trace
    )

    res_tau33 = engine.substitute(eq3_rhs[2], {**m1_strain_subs, **m1_grad}, source_equation_ids=["PAPER_EQ_003", "PAPER_EQ_005"])
    res_tau23 = engine.substitute(eq3_rhs[3], {**m1_strain_subs, **m1_grad}, source_equation_ids=["PAPER_EQ_003", "PAPER_EQ_005"])
    res_sig33 = engine.substitute(eq19_rhs[2], {**m2_strain_subs, **m2_grad}, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    res_sig23 = engine.substitute(eq19_rhs[3], {**m2_strain_subs, **m2_grad}, source_equation_ids=["PAPER_EQ_019", "PAPER_EQ_020"])
    bc_trace.add_step(res_tau33.step)
    bc_trace.add_step(res_tau23.step)
    bc_trace.add_step(res_sig33.step)
    bc_trace.add_step(res_sig23.step)

    field_exprs = {
        "tau_33": res_tau33.expr,
        "tau_23": res_tau23.expr,
        "sigma_33": res_sig33.expr,
        "sigma_23": res_sig23.expr,
        "u_2": u2_expr,
        "u_3": u3_expr,
        "v_2": v2_expr,
        "v_3": v3_expr,
    }

    # Stage 5C & 5D: Evaluate and normalize boundary/interface conditions from declarative KB spec
    rows: list[sp.Basic] = []
    normalizations: list[NormalizationRecord] = []
    bc_targets: list[tuple[str, sp.Basic, str, bool, str | None]] = []

    target_meta: dict[str, tuple[str, str | None]] = (
        {
            "PAPER_EQ_043": ("eq43", None),
            "PAPER_EQ_044": ("eq44", None),
            "PAPER_EQ_045": ("eq45_paper_faithful", "CORR_005"),
            "PAPER_EQ_046": ("eq46_paper_faithful", "CORR_006"),
            "PAPER_EQ_047": ("eq47", None),
            "PAPER_EQ_048": ("eq48", None),
        }
        if mode == "paper_faithful"
        else {
            "PAPER_EQ_043": ("eq43", None),
            "PAPER_EQ_044": ("eq44", None),
            "PAPER_EQ_045": ("eq45_vs_printed_corr005", "CORR_005"),
            "PAPER_EQ_046": ("eq46_vs_source_corr006", "CORR_006"),
            "PAPER_EQ_047": ("eq47", None),
            "PAPER_EQ_048": ("eq48", None),
        }
    )

    for bc_spec in sorted(spec.boundary_interface_conditions, key=lambda b: b.row_index):
        raw_cond = evaluate_boundary_condition(engine, bc_spec, field_exprs, mode, bc_trace)
        norm_cond, norm_rec = normalize_condition_equation(kb_registry, engine, bc_spec, raw_cond, bc_trace)
        rows.append(norm_cond)
        normalizations.append(norm_rec)
        check_name, corr_id = target_meta.get(bc_spec.target_equation_id, (bc_spec.id.lower(), None))
        bc_targets.append((check_name, norm_cond, bc_spec.target_equation_id, False, corr_id))

    for name, derived, eq_id, use_comp, corr_id in bc_targets:
        kb_eqs, blk = load_kb_equation_system(engine, kb_registry, eq_id, use_computational=use_comp, allow_blocked_for_audit=True)
        ref = _to_residual(engine, kb_eqs[0], eq_id, allow_blocked=True)
        bc_checks[name] = check_symbolic_equivalence(
            derived, ref, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )
        _record_check(bc_trace, f"BC_{eq_id}", f"verify_{name}", [eq_id], derived, ref, bc_checks[name], blocking_ids=sorted(set(blk + blk_m1_disp + blk_36)))
        if mode == "independent_audit" and bc_checks[name].status != "equivalent":
            discrepancies.append(
                DiscrepancyRecord(
                    equation_id=eq_id,
                    correction_id=corr_id,
                    description=f"Independent derivation of {eq_id} differs from printed expression.",
                    verification_status=bc_checks[name].status,
                    difference_latex=bc_checks[name].difference_latex,
                )
            )
    if mode == "independent_audit" and len(rows) >= 4:
        eq46_comp_eqs, _ = load_kb_equation_system(engine, kb_registry, "PAPER_EQ_046", use_computational=True, allow_blocked_for_audit=True)
        eq46_comp_ref = _to_residual(engine, eq46_comp_eqs[0], "PAPER_EQ_046", allow_blocked=True)
        bc_checks["eq46_vs_computational_corr006"] = check_symbolic_equivalence(
            rows[3], eq46_comp_ref, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )

    derived_matrix = sp.Matrix([[sp.expand(r_eq.coeff(unk)) for unk in unknowns] for r_eq in rows])
    mat_trace.add_step(
        TransformationStep(
            step_id="MAT_001",
            operation=f"assemble_6x6_matrix_{mode}",
            input_latex=r"[D_{11}, D_{12}, D_{21}, D_{22}, R_{21}, R_{22}]^T",
            output_latex=sp.latex(derived_matrix),
            source_equation_ids=["PAPER_EQ_043", "PAPER_EQ_044", "PAPER_EQ_045", "PAPER_EQ_046", "PAPER_EQ_047", "PAPER_EQ_048"],
            verification_status="conditional",
            blocking_correction_ids=["CORR_004", "CORR_005", "CORR_006"],
        )
    )

    comparisons: list[MatrixComparisonEntry] = []
    dm = kb_registry.bundle.dispersion_matrix
    assert dm is not None
    for elem in dm.elements:
        derived_entry = derived_matrix[elem.row - 1, elem.col - 1]
        src_expr, _ = engine.parse_to_sympy(elem.source_latex or elem.latex)
        vs_src = check_symbolic_equivalence(
            derived_entry, src_expr, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
        )
        vs_comp = None
        if elem.computational_latex:
            comp_expr, _ = engine.parse_to_sympy(elem.computational_latex)
            vs_comp = check_symbolic_equivalence(
                derived_entry, comp_expr, positive_symbols=_DOMAIN_POSITIVE, nonzero_symbols=_DOMAIN_NONZERO
            )
        comparisons.append(
            MatrixComparisonEntry(
                row=elem.row,
                col=elem.col,
                symbol=elem.symbol,
                verification_status=elem.verification_status,
                vs_source=vs_src,
                vs_computational=vs_comp,
            )
        )

    return bc_trace, mat_trace, derived_matrix, bc_checks, comparisons, discrepancies, normalizations


def derive_eq49_determinant_and_classical_limit(
    derived_matrix: sp.Matrix,
    mode: DerivationMode,
    mat_trace: DerivationTrace,
) -> tuple[sp.Basic, sp.Equality, ClassicalLimitResult]:
    """Compute det(derived_matrix) = 0 for PAPER_EQ_049 and verify classical isotropic limit."""
    det_raw = derived_matrix.det(method="berkowitz")
    eq49_cond = sp.Eq(det_raw, 0)
    mat_trace.add_step(
        TransformationStep(
            step_id="EQ49_001",
            operation=f"compute_determinant_eq49_{mode}",
            input_latex=r"\Delta_{6\times 6}",
            output_latex=r"\det(\Delta_{6\times 6}) = 0",
            source_equation_ids=[
                "PAPER_EQ_043",
                "PAPER_EQ_044",
                "PAPER_EQ_045",
                "PAPER_EQ_046",
                "PAPER_EQ_047",
                "PAPER_EQ_048",
                "PAPER_EQ_049",
            ],
            assumptions_used=["ASM_011", "ASM_012"],
            verification_status="conditional",
            blocking_correction_ids=["CORR_004", "CORR_005", "CORR_006"],
        )
    )

    # Classical isotropic half-space reduction directly from `derived_matrix`
    H, B22p, B23p, B33p = sp.symbols("H B_prime_22 B_prime_23 B_prime_33")
    C23p, C24p, C33p, C34p, C44p = sp.symbols("C_prime_23 C_prime_24 C_prime_33 C_prime_34 C_prime_44")
    q1, q2, s1, s2 = sp.symbols("q_1 q_2 s_1 s_2")
    g1, g2, g3, g4, e3, e4 = sp.symbols("gamma_1 gamma_2 gamma_3 gamma_4 eta_3 eta_4")
    mu = sp.Symbol("mu", positive=True)
    C33_sym, C23_sym = sp.symbols("C33_sym C23_sym")

    classical_assumptions = [
        "H = 0",
        "C'_24 = 0, C'_34 = 0",
        "C'_44 = mu > 0",
        "C'_33 = mu*(1 - q_2^2)/(1 - q_1^2), C'_23 = C'_33 - 2*mu",
        "eta_3 = -i/q_1, eta_4 = -i*q_2",
        "q_1 > 0, q_2 > 0, q_1 != 0, 1 - q_1^2 != 0, mu != 0",
    ]

    e3_iso = -sp.I / q1
    e4_iso = -sp.I * q2
    m6_iso_sym = derived_matrix.subs(
        {
            H: 0,
            C24p: 0,
            C34p: 0,
            C33p: C33_sym,
            C23p: C23_sym,
            C44p: mu,
            e3: e3_iso,
            e4: e4_iso,
        }
    )

    m6_elim = m6_iso_sym.copy()
    m6_elim.row_op(2, lambda v, j: v - (B22p - B23p) * m6_iso_sym[0, j])
    m6_elim.row_op(3, lambda v, j: v - m6_iso_sym[1, j])
    row_perm = [0, 1, 4, 5, 2, 3]
    inversions = sum(1 for i in range(len(row_perm)) for j in range(i + 1, len(row_perm)) if row_perm[i] > row_perm[j])
    perm_sign = (-1) ** inversions
    m6_block = m6_elim[row_perm, :]

    zero_block = m6_block[4:6, 0:4].applyfunc(sp.expand)
    block_triangular_verified = all(entry == 0 for entry in zero_block)

    m1_4x4 = m6_block[0:4, 0:4]
    m2_2x2 = m6_block[4:6, 4:6]
    num_subs = {
        B22p: 5,
        B23p: 2,
        B33p: 4,
        s1: sp.Rational(1, 2),
        s2: sp.Rational(1, 3),
        g1: 2,
        g2: 3,
        g3: 5,
        g4: 7,
        q1: sp.Rational(3, 5),
        q2: sp.Rational(4, 5),
        mu: 3,
        C33_sym: sp.Rational(27, 16),
        C23_sym: sp.Rational(-69, 16),
    }
    num_full_det = sp.expand(m6_iso_sym.subs(num_subs).det(method="berkowitz"))
    num_prod_det = sp.expand((perm_sign * m1_4x4.det(method="berkowitz") * m2_2x2.det(method="berkowitz")).subs(num_subs))
    numeric_full_det_matches_product = num_full_det == num_prod_det

    c33_iso = mu * (1 - q2**2) / (1 - q1**2)
    c23_iso = c33_iso - 2 * mu
    m2_2x2_iso = m2_2x2.subs({C33_sym: c33_iso, C23_sym: c23_iso})
    det_m2_2x2 = sp.cancel(m2_2x2_iso.det(method="berkowitz"))
    rayleigh_from_derived = sp.cancel(det_m2_2x2 * q1 / (sp.I * mu**2))
    classical_rayleigh_rhs = (1 + q2**2) ** 2 - 4 * q1 * q2
    rayleigh_check = check_symbolic_equivalence(
        rayleigh_from_derived,
        classical_rayleigh_rhs,
        positive_symbols=("q_1", "q_2", "mu"),
        nonzero_symbols=("q_1", "mu"),
    )

    if not block_triangular_verified or not numeric_full_det_matches_product:
        cl_status: Literal["equivalent", "not_equivalent", "inconclusive"] = "inconclusive"
    else:
        cl_status = rayleigh_check.status  # type: ignore[assignment]

    cl_result = ClassicalLimitResult(
        status=cl_status,
        assumptions=classical_assumptions,
        block_triangular_verified=block_triangular_verified,
        numeric_full_det_matches_product=numeric_full_det_matches_product,
        rayleigh_check=rayleigh_check,
        details=f"Classical limit from derived_matrix ({mode}): block_triangular={block_triangular_verified}, rayleigh={rayleigh_check.status}.",
    )
    mat_trace.add_step(
        TransformationStep(
            step_id="CL_001",
            operation=f"verify_classical_limit_{mode}",
            input_latex=r"\det(\Delta_{6\times 6})|_{H=0,\;\text{iso}}",
            output_latex=sp.latex(rayleigh_from_derived),
            source_equation_ids=["PAPER_EQ_049", "PAPER_EQ_053"],
            assumptions_used=["ASM_016"],
            verification_status=cl_status,
            blocking_correction_ids=["CORR_005", "CORR_006"] if mode == "paper_faithful" else [],
        )
    )
    return det_raw, eq49_cond, cl_result


def run_full_derivation_to_eq49(
    kb_registry: KnowledgeRegistry,
    *,
    mode: DerivationMode = "independent_audit",
    strict_kb_gates: bool = False,
) -> FullDerivationResult:
    """Execute the Stage 2 KB-driven symbolic derivation in a single explicit mode."""
    selected = [
        "PAPER_EQ_001",
        "PAPER_EQ_002",
        "PAPER_EQ_005",
        "PAPER_EQ_019",
        "PAPER_EQ_020",
        "PAPER_EQ_037",
        "PAPER_EQ_038",
    ]
    closure, missing_intermediates, blockers = build_derivation_dependency_map(
        kb_registry, selected_inputs=selected, target_eq="PAPER_EQ_049"
    )
    engine = SymbolicEngine(kb_registry)

    m1_trace, m1_checks, m1_disc = derive_m1_chain(kb_registry, engine, mode=mode)
    m2_trace, m2_checks, m2_disc = derive_m2_chain(kb_registry, engine, mode=mode)
    try:
        bc_trace, mat_trace, derived_matrix, bc_checks, comparisons, bc_disc, normalizations = derive_boundary_and_6x6_matrix(
            kb_registry, engine, mode=mode, strict_kb_gates=strict_kb_gates
        )
    except BlockedDerivationError as exc:
        return FullDerivationResult(
            mode=mode,
            dependency_closure=closure,
            selected_inputs=selected,
            missing_intermediate_inputs=missing_intermediates,
            blocking_corrections=exc.blockers or blockers,
            m1_trace=m1_trace,
            m2_trace=m2_trace,
            bc_trace=DerivationTrace(),
            matrix_trace=DerivationTrace(),
            derived_matrix=None,
            matrix_comparisons=[],
            status="blocked",
            blocked_reason=str(exc),
            m1_checks=m1_checks,
            m2_checks=m2_checks,
            bc_checks={},
            normalizations=[],
            discrepancies=m1_disc + m2_disc,
        )

    det_raw, eq49_cond, cl_result = derive_eq49_determinant_and_classical_limit(derived_matrix, mode, mat_trace)

    return FullDerivationResult(
        mode=mode,
        dependency_closure=closure,
        selected_inputs=selected,
        missing_intermediate_inputs=missing_intermediates,
        blocking_corrections=blockers,
        m1_trace=m1_trace,
        m2_trace=m2_trace,
        bc_trace=bc_trace,
        matrix_trace=mat_trace,
        derived_matrix=derived_matrix,
        matrix_comparisons=comparisons,
        status="completed",
        blocked_reason=None,
        derived_determinant=det_raw,
        eq49_condition=eq49_cond,
        classical_limit=cl_result,
        m1_checks=m1_checks,
        m2_checks=m2_checks,
        bc_checks=bc_checks,
        normalizations=normalizations,
        discrepancies=m1_disc + m2_disc + bc_disc,
    )


def run_dual_mode_derivation_to_eq49(kb_registry: KnowledgeRegistry) -> DualModeDerivationResult:
    """Run both `paper_faithful` and `independent_audit` with strictly separate traces and outputs."""
    return DualModeDerivationResult(
        paper_faithful=run_full_derivation_to_eq49(kb_registry, mode="paper_faithful"),
        independent_audit=run_full_derivation_to_eq49(kb_registry, mode="independent_audit"),
    )
