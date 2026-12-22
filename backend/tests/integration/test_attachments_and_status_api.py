"""Integration tests for M1 equation status, safe attachment uploads, and extraction interface."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.v1_routes import get_extraction_provider_dep
from app.config import Settings, get_settings
from app.main import app
from app.schemas.attachments import (
    AttachmentUploadItem,
    ExtractedEquationCandidate,
    ExtractionResponse,
)

client = TestClient(app)


def _override_temp_settings(tmp_path: Path) -> Settings:
    return Settings(
        attachment_storage_dir=tmp_path / "attachments",
        attachment_max_file_size_bytes=1024 * 1024,
        attachment_max_pdf_pages=5,
        attachment_max_docx_uncompressed_bytes=512 * 1024,
    )


def _make_minimal_docx(include_macro: bool = False) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", "<w:document><w:body><w:p/></w:body></w:document>")
        if include_macro:
            zf.writestr("word/vbaProject.bin", b"FAKE_MACRO")
    return buf.getvalue()


def test_equation_status_endpoint_m1_verified_blocked_and_out_of_scope() -> None:
    # Verified M1 equation (6)
    res_ok = client.get("/api/v1/knowledge/equations/PAPER_EQ_006/status")
    assert res_ok.status_code == 200
    data_ok = res_ok.json()
    assert data_ok["in_m1_scope"] is True
    assert data_ok["executable"] is True
    assert data_ok["blocking_corrections"] == []

    # M1 equation (18) blocked by dependency/correction
    res_blocked = client.get("/api/v1/knowledge/equations/PAPER_EQ_018/status")
    assert res_blocked.status_code == 200
    data_blocked = res_blocked.json()
    assert data_blocked["in_m1_scope"] is True
    assert data_blocked["executable"] is False
    assert len(data_blocked["blocking_corrections"]) > 0

    # Dispersion Eq. (49) outside M1 scope
    res_m2 = client.get("/api/v1/knowledge/equations/PAPER_EQ_049/status")
    assert res_m2.status_code == 200
    data_m2 = res_m2.json()
    assert data_m2["in_m1_scope"] is False
    assert data_m2["executable"] is False


def test_attachment_upload_preview_extract_and_delete(tmp_path: Path) -> None:
    settings = _override_temp_settings(tmp_path)
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Page >>\nendobj\n%%EOF"
        docx_bytes = _make_minimal_docx(include_macro=False)

        res = client.post(
            "/api/v1/attachments",
            files=[
                ("files", ("notes.png", png_bytes, "image/png")),
                ("files", ("paper.pdf", pdf_bytes, "application/pdf")),
                (
                    "files",
                    (
                        "derivation.docx",
                        docx_bytes,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    ),
                ),
            ],
        )
        assert res.status_code == 200
        body = res.json()
        assert len(body["attachments"]) == 3
        assert body["rejected"] == []

        png_item = next(a for a in body["attachments"] if a["extension"] == ".png")
        pdf_item = next(a for a in body["attachments"] if a["extension"] == ".pdf")
        assert pdf_item["page_count"] == 1

        # Image preview succeeds with nosniff header
        prev = client.get(f"/api/v1/attachments/{png_item['attachment_id']}/preview")
        assert prev.status_code == 200
        assert prev.headers["x-content-type-options"] == "nosniff"
        assert prev.content == png_bytes

        # Non-image preview returns 400
        prev_pdf = client.get(f"/api/v1/attachments/{pdf_item['attachment_id']}/preview")
        assert prev_pdf.status_code == 400

        # Default extraction returns honest unavailable state
        ext_res = client.post(f"/api/v1/attachments/{png_item['attachment_id']}/extract")
        assert ext_res.status_code == 200
        ext_body = ext_res.json()
        assert ext_body["status"] == "unavailable"
        assert ext_body["candidates"] == []
        assert ext_body["requires_user_confirmation"] is True

        # Delete removes attachment
        del_res = client.delete(f"/api/v1/attachments/{png_item['attachment_id']}")
        assert del_res.status_code == 200
        assert del_res.json()["deleted"] is True
        assert client.get(f"/api/v1/attachments/{png_item['attachment_id']}/preview").status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_attachment_security_rejections(tmp_path: Path) -> None:
    settings = _override_temp_settings(tmp_path)
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        macro_docx = _make_minimal_docx(include_macro=True)
        res = client.post(
            "/api/v1/attachments",
            files=[
                ("files", ("../../evil.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 16, "image/png")),
                ("files", ("spoofed.png", b"not actually a png file", "image/png")),
                ("files", ("script.html", b"<script>alert(1)</script>", "text/html")),
                (
                    "files",
                    (
                        "macro.docx",
                        macro_docx,
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    ),
                ),
            ],
        )
        assert res.status_code == 200
        body = res.json()
        assert body["attachments"] == []
        assert len(body["rejected"]) == 4
        reasons = " | ".join(r["reason"] for r in body["rejected"])
        assert "traversal" in reasons
        assert "PNG magic bytes" in reasons
        assert "Unsupported file extension" in reasons
        assert "macro" in reasons
    finally:
        app.dependency_overrides.clear()


def test_extraction_interface_supports_injected_provider(tmp_path: Path) -> None:
    class MockDevExtractionProvider:
        provider_name = "test-fixture-ocr"

        def extract(self, item: AttachmentUploadItem, payload_path: Path) -> ExtractionResponse:
            assert payload_path.exists()
            return ExtractionResponse(
                attachment_id=item.attachment_id,
                status="completed",
                provider=self.provider_name,
                extracted_text="Test OCR text",
                candidates=[
                    ExtractedEquationCandidate(
                        candidate_id="cand_1",
                        latex=r"\sigma_{22} = B_{22} e_{22}",
                        confidence=0.92,
                        source_page=1,
                        ambiguous_symbols=["B_{22}"],
                        warnings=["Verify subscript 22."],
                        requires_confirmation=True,
                    )
                ],
                requires_user_confirmation=True,
                message="Candidate equations require user confirmation.",
            )

    settings = _override_temp_settings(tmp_path)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_extraction_provider_dep] = lambda: MockDevExtractionProvider()
    try:
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
        up = client.post(
            "/api/v1/attachments",
            files=[("files", ("note.png", png_bytes, "image/png"))],
        )
        att_id = up.json()["attachments"][0]["attachment_id"]

        ext = client.post(f"/api/v1/attachments/{att_id}/extract")
        assert ext.status_code == 200
        body = ext.json()
        assert body["status"] == "completed"
        assert body["requires_user_confirmation"] is True
        assert len(body["candidates"]) == 1
        assert body["candidates"][0]["latex"] == r"\sigma_{22} = B_{22} e_{22}"
    finally:
        app.dependency_overrides.clear()
