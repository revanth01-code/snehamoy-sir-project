"""Regression tests for the complete symbolic derivation from selected inputs to Eq. (49)."""

from __future__ import annotations

from pathlib import Path
import shutil

from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry
from app.mathematics.derivation_pipeline import (
    run_dual_mode_derivation_to_eq49,
    run_full_derivation_to_eq49,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _get_registry() -> KnowledgeRegistry:
    bundle = load_knowledge_base(
        REPO_ROOT / "knowledge_base",
        REPO_ROOT / "research" / "extraction" / "correction_registry.md",
    )
    return KnowledgeRegistry(bundle)


def test_full_derivation_to_eq49_and_matrix_comparison() -> None:
    reg = _get_registry()
    res = run_full_derivation_to_eq49(reg)

    # P0: Dependency closure & blocking corrections
    assert "PAPER_EQ_049" in res.dependency_closure
    assert "PAPER_EQ_003" in res.missing_intermediate_inputs
    assert "PAPER_EQ_039" in res.missing_intermediate_inputs
    blocker_ids = {b.correction_id for b in res.blocking_corrections if b.correction_id}
    assert {"CORR_001", "CORR_002", "CORR_003", "CORR_004", "CORR_005", "CORR_006", "CORR_012", "CORR_013"}.issubset(
        blocker_ids
    )

    # P2: M1 verification (including full PDEs, Eq. 13 CORR_001, Eq. 14 degree, Eq. 17 all 4 gammas, App. A F1-F5 CORR_009)
    for key in (
        "eq6_spatial",
        "eq7_spatial",
        "eq6_full",
        "eq7_full",
        "eq9",
        "eq10",
        "eq11",
        "eq12",
        "eq13_first_ratio",
        "eq14_quartic_degree",
        "eq17_gamma1",
        "eq17_gamma2",
        "eq17_gamma3",
        "eq17_gamma4",
    ):
        assert res.m1_checks[key].status == "equivalent", f"M1 check {key} failed: {res.m1_checks[key]}"
    assert res.m1_checks["eq13_second_ratio_vs_source"].status == "not_equivalent"
    assert res.m1_checks["app_a_f1"].status == "not_equivalent"

    # P3: M2 verification (including CORR_012, Eq. 28, Eq. 29, Eq. 32 all 4 etas, App. A J1-J5)
    for key in (
        "eq21_spatial",
        "eq22_spatial",
        "eq22_full",
        "eq24",
        "eq25",
        "eq28_first_ratio",
        "eq29_quartic_degree",
        "eq32_eta1",
        "eq32_eta2",
        "eq32_eta3",
        "eq32_eta4",
    ):
        assert res.m2_checks[key].status == "equivalent", f"M2 check {key} failed: {res.m2_checks[key]}"
    assert res.m2_checks["eq26_vs_printed_corr012"].status != "equivalent"
    assert res.m2_checks["eq26_vs_printed_corr012"].difference_latex != "0"
    assert res.m2_checks["eq27_vs_printed_corr012"].status != "equivalent"
    assert res.m2_checks["eq27_vs_printed_corr012"].difference_latex != "0"
    assert res.m2_checks["eq28_second_ratio_vs_source"].status == "not_equivalent"
    for j_key in ("app_a_j2", "app_a_j3", "app_a_j4", "app_a_j5"):
        assert res.m2_checks[j_key].status == "inconclusive"

    # P4: Boundary & interface verification (compare vs actual KB source + computational separately)
    for key in ("eq43", "eq44", "eq46_vs_computational_corr006", "eq47", "eq48"):
        assert res.bc_checks[key].status == "equivalent", f"BC check {key} failed: {res.bc_checks[key]}"
    assert res.bc_checks["eq45_vs_printed_corr005"].status == "not_equivalent"
    assert res.bc_checks["eq46_vs_source_corr006"].status == "not_equivalent"

    # P5: 6x6 Matrix comparison against all 36 Appendix A elements
    assert len(res.matrix_comparisons) == 36
    for comp in res.matrix_comparisons:
        if comp.verification_status == "verified":
            assert comp.vs_source.status == "equivalent", (
                f"Verified element {comp.symbol} mismatch: {comp.vs_source.residual}"
            )
        elif comp.symbol in ("Delta_23", "Delta_24", "Delta_43", "Delta_44"):
            assert comp.vs_source.status == "not_equivalent"
            assert comp.vs_source.difference_latex != "0"
            assert comp.vs_computational is not None
            assert comp.vs_computational.status == "equivalent"
        elif comp.symbol in ("Delta_35", "Delta_36"):
            assert comp.vs_source.status == "not_equivalent"


def test_temporary_kb_modification_changes_derived_equations_and_matrix(tmp_path: Path) -> None:
    """Prove derivation outputs respond dynamically to KB edits without touching real KB."""
    temp_kb = tmp_path / "knowledge_base"
    temp_corr = tmp_path / "correction_registry.md"
    shutil.copytree(REPO_ROOT / "knowledge_base", temp_kb)
    shutil.copy2(REPO_ROOT / "research" / "extraction" / "correction_registry.md", temp_corr)

    # Modify M1 constitutive shear relation in temp KB: (B_{22} - B_{23}) -> (2 B_{22} - B_{23})
    const_m1_path = temp_kb / "equations" / "constitutive_m1.yaml"
    original_text = const_m1_path.read_text(encoding="utf-8")
    modified_text = original_text.replace(
        "(1 - \\epsilon_1^2 \\nabla^2)\\tau_{23} = (B_{22} - B_{23})e_{23}",
        "(1 - \\epsilon_1^2 \\nabla^2)\\tau_{23} = (2 B_{22} - B_{23})e_{23}",
    )
    assert modified_text != original_text
    const_m1_path.write_text(modified_text, encoding="utf-8")

    baseline_res = run_full_derivation_to_eq49(_get_registry())
    modified_bundle = load_knowledge_base(temp_kb, temp_corr)
    modified_res = run_full_derivation_to_eq49(KnowledgeRegistry(modified_bundle))

    # M1 Eq. (6) spatial operator and Matrix Row 3 (shear traction continuity) must change
    assert baseline_res.m1_checks["eq6_spatial"].status == "equivalent"
    assert modified_res.m1_checks["eq6_spatial"].status != "equivalent"
    assert baseline_res.derived_matrix[2, 0] != modified_res.derived_matrix[2, 0]

    # Real KB must remain completely untouched
    assert (REPO_ROOT / "knowledge_base" / "equations" / "constitutive_m1.yaml").read_text(
        encoding="utf-8"
    ) == original_text


def test_dual_mode_separation_paper_faithful_vs_independent_audit() -> None:
    """Prove paper_faithful and independent_audit maintain separate traces and handle discrepancies."""
    dual = run_dual_mode_derivation_to_eq49(_get_registry())
    pf = dual.paper_faithful
    ia = dual.independent_audit

    assert pf.mode == "paper_faithful"
    assert ia.mode == "independent_audit"
    assert pf.m2_trace is not ia.m2_trace
    assert pf.bc_trace is not ia.bc_trace

    # Mode A (paper_faithful) reproduces printed Eq. (21) inertia sign, Eq. (45) factor 2, and Eq. (46)
    assert pf.m2_checks["eq21_full_paper_faithful"].status == "equivalent"
    assert pf.bc_checks["eq45_paper_faithful"].status == "equivalent"
    assert pf.bc_checks["eq46_paper_faithful"].status == "equivalent"
    assert pf.discrepancies == []

    # Mode B (independent_audit) flags CORR_001, CORR_005, CORR_006, CORR_009, CORR_012, CORR_013
    disc_corrs = {d.correction_id for d in ia.discrepancies if d.correction_id}
    assert {"CORR_001", "CORR_005", "CORR_006", "CORR_009", "CORR_012", "CORR_013"}.issubset(disc_corrs)
    assert pf.derived_matrix is not None and ia.derived_matrix is not None
    assert pf.derived_matrix[2, 4] != ia.derived_matrix[2, 4]
    assert pf.derived_matrix[3, 4] != ia.derived_matrix[3, 4]
    # M1 Eqs. (6)-(12), (17) are verified in KB and mathematically identical in both modes
    assert set(pf.m1_checks.keys()) == set(ia.m1_checks.keys())
    for k in (
        "eq6_spatial",
        "eq7_spatial",
        "eq6_full",
        "eq7_full",
        "eq9",
        "eq10",
        "eq11",
        "eq12",
        "eq17_gamma1",
        "eq17_gamma2",
        "eq17_gamma3",
        "eq17_gamma4",
    ):
        assert pf.m1_checks[k].status == ia.m1_checks[k].status == "equivalent"


def test_strict_kb_gate_preserves_corr_001_block() -> None:
    """Prove strict KB gate mode does not bypass CORR_001 and returns an explicit blocked result."""
    reg = _get_registry()
    blocked_res = run_full_derivation_to_eq49(reg, strict_kb_gates=True)

    assert blocked_res.status == "blocked"
    assert blocked_res.blocked_reason is not None
    assert "CORR_001" in blocked_res.blocked_reason
    assert blocked_res.derived_matrix is None
    assert blocked_res.matrix_comparisons == []
    blocker_ids = {b.correction_id for b in blocked_res.blocking_corrections if b.correction_id}
    assert "CORR_001" in blocker_ids


def test_unblocked_m1_displacement_provenance_avoids_eq15_eq16() -> None:
    """Prove unblocked derivation constructs M1 4-mode displacement from verified Eqs. (8)-(10)."""
    reg = _get_registry()
    res = run_full_derivation_to_eq49(reg, strict_kb_gates=False)

    assert res.status == "completed"
    assert res.blocked_reason is None
    assert res.derived_matrix is not None

    m1_disp_steps = [s for s in res.bc_trace.steps if s.operation == "substitute"]
    # First 4 substitute steps are the M1 4-mode superposition from PAPER_EQ_008..010
    assert len(m1_disp_steps) >= 4
    m1_sources = {eid for step in m1_disp_steps[:4] for eid in step.source_equation_ids}
    assert {"PAPER_EQ_008", "PAPER_EQ_009", "PAPER_EQ_010"}.issubset(m1_sources)
    assert "PAPER_EQ_015" not in m1_sources
    assert "PAPER_EQ_016" not in m1_sources


def test_equivalence_checks_handle_assumptions_log_exp_and_inconclusive() -> None:
    """Prove equivalence checks handle polynomials, rational denominator restrictions, log/exp, and inconclusive cases."""
    import sympy as sp
    from app.verification.symbolic_checks import check_symbolic_equivalence

    a, b, c = sp.symbols("a b c")
    # Polynomial equivalence and non-equivalence
    assert check_symbolic_equivalence((a + b) ** 2, a**2 + 2 * a * b + b**2).status == "equivalent"
    assert check_symbolic_equivalence(a + b, a + 2 * b).status == "not_equivalent"

    # Rational equivalence with denominator restrictions and domain preservation
    x, y = sp.symbols("x y")
    b_uncancelled = sp.Mul(x + 1, sp.Pow(x * (x + 1), -1, evaluate=False), evaluate=False)
    assert check_symbolic_equivalence(1 / x, b_uncancelled).status == "inconclusive"
    assert check_symbolic_equivalence(1 / x, b_uncancelled, nonzero_symbols=("x",)).status == "inconclusive"
    a_shared_syms = 1 / (x * (y + 1))
    b_shared_syms = sp.Mul(x + 1, sp.Pow(x * (x + 1) * (y + 1), -1, evaluate=False), evaluate=False)
    assert check_symbolic_equivalence(a_shared_syms, b_shared_syms).status == "inconclusive"
    assert check_symbolic_equivalence((a**2 - b**2) / (a - b), a + b).status == "inconclusive"
    assert check_symbolic_equivalence((c * (a + b)) / (c * (a + 1)), (a + b) / (a + 1), nonzero_symbols=("c",)).status == "equivalent"
    assert check_symbolic_equivalence((a + 1) / c, a / c, nonzero_symbols=("c",)).status == "not_equivalent"

    # Without positivity assumptions, log(a*b) vs log(a) + log(b) and sqrt(a^2) vs a are inconclusive
    assert check_symbolic_equivalence(sp.log(a * b), sp.log(a) + sp.log(b)).status == "inconclusive"
    assert check_symbolic_equivalence(sp.sqrt(a**2), a).status == "inconclusive"

    # With explicit positive_symbols, log/exp and radical identities resolve to equivalent
    assert check_symbolic_equivalence(sp.log(a * b), sp.log(a) + sp.log(b), positive_symbols=("a", "b")).status == "equivalent"
    assert check_symbolic_equivalence(sp.sqrt(a**2), a, positive_symbols=("a",)).status == "equivalent"
    assert check_symbolic_equivalence(sp.exp(a + b), sp.exp(a) * sp.exp(b)).status == "equivalent"
    assert check_symbolic_equivalence(sp.oo, sp.oo).status == "inconclusive"


def _copy_kb_to_tmp(tmp_path: Path) -> tuple[Path, Path]:
    temp_kb = tmp_path / "knowledge_base"
    temp_corr = tmp_path / "correction_registry.md"
    shutil.copytree(REPO_ROOT / "knowledge_base", temp_kb)
    shutil.copy2(REPO_ROOT / "research" / "extraction" / "correction_registry.md", temp_corr)
    return temp_kb, temp_corr


def test_stage4_generic_kb_changes_propagate_to_equations_and_matrix(tmp_path: Path) -> None:
    """Prove controlled KB changes to coefficients, grading, constitutive laws, and trial solutions propagate."""
    baseline = run_full_derivation_to_eq49(_get_registry())
    assert baseline.derived_matrix is not None

    # 1. Constitutive coefficient change (M2 C_{33} -> 2 C_{33})
    kb1, corr1 = _copy_kb_to_tmp(tmp_path / "coeff")
    m2_path = kb1 / "equations" / "constitutive_m2.yaml"
    m2_txt = m2_path.read_text(encoding="utf-8")
    m2_mod = m2_txt.replace("C_{33}e_{33}", "2 C_{33}e_{33}")
    assert m2_mod != m2_txt
    m2_path.write_text(m2_mod, encoding="utf-8")
    res_coeff = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb1, corr1)))
    assert res_coeff.derived_matrix is not None
    assert res_coeff.m2_checks["eq22_spatial"].status != "equivalent"
    assert res_coeff.derived_matrix[3, 4] != baseline.derived_matrix[3, 4]

    # 2. Grading parameter change (M1 e^{az} -> e^{2az} in PAPER_EQ_005; M2 b^z -> b^{2z} in PAPER_EQ_020)
    kb2, corr2 = _copy_kb_to_tmp(tmp_path / "grading")
    m1_path2 = kb2 / "equations" / "constitutive_m1.yaml"
    m1_txt2 = m1_path2.read_text(encoding="utf-8")
    m1_path2.write_text(m1_txt2.replace("e^{az}", "e^{2az}"), encoding="utf-8")
    m2_path2 = kb2 / "equations" / "constitutive_m2.yaml"
    m2_txt2 = m2_path2.read_text(encoding="utf-8")
    m2_path2.write_text(m2_txt2.replace("b^z", "b^{2z}"), encoding="utf-8")
    res_grad = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb2, corr2)))
    assert res_grad.m1_checks["eq6_spatial"].status != "equivalent"
    assert res_grad.m2_checks["eq21_spatial"].status != "equivalent"
    assert res_grad.m1_checks["eq9"].status != "equivalent"
    assert res_grad.m2_checks["eq24"].status != "equivalent"

    # 3. Constitutive relation change (M2 sigma_23 adds + C_{22}e_{22})
    kb3, corr3 = _copy_kb_to_tmp(tmp_path / "relation")
    m2_path3 = kb3 / "equations" / "constitutive_m2.yaml"
    m2_txt3 = m2_path3.read_text(encoding="utf-8")
    m2_path3.write_text(
        m2_txt3.replace("C_{24}e_{22} + C_{34}e_{33}", "(C_{24} + C_{22})e_{22} + C_{34}e_{33}"),
        encoding="utf-8",
    )
    res_rel = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb3, corr3)))
    assert res_rel.derived_matrix is not None
    assert res_rel.m2_checks["eq21_spatial"].status != "equivalent"
    assert res_rel.derived_matrix[2, 4] != baseline.derived_matrix[2, 4]

    # 4. Trial-solution parameter change (M1 Eq. 8 A_1 -> 2 A_1; M2 Eq. 36 eta_3 -> 2 eta_3)
    kb4, corr4 = _copy_kb_to_tmp(tmp_path / "trial")
    char_path = kb4 / "equations" / "characteristic_equations.yaml"
    char_txt = char_path.read_text(encoding="utf-8")
    char_mod = char_txt.replace("A_1 e^{ksz}", "2 A_1 e^{ksz}").replace(
        "\\eta_3 R_{21} e^{-k q_1 z}", "2 \\eta_3 R_{21} e^{-k q_1 z}"
    )
    assert char_mod != char_txt
    char_path.write_text(char_mod, encoding="utf-8")
    res_trial = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb4, corr4)))
    assert res_trial.derived_matrix is not None
    assert res_trial.m1_checks["eq9"].status != "equivalent"
    assert res_trial.derived_matrix[4, 4] != baseline.derived_matrix[4, 4]


def test_stage4_invalid_missing_ambiguous_unsupported_inputs_fail_safely() -> None:
    """Prove invalid, missing, ambiguous, and unsupported inputs fail safely with clear diagnostics."""
    import pytest
    from app.input_pipeline.expression_parser import ExpressionParseError
    from app.mathematics.derivation_pipeline import load_kb_equation_system
    from app.mathematics.symbol_identity import SymbolIdentityError
    from app.mathematics.symbolic_engine import SymbolicEngine, SymbolicOperationError

    reg = _get_registry()
    engine = SymbolicEngine(reg)

    # Missing KB equation ID
    with pytest.raises(KeyError, match="PAPER_EQ_999"):
        load_kb_equation_system(engine, reg, "PAPER_EQ_999")
    with pytest.raises(SymbolicOperationError, match="PAPER_EQ_999"):
        engine.assert_equations_unblocked(["PAPER_EQ_999"])

    # Invalid / unsupported LaTeX
    for bad_expr in ("\\frac{a}{b", "\\int a dz", "eval('1+1')"):
        with pytest.raises(ExpressionParseError):
            engine.parse_to_sympy(bad_expr)

    # Unknown / undeclared symbol
    with pytest.raises(SymbolIdentityError, match="Unknown"):
        engine.parse_to_sympy("Q_{xyz} + 1")

    # Ambiguous symbol (undeclared context for multi-layer symbol)
    with pytest.raises(SymbolIdentityError, match="Ambiguous"):
        engine.parse_to_sympy("v = 0")


def test_stage5_declarative_spec_mutations_and_provenance(tmp_path: Path) -> None:
    """Prove Stage 5A-5D declarative specs drive derivations, normalization safety, and provenance."""
    baseline = run_full_derivation_to_eq49(_get_registry())
    assert baseline.derived_matrix is not None
    assert len(baseline.normalizations) == 6
    assert all(n.status == "normalized" for n in baseline.normalizations)

    # Provenance identifies declarative spec interpreters & source equations
    m1_ops = {s.operation for s in baseline.m1_trace.steps}
    m2_ops = {s.operation for s in baseline.m2_trace.steps}
    bc_ops = {s.operation for s in baseline.bc_trace.steps}
    assert "interpret_strain_spec:m1_pde" in m1_ops
    assert "interpret_inertia_spec:m1_y:independent_audit" in m1_ops
    assert "interpret_strain_spec:m2_pde" in m2_ops
    assert "interpret_inertia_spec:m2_y:independent_audit" in m2_ops
    assert "interpret_strain_spec:m1_boundary" in bc_ops
    assert "interpret_boundary_condition:BC_ROW_1:independent_audit" in bc_ops
    assert "normalize_condition:BC_ROW_1" in bc_ops

    # 1. Strain definition mutation in derivation_spec.yaml (m2_pde e_33 -> 2 * dv_3/dz)
    kb1, corr1 = _copy_kb_to_tmp(tmp_path / "strain_spec")
    spec1 = kb1 / "specifications" / "derivation_spec.yaml"
    spec1_txt = spec1.read_text(encoding="utf-8")
    spec1.write_text(
        spec1_txt.replace('e_33: "\\\\frac{\\\\partial v_3}{\\\\partial z}"', 'e_33: "2 \\\\frac{\\\\partial v_3}{\\\\partial z}"'),
        encoding="utf-8",
    )
    res_strain = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb1, corr1)))
    assert res_strain.m2_checks["eq22_spatial"].status != "equivalent"

    # 2. Nonlocal inertia operator mutation in derivation_spec.yaml (m2_y factor: 1 -> 2)
    kb2, corr2 = _copy_kb_to_tmp(tmp_path / "inertia_spec")
    spec2 = kb2 / "specifications" / "derivation_spec.yaml"
    spec2_txt = spec2.read_text(encoding="utf-8")
    spec2.write_text(
        spec2_txt.replace('id: "m2_y"\n    layer: "M2"\n    direction: "y"\n    density_symbol: "rho_prime_2"\n    nonlocal_param_symbol: "epsilon_2"\n    displacement_symbol: "v_2"\n    coordinates: ["t", "y", "z"]\n    time_coordinate: "t"\n    laplacian_coordinates: ["y", "z"]\n    factor: 1',
                          'id: "m2_y"\n    layer: "M2"\n    direction: "y"\n    density_symbol: "rho_prime_2"\n    nonlocal_param_symbol: "epsilon_2"\n    displacement_symbol: "v_2"\n    coordinates: ["t", "y", "z"]\n    time_coordinate: "t"\n    laplacian_coordinates: ["y", "z"]\n    factor: 2'),
        encoding="utf-8",
    )
    res_inertia = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb2, corr2)))
    assert res_inertia.m2_checks["eq24"].status != "equivalent"

    # 3. Boundary/interface specification mutation (BC_ROW_3 independent_audit -> \tau_{23} - 3 \sigma_{23})
    kb3, corr3 = _copy_kb_to_tmp(tmp_path / "bc_spec")
    spec3 = kb3 / "specifications" / "derivation_spec.yaml"
    spec3_txt = spec3.read_text(encoding="utf-8")
    spec3.write_text(
        spec3_txt.replace('independent_audit: "\\\\tau_{23} - \\\\sigma_{23}"', 'independent_audit: "\\\\tau_{23} - 3 \\\\sigma_{23}"'),
        encoding="utf-8",
    )
    res_bc = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb3, corr3)))
    assert res_bc.derived_matrix is not None
    assert res_bc.derived_matrix[2, 4] != baseline.derived_matrix[2, 4]

    # 4. Normalization safety: divisor without nonzero_assumptions -> inconclusive & un-divided
    kb4, corr4 = _copy_kb_to_tmp(tmp_path / "norm_spec")
    spec4 = kb4 / "specifications" / "derivation_spec.yaml"
    spec4_txt = spec4.read_text(encoding="utf-8")
    spec4.write_text(
        spec4_txt.replace('nonzero_assumptions: ["B_prime_ij"]', 'nonzero_assumptions: []'),
        encoding="utf-8",
    )
    res_norm = run_full_derivation_to_eq49(KnowledgeRegistry(load_knowledge_base(kb4, corr4)))
    assert res_norm.normalizations[0].condition_id == "BC_ROW_1"
    assert res_norm.normalizations[0].status == "inconclusive"


def test_stage5_invalid_specs_missing_symbols_and_unsupported_ops_fail_safely(tmp_path: Path) -> None:
    """Prove Stage 5E schema & loader validation rejects invalid specs, unknown symbols, and unsupported syntax."""
    import pytest
    from app.knowledge.loader import KnowledgeBaseLoadError

    # 1. Unknown field rejected (extra='forbid')
    kb1, corr1 = _copy_kb_to_tmp(tmp_path / "bad_field")
    spec1 = kb1 / "specifications" / "derivation_spec.yaml"
    spec1.write_text(spec1.read_text(encoding="utf-8") + "\nunknown_extra_field: 123\n", encoding="utf-8")
    with pytest.raises(KnowledgeBaseLoadError, match="Invalid derivation_spec.yaml"):
        load_knowledge_base(kb1, corr1)

    # 2. Missing/unknown symbol reference rejected
    kb2, corr2 = _copy_kb_to_tmp(tmp_path / "bad_sym")
    spec2 = kb2 / "specifications" / "derivation_spec.yaml"
    spec2.write_text(
        spec2.read_text(encoding="utf-8").replace('density_symbol: "rho_prime_2"', 'density_symbol: "nonexistent_rho"'),
        encoding="utf-8",
    )
    with pytest.raises(KnowledgeBaseLoadError, match="unknown symbol 'nonexistent_rho'"):
        load_knowledge_base(kb2, corr2)

    # 3. Unsupported mathematical operation / unsafe syntax rejected
    kb3, corr3 = _copy_kb_to_tmp(tmp_path / "bad_expr")
    spec3 = kb3 / "specifications" / "derivation_spec.yaml"
    spec3.write_text(
        spec3.read_text(encoding="utf-8").replace('e_11: "0"', 'e_11: "\\\\int u_2 dz"'),
        encoding="utf-8",
    )
    with pytest.raises(KnowledgeBaseLoadError, match="Invalid expression"):
        load_knowledge_base(kb3, corr3)


def test_stage5_6_eq49_determinant_classical_limit_and_delta23_24() -> None:
    """Verify Eq. (49) determinant, provenance, classical limit, and Delta_23/24 statuses."""
    import sympy as sp

    reg = _get_registry()
    dual = run_dual_mode_derivation_to_eq49(reg)
    ia = dual.independent_audit
    pf = dual.paper_faithful

    # 1. Determinant & Eq. (49) condition derived directly from derived_matrix
    assert ia.derived_matrix is not None
    assert ia.derived_determinant is not None
    assert ia.eq49_condition == sp.Eq(ia.derived_determinant, 0)
    assert pf.derived_determinant is not None
    assert pf.eq49_condition == sp.Eq(pf.derived_determinant, 0)
    assert ia.derived_determinant != pf.derived_determinant

    # Numerical spot-check proving derived_determinant == det(derived_matrix) without shortcuts
    spot_subs = {sym: sp.Rational(idx + 2, 3) for idx, sym in enumerate(sorted(ia.derived_matrix.free_symbols, key=str))}
    assert sp.expand(ia.derived_determinant.subs(spot_subs) - ia.derived_matrix.subs(spot_subs).det(method="berkowitz")) == 0

    # 2. Determinant & classical-limit provenance in matrix_trace
    mat_steps = {s.step_id: s for s in ia.matrix_trace.steps}
    assert "EQ49_001" in mat_steps
    assert mat_steps["EQ49_001"].operation == "compute_determinant_eq49_independent_audit"
    assert "PAPER_EQ_049" in mat_steps["EQ49_001"].source_equation_ids
    assert mat_steps["EQ49_001"].verification_status == "conditional"
    assert "CL_001" in mat_steps

    # 3. Classical-limit verification from derived_matrix in both modes
    assert ia.classical_limit is not None
    assert ia.classical_limit.block_triangular_verified is True
    assert ia.classical_limit.numeric_full_det_matches_product is True
    assert ia.classical_limit.status == "equivalent"
    assert ia.classical_limit.rayleigh_check.status == "equivalent"
    assert any("H = 0" in a for a in ia.classical_limit.assumptions)
    assert any("1 - q_1^2 != 0" in a for a in ia.classical_limit.assumptions)

    assert pf.classical_limit is not None
    assert pf.classical_limit.block_triangular_verified is True
    assert pf.classical_limit.status == "not_equivalent"

    # 4. Strict correction-gate blocking leaves determinant/Eq. (49) uncomputed
    blocked = run_full_derivation_to_eq49(reg, strict_kb_gates=True)
    assert blocked.status == "blocked"
    assert blocked.derived_determinant is None
    assert blocked.eq49_condition is None
    assert blocked.classical_limit is None

    # 5. Delta_23 and Delta_24 report not_equivalent vs source and equivalent vs computational
    by_sym = {c.symbol: c for c in ia.matrix_comparisons}
    for sym in ("Delta_23", "Delta_24"):
        assert by_sym[sym].vs_source.status == "not_equivalent"
        assert by_sym[sym].vs_computational is not None
        assert by_sym[sym].vs_computational.status == "equivalent"
