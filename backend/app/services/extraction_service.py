"""Attachment extraction interface for Member 2 OCR / vision-language models."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from app.config import Settings
from app.schemas.attachments import AttachmentUploadItem, ExtractionResponse


class ExtractionProvider(Protocol):
    """Protocol for Member 2 OCR / vision-language extraction providers."""

    provider_name: str

    def extract(self, item: AttachmentUploadItem, payload_path: Path) -> ExtractionResponse:
        """Extract candidate equations/text from a validated attachment."""
        ...


class UnconfiguredExtractionProvider:
    """Default honest provider when Member 2 OCR / vision-language model is unavailable."""

    provider_name = "unconfigured"

    def extract(self, item: AttachmentUploadItem, payload_path: Path) -> ExtractionResponse:
        del payload_path  # Never read or log contents when unconfigured
        return ExtractionResponse(
            attachment_id=item.attachment_id,
            status="unavailable",
            provider=self.provider_name,
            extracted_text=None,
            candidates=[],
            warnings=[
                "Mathematical OCR / vision-language extraction (Member 2) is not configured yet."
            ],
            requires_user_confirmation=True,
            message=(
                "Automatic equation extraction is currently unavailable because the OCR/vision "
                "service (Member 2) is not connected. You can still attach files for reference "
                "and enter or edit equations manually in the MathLive editor."
            ),
        )


def get_extraction_provider(settings: Settings) -> ExtractionProvider:
    """Return the active extraction provider based on runtime configuration."""
    # Member 2 will register configured Hugging Face / OCR providers here in integration.
    _ = settings.ocr_provider
    return UnconfiguredExtractionProvider()
