"""Integration tests for the unified /api/v1/chat conversational M1 endpoint."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.v1_routes import (
    get_conversation_store,
    get_extraction_provider_dep,
    get_registry,
)
from app.main import create_app
from app.schemas.attachments import (
    AttachmentUploadItem,
    ExtractedEquationCandidate,
    ExtractionResponse,
)

# 1x1 valid PNG bytes
_TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


class _SimulatedImageExtractionProvider:
    """Test-only OCR provider isolated from production code."""

    provider_name = "test_vision_ocr"

    def extract(self, item: AttachmentUploadItem, payload_path: Path) -> ExtractionResponse:
        assert payload_path.exists()
        return ExtractionResponse(
            attachment_id=item.attachment_id,
            status="completed",
            provider=self.provider_name,
            extracted_text="B_{ij} = B'_{ij} e^{az}",
            candidates=[
                ExtractedEquationCandidate(
                    candidate_id="cand_1",
                    latex="B_{ij} = B'_{ij} e^{az}",
                    confidence=0.92,
                    source_page=1,
                    source_region="center",
                    ambiguous_symbols=[],
                    warnings=[],
                    requires_confirmation=True,
                )
            ],
            warnings=[],
            requires_user_confirmation=True,
            message="Extracted 1 candidate equation; please confirm.",
        )


def test_chat_m1_derivation_multi_turn_and_executor_unavailable() -> None:
    app = create_app()
    client = TestClient(app)

    # Turn 1: User asks to derive PAPER_EQ_006 without parameters
    resp1 = client.post(
        "/api/v1/chat",
        json={
            "message": "Derive PAPER_EQ_006",
        },
    )
    assert resp1.status_code == 200
    d1 = resp1.json()
    conv_id = d1["conversation_id"]
    assert d1["status"] == "needs_clarification"
    assert d1["ai_provider_status"] == "unconfigured"
    assert d1["executor_status"] == "unavailable"
    assert d1["is_verified_derivation"] is False
    assert len(d1["clarification_questions"]) > 0
    assert d1["context"]["target_equation_id"] == "PAPER_EQ_006"

    # Turn 2: User supplies all required parameters and assumptions dynamically from KB
    registry = get_registry(app.dependency_overrides.get(get_registry, lambda: None)() or __import__("app.config").config.get_settings())
    params = {
        sym.id: {"symbolic": True, "layer": sym.layer}
        for sym in registry.get_required_input_symbols(["PAPER_EQ_006"])
    }
    assumptions = [asm.id for asm in registry.get_required_assumptions(["PAPER_EQ_006"])]

    resp2 = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": conv_id,
            "message": "Use symbolic parameters and confirm all assumptions.",
            "parameters": params,
            "assumptions": assumptions,
        },
    )
    assert resp2.status_code == 200
    d2 = resp2.json()
    assert d2["conversation_id"] == conv_id
    assert d2["status"] == "ready_plan"
    assert d2["plan"]["status"] == "ready"
    assert d2["validation"]["valid"] is True
    assert d2["is_verified_derivation"] is False
    assert d2["executor_status"] == "unavailable"
    assert "not an executed or mathematically verified" in d2["assistant_message"].lower()


def test_chat_image_attachment_requires_confirmation_before_planning() -> None:
    app = create_app()
    app.dependency_overrides[get_extraction_provider_dep] = lambda: _SimulatedImageExtractionProvider()
    client = TestClient(app)

    upload = client.post(
        "/api/v1/attachments",
        files=[("files", ("eq_note.png", _TINY_PNG, "image/png"))],
    )
    assert upload.status_code == 200
    att_id = upload.json()["attachments"][0]["attachment_id"]

    # Turn 1: Attach image and request derivation -> pauses for user confirmation
    r1 = client.post(
        "/api/v1/chat",
        json={
            "message": "Derive PAPER_EQ_005 from this image",
            "attachment_ids": [att_id],
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["status"] == "needs_confirmation"
    assert d1["ocr_provider_status"] == "test_vision_ocr"
    assert len(d1["pending_extractions"]) == 1
    assert d1["plan"] is None

    # Turn 2: Confirm extracted equation -> proceeds to planning (needs_clarification for inputs)
    r2 = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": d1["conversation_id"],
            "message": "Confirmed.",
            "confirm_extraction_ids": ["cand_1"],
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["pending_extractions"] == []
    assert "B_{ij} = B'_{ij} e^{az}" in d2["context"]["confirmed_equations"]
    assert d2["status"] == "needs_clarification"
    assert d2["plan"]["target_equation_id"] == "PAPER_EQ_005"


def test_chat_blocks_unresolved_corrections_and_marks_m2_not_implemented() -> None:
    app = create_app()
    client = TestClient(app)

    # Blocked M1 equation (CORR_001)
    r_blocked = client.post(
        "/api/v1/chat",
        json={"message": "Derive PAPER_EQ_013"},
    )
    assert r_blocked.status_code == 200
    db = r_blocked.json()
    assert db["status"] == "blocked"
    assert db["plan"]["status"] == "blocked"
    assert db["is_verified_derivation"] is False
    assert any(b["correction_id"] == "CORR_001" for b in db["plan"]["blocking_corrections"])

    # Unsupported M2 equation (PAPER_EQ_019) -> not_implemented, NOT invalid
    r_m2 = client.post(
        "/api/v1/chat",
        json={"message": "Derive PAPER_EQ_019"},
    )
    assert r_m2.status_code == 200
    dm2 = r_m2.json()
    assert dm2["status"] == "not_implemented"
    assert dm2["plan"]["status"] == "not_implemented"
    assert dm2["plan"]["unimplemented_layers"] == ["M2"]


def test_chat_new_conversation_clears_previous_context() -> None:
    app = create_app()
    get_conversation_store().delete("nonexistent")
    client = TestClient(app)

    r1 = client.post(
        "/api/v1/chat",
        json={
            "message": "Derive PAPER_EQ_006",
            "assumptions": ["ASM_001"],
        },
    )
    assert r1.status_code == 200
    conv1 = r1.json()["conversation_id"]
    assert r1.json()["context"]["target_equation_id"] == "PAPER_EQ_006"

    # Start a new conversation -> old target & assumptions must be cleared
    r2 = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": conv1,
            "new_conversation": True,
            "message": "Hello, I want to start a new problem.",
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["conversation_id"] != conv1
    assert d2["context"]["target_equation_id"] is None
    assert d2["context"]["assumptions"] == []
    assert d2["context"]["confirmed_equations"] == []
