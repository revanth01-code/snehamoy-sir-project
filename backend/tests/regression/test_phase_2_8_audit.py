"""Phase 2.8 symbolic regression tests for strain conventions, inertia, full 6x6 limit, and correction blocking."""

import importlib.util
from pathlib import Path

from app.config import get_settings
from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry

REPO_ROOT = Path(__file__).resolve().parents[3]
AUDIT_SCRIPT = REPO_ROOT / "research" / "validation" / "phase_2_8" / "audit_phase_2_8.py"


def _load_audit_module():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location("audit_phase_2_8", AUDIT_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_task_a_strain_convention_residuals() -> None:
    mod = _load_audit_module()
    res = mod.task_a_strain_conventions()
    assert res["m1_lit_diff"] == (0, 0)
    assert res["m1_std_diff"][0] != 0 and res["m1_std_diff"][1] != 0
    assert res["m2_std_diff"] == (0, 0)
    assert res["m2_lit_diff"][0] != 0 and res["m2_lit_diff"][1] != 0


def test_task_b_nonlocal_inertia_sign_discrepancy() -> None:
    mod = _load_audit_module()
    res = mod.task_b_inertia_audit()
    assert res["exact_vs_commuted_diff"] != 0
    assert res["pde_21_inertia_diff"] != 0
    assert res["pde_22_inertia_diff"] == 0
    assert res["harmonic_derived"] == res["harmonic_from_printed_22"]
    assert res["harmonic_derived"] != res["harmonic_from_printed_21"]


def test_task_c_corr_012_residuals() -> None:
    mod = _load_audit_module()
    res = mod.task_c_corr_012()
    assert res["eq26_R1_diff"] != 0
    assert res["eq27_R2_diff"] != 0


def test_task_d_full_matrix_consistency() -> None:
    mod = _load_audit_module()
    res = mod.task_d_full_matrix_residuals()
    assert all(res.values())


def test_task_e_full_6x6_classical_limit_factorization() -> None:
    mod = _load_audit_module()
    res = mod.task_e_full_6x6_classical_limit()
    assert res["perm_sign"] == 1
    assert res["zero_block_is_zero"] is True
    assert res["numeric_full_det_equals_product"] is True
    assert res["det_m1_4x4_not_identically_zero"] is True
    assert res["det_m1_4x4_vanishes_on_repeated_roots"] is True
    assert res["rayleigh_diff"] == 0


def test_correction_registry_preserves_corr_005_and_corr_013() -> None:
    bundle = load_knowledge_base(get_settings().knowledge_base_dir)
    registry = KnowledgeRegistry(bundle)
    assert "CORR_005" in bundle.corrections
    assert "CORR_012" in bundle.corrections
    assert "CORR_013" in bundle.corrections
    assert bundle.corrections["CORR_005"].final_status == "human_review_required"
    assert any(b.correction_id == "CORR_005" for b in registry.get_blocking_corrections(["PAPER_EQ_049"]))
