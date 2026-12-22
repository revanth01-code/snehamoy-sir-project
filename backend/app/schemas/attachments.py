"""Schemas for multimodal attachment uploads and OCR/vision extraction interfaces."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AttachmentUploadItem(BaseModel):
    """Metadata for a safely validated and stored attachment."""

    attachment_id: str
    original_filename: str
    sanitized_filename: str
    extension: str
    mime_type: str
    size_bytes: int
    sha256: str
    kind: Literal["image", "document"]
    status: Literal["uploaded"] = "uploaded"
    created_at: str
    page_count: int | None = None
    warnings: list[str] = Field(default_factory=list)


class RejectedAttachmentItem(BaseModel):
    """Reason an uploaded file was rejected during validation."""

    filename: str
    reason: str


class AttachmentUploadResponse(BaseModel):
    """Response returned by the multipart attachment upload endpoint."""

    attachments: list[AttachmentUploadItem] = Field(default_factory=list)
    rejected: list[RejectedAttachmentItem] = Field(default_factory=list)


class ExtractedEquationCandidate(BaseModel):
    """Candidate mathematical expression extracted from an attachment."""

    candidate_id: str
    latex: str
    confidence: float | None = None
    source_page: int | None = None
    source_region: str | None = None
    ambiguous_symbols: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requires_confirmation: bool = True


class ExtractionResponse(BaseModel):
    """Result of invoking the extraction service interface on an attachment."""

    attachment_id: str
    status: Literal["unavailable", "completed", "failed"]
    provider: str
    extracted_text: str | None = None
    candidates: list[ExtractedEquationCandidate] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requires_user_confirmation: bool = True
    message: str = ""


class EquationStatusResponse(BaseModel):
    """Dynamic target-equation availability and correction-blocking status."""

    equation_id: str
    original_equation_number: str
    layer: str | None = None
    verification_status: str
    review_status: str | None = None
    in_m1_scope: bool
    executable: bool
    blocking_corrections: list[dict[str, object]] = Field(default_factory=list)
    reason: str = ""
