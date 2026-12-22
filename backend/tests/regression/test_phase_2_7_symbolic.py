"""Symbolic regression tests for Phase 2.7 independent mathematical verification."""

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "research" / "validation" / "phase_2_6_symbolic_results" / "independent_phase_2_7.py"


def _load_phase_2_7_module():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("independent_phase_2_7", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_m2_standard_diagonal_strain_matches_eq24_and_eq25_exactly() -> None:
    mod = _load_phase_2_7_module()
    res = mod.derive_m2_both_conventions()
    std_res = res["std_residuals_24_27"]
    # Eqs. (24) and (25) have exact zero residual under standard diagonal strain
    assert std_res[0] == (0, 0)
    assert std_res[1] == (0, 0)
    # Eqs. (26) and (27) have zero L1/L2 residual and non-zero log(b) swap residual on R1/R2
    assert std_res[2][0] == 0
    assert std_res[3][0] == 0
    assert std_res[2][1] != 0
    assert std_res[3][1] != 0


def test_m2_literal_eq4_produces_nonzero_residuals_against_eq24_to_27() -> None:
    mod = _load_phase_2_7_module()
    res = mod.derive_m2_both_conventions()
    lit_res = res["lit_residuals_24_27"]
    for lhs_diff, rhs_diff in lit_res:
        assert lhs_diff != 0
        assert rhs_diff != 0


def test_classical_limit_from_full_6x6_matrix_reduces_to_rayleigh_equation() -> None:
    mod = _load_phase_2_7_module()
    cl = mod.reconstruct_full_6x6_and_classical_limit()
    assert cl["M6_shape"] == (6, 6)
    assert cl["rayleigh_diff_from_6x6"] == 0
