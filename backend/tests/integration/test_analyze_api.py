"""Integration tests for /api/v1 endpoints, scope gate, and correction-status blocking."""

from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())


def test_v1_health_and_model_info() -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["knowledge_base_ready"] is True

    info = client.get("/api/v1/model-info")
    assert info.status_code == 200
    data = info.json()
    assert data["paper_id"] == "PRADHAN_2023_EPJP_138_410"
    assert data["counts"]["equations"] == 56
    assert data["counts"]["symbols"] == 93


def test_v1_knowledge_search_endpoints() -> None:
    eq_resp = client.get("/api/v1/knowledge/equations", params={"category": "dispersion"})
    assert eq_resp.status_code == 200
    assert any(eq["id"] == "PAPER_EQ_049" for eq in eq_resp.json())

    sym_resp = client.get("/api/v1/knowledge/symbols", params={"q": "nonlocal"})
    assert sym_resp.status_code == 200
    assert len(sym_resp.json()) >= 2


def test_analyze_direct_paper_equation_needs_input_then_accepted() -> None:
    # Step 1: Missing parameters and assumptions -> needs_input (never defaults!)
    payload_missing = {
        "problem": {
            "description": "M1 functional grading law",
            "equations": [{"input_format": "latex", "expression": "B_{ij} = B'_{ij} e^{az}"}],
        }
    }
    resp1 = client.post("/api/v1/problems/analyze", json=payload_missing)
    assert resp1.status_code == 200
    d1 = resp1.json()
    assert d1["status"] == "needs_input"
    assert d1["classification"] == "DIRECT_PAPER"
    assert "PAPER_EQ_005" in d1["compatibility"]["evidence_equation_ids"]
    assert len(d1["missing_inputs"]) > 0
    assert len(d1["missing_assumptions"]) > 0

    # Step 2: Provide required inputs & assumptions -> accepted
    payload_complete = {
        "problem": {
            "description": "M1 functional grading law",
            "equations": [{"input_format": "latex", "expression": "B_{ij} = B'_{ij} e^{az}"}],
        },
        "parameters": {
            "B_prime_ij": {"value": 1.0e10, "unit": "Pa", "layer": "M1"},
            "rho_prime_1": {"value": 5680.0, "unit": "kg/m^3", "layer": "M1"},
            "a": {"value": 0.1, "unit": "1/m", "layer": "M1"},
        },
        "assumptions": ["ASM_006"],
    }
    resp2 = client.post("/api/v1/problems/analyze", json=payload_complete)
    assert resp2.status_code == 200
    d2 = resp2.json()
    assert d2["status"] == "accepted"
    assert d2["classification"] == "DIRECT_PAPER"
    assert d2["blocking_corrections"] == []


def test_analyze_rejects_out_of_scope_equation_and_model() -> None:
    # Heat equation is syntactically valid LaTeX, but completely out of scope
    resp_heat = client.post(
        "/api/v1/problems/analyze",
        json={
            "problem": {
                "description": "1D heat equation",
                "equations": [{"input_format": "latex", "expression": r"\frac{\partial u}{\partial t} = \alpha \nabla^2 u"}],
            }
        },
    )
    assert resp_heat.status_code == 200
    dh = resp_heat.json()
    assert dh["status"] == "unsupported"
    assert dh["classification"] == "OUT_OF_SCOPE"
    assert dh["compatibility"]["supported"] is False

    # Unsupported viscoelastic layer
    resp_visco = client.post(
        "/api/v1/problems/analyze",
        json={
            "problem": {"description": "Rayleigh wave in viscoelastic layer"},
            "model": {"upper_medium": "viscoelastic"},
        },
    )
    assert resp_visco.status_code == 200
    dv = resp_visco.json()
    assert dv["status"] == "unsupported"
    assert dv["classification"] == "OUT_OF_SCOPE"


def test_analyze_blocks_dispersion_relation_due_to_unresolved_corrections() -> None:
    resp = client.post(
        "/api/v1/problems/analyze",
        json={
            "problem": {
                "description": "Evaluate general Rayleigh wave dispersion relation",
                "equations": [{"input_format": "latex", "expression": r"|\Delta_{ij}|_{6\times 6} = 0"}],
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "blocked"
    assert data["classification"] == "DIRECT_PAPER"
    corr_ids = {b["correction_id"] for b in data["blocking_corrections"] if b["correction_id"]}
    assert "CORR_005" in corr_ids
    assert "CORR_006" in corr_ids


def test_analyze_ambiguous_symbol_returns_ambiguous() -> None:
    resp = client.post(
        "/api/v1/problems/analyze",
        json={
            "problem": {
                "description": "Displacement check",
                "equations": [{"input_format": "latex", "expression": "v = 0"}],
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ambiguous"
    assert data["classification"] == "AMBIGUOUS"


def test_analyze_unrelated_coordinate_equation_rejected() -> None:
    resp = client.post(
        "/api/v1/problems/analyze",
        json={
            "problem": {
                "description": "Plane equation",
                "equations": [{"input_format": "latex", "expression": "x + y + z = 0"}],
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "unsupported"
    assert data["classification"] == "OUT_OF_SCOPE"


def test_analyze_scope_compatible_modified_equation() -> None:
    resp = client.post(
        "/api/v1/problems/analyze",
        json={
            "problem": {
                "description": "Modified M1 grading relation",
                "equations": [
                    {
                        "input_format": "latex",
                        "expression": r"B_{ij} + \rho_1 = B'_{ij} + \rho'_1",
                    }
                ],
            }
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["classification"] == "PAPER_DERIVED"
    assert data["compatibility"]["supported"] is True
    assert data["status"] == "needs_input"


def test_changing_yaml_scope_rules_changes_classification(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import shutil

    from app.config import get_settings
    from app.knowledge.loader import load_knowledge_base
    from app.knowledge.registry import KnowledgeRegistry
    from app.schemas.requests import AnalyzeProblemRequest
    from app.services.analyze_service import analyze_problem

    src_kb = get_settings().knowledge_base_dir
    tmp_kb = tmp_path / "knowledge_base"
    shutil.copytree(src_kb, tmp_kb)

    meta_path = tmp_kb / "paper" / "paper_metadata.yaml"
    text = meta_path.read_text(encoding="utf-8")
    meta_path.write_text(
        text.replace('  out_of_scope_keywords:\n', '  out_of_scope_keywords:\n    - "custom_forbidden_topic"\n'),
        encoding="utf-8",
    )

    reg = KnowledgeRegistry(load_knowledge_base(tmp_kb))
    req = AnalyzeProblemRequest.model_validate(
        {"problem": {"description": "Testing custom_forbidden_topic in Rayleigh wave"}}
    )
    resp = analyze_problem(req, reg)
    assert resp.status == "unsupported"
    assert resp.classification == "OUT_OF_SCOPE"
