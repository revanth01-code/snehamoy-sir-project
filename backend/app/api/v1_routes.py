"""Versioned REST API endpoints (/api/v1) for knowledge-base queries and problem analysis."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry
from app.reasoning.nl_interpreter import DeterministicKBInterpreter, NLInterpreterProtocol
from app.reasoning.plan_models import SymbolicExecutorProtocol
from app.schemas.attachments import (
    AttachmentUploadItem,
    AttachmentUploadResponse,
    EquationStatusResponse,
    ExtractionResponse,
    RejectedAttachmentItem,
)
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.requests import AnalyzeProblemRequest
from app.schemas.responses import AnalyzeProblemResponse
from app.services.analyze_service import analyze_problem
from app.services.attachment_service import (
    AttachmentValidationError,
    delete_attachment,
    load_attachment_metadata,
    store_validated_attachment,
)
from app.services.chat_service import process_chat_turn
from app.services.conversation_store import ConversationStore
from app.services.extraction_service import ExtractionProvider, get_extraction_provider
from app.services.health import get_health_status

v1_router = APIRouter(prefix="/api/v1")


@lru_cache
def _get_cached_registry(kb_dir_str: str) -> KnowledgeRegistry:
    from pathlib import Path

    bundle = load_knowledge_base(Path(kb_dir_str))
    return KnowledgeRegistry(bundle)


def get_registry(settings: Annotated[Settings, Depends(get_settings)]) -> KnowledgeRegistry:
    return _get_cached_registry(str(settings.knowledge_base_dir.resolve()))


def get_extraction_provider_dep(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ExtractionProvider:
    return get_extraction_provider(settings)


@lru_cache
def get_conversation_store() -> ConversationStore:
    return ConversationStore()


def get_nl_interpreter_dep(
    settings: Annotated[Settings, Depends(get_settings)],
) -> NLInterpreterProtocol:
    return DeterministicKBInterpreter(ai_provider_status=settings.ai_provider)


def get_symbolic_executor_dep() -> SymbolicExecutorProtocol | None:
    return None


@v1_router.get("/health", summary="Versioned service health")
def v1_health(
    settings: Annotated[Settings, Depends(get_settings)],
    registry: Annotated[KnowledgeRegistry, Depends(get_registry)],
) -> dict[str, object]:
    status = get_health_status(settings)
    status["knowledge_base_ready"] = True
    status["components"] = {
        "api": "ready",
        "knowledge_base": f"loaded ({len(registry.bundle.equations)} equations)",
        "ai_model": settings.ai_provider,
        "ocr_extraction": settings.ocr_provider,
    }
    return status


@v1_router.get("/model-info", summary="Foundation paper model metadata")
def get_model_info(registry: Annotated[KnowledgeRegistry, Depends(get_registry)]) -> dict[str, object]:
    meta = registry.bundle.paper_metadata
    return {
        "paper_id": meta.paper_id,
        "title": meta.title,
        "authors": meta.authors,
        "publication_year": meta.publication_year,
        "journal": meta.journal,
        "doi": meta.doi,
        "model_configuration": meta.model_configuration.model_dump(),
        "materials": {
            k: {
                "layer_id": v.layer_id,
                "material_model": v.material_model,
                "nonlocal_parameters": v.nonlocal_parameters,
            }
            for k, v in registry.bundle.materials.items()
        },
        "counts": {
            "equations": len(registry.bundle.equations),
            "symbols": len(registry.bundle.symbols),
            "assumptions": len(registry.bundle.assumptions),
            "corrections": len(registry.bundle.corrections),
        },
    }


@v1_router.get("/knowledge/equations", summary="List or search registered equations")
def list_equations(
    registry: Annotated[KnowledgeRegistry, Depends(get_registry)],
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    layer: str | None = Query(default=None),
) -> list[dict[str, object]]:
    matches = registry.search_equations(query=q, category=category, layer=layer)
    return [eq.model_dump() for eq in matches]


@v1_router.get("/knowledge/symbols", summary="List or search registered symbols")
def list_symbols(
    registry: Annotated[KnowledgeRegistry, Depends(get_registry)],
    q: str | None = Query(default=None),
    layer: str | None = Query(default=None),
) -> list[dict[str, object]]:
    matches = registry.search_symbols(query=q, layer=layer)
    return [sym.model_dump() for sym in matches]


@v1_router.post("/problems/analyze", response_model=AnalyzeProblemResponse, summary="Analyze problem scope and completeness")
def analyze_problem_endpoint(
    payload: AnalyzeProblemRequest,
    registry: Annotated[KnowledgeRegistry, Depends(get_registry)],
) -> AnalyzeProblemResponse:
    return analyze_problem(payload, registry)


@v1_router.get(
    "/knowledge/equations/{equation_id}/status",
    response_model=EquationStatusResponse,
    summary="Inspect target equation M1 scope and correction-blocking status",
)
def get_equation_status(
    equation_id: str,
    registry: Annotated[KnowledgeRegistry, Depends(get_registry)],
) -> EquationStatusResponse:
    eq = registry.get_equation(equation_id)
    if eq is None:
        raise HTTPException(status_code=404, detail=f"Equation '{equation_id}' not found.")

    in_m1_scope = eq.layer == "M1"
    blockers = registry.get_blocking_corrections([equation_id])
    blocker_dicts: list[dict[str, object]] = [
        {
            "correction_id": b.correction_id,
            "affected_record_id": b.affected_record_id,
            "record_type": b.record_type,
            "verification_status": b.verification_status,
            "review_status": b.review_status,
            "reason": b.reason,
        }
        for b in blockers
    ]

    if not in_m1_scope:
        executable = False
        reason = (
            f"Equation {eq.original_equation_number} belongs to layer '{eq.layer or 'unspecified'}', "
            "which is outside the active Medium 1 (M1) prototype scope."
        )
    elif blocker_dicts:
        executable = False
        corr_ids = ", ".join(
            str(b["correction_id"] or b["affected_record_id"]) for b in blocker_dicts
        )
        reason = (
            f"Blocked by unresolved/unapproved corrections in dependency closure: {corr_ids}."
        )
    else:
        executable = True
        reason = "Equation and all its dependencies are verified and within M1 scope."

    return EquationStatusResponse(
        equation_id=eq.id,
        original_equation_number=eq.original_equation_number,
        layer=eq.layer,
        verification_status=eq.verification_status,
        review_status=eq.review_status,
        in_m1_scope=in_m1_scope,
        executable=executable,
        blocking_corrections=blocker_dicts,
        reason=reason,
    )


@v1_router.post(
    "/attachments",
    response_model=AttachmentUploadResponse,
    summary="Validate and store uploaded images or documents",
)
async def upload_attachments(
    settings: Annotated[Settings, Depends(get_settings)],
    files: Annotated[list[UploadFile], File(...)],
) -> AttachmentUploadResponse:
    if len(files) > settings.attachment_max_files_per_request:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Too many files ({len(files)}). Maximum allowed per request is "
                f"{settings.attachment_max_files_per_request}."
            ),
        )

    uploaded: list[AttachmentUploadItem] = []
    rejected: list[RejectedAttachmentItem] = []
    for file in files:
        try:
            item = await store_validated_attachment(file, settings)
            uploaded.append(item)
        except AttachmentValidationError as exc:
            rejected.append(
                RejectedAttachmentItem(
                    filename=file.filename or "(unnamed)",
                    reason=str(exc),
                )
            )
    return AttachmentUploadResponse(attachments=uploaded, rejected=rejected)


@v1_router.get(
    "/attachments/{attachment_id}/preview",
    summary="Serve a safe image preview for an uploaded image attachment",
)
def preview_attachment(
    attachment_id: str,
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileResponse:
    loaded = load_attachment_metadata(attachment_id, settings)
    if loaded is None:
        raise HTTPException(status_code=404, detail="Attachment not found or expired.")
    item, payload_path = loaded
    if item.kind != "image":
        raise HTTPException(
            status_code=400,
            detail="Inline preview is only supported for validated image attachments.",
        )
    return FileResponse(
        path=payload_path,
        media_type=item.mime_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'inline; filename="{item.sanitized_filename}"',
        },
    )


@v1_router.delete(
    "/attachments/{attachment_id}",
    summary="Delete an uploaded attachment",
)
def remove_attachment(
    attachment_id: str,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    deleted = delete_attachment(attachment_id, settings)
    if not deleted:
        raise HTTPException(status_code=404, detail="Attachment not found.")
    return {"attachment_id": attachment_id, "deleted": True}


@v1_router.post(
    "/attachments/{attachment_id}/extract",
    response_model=ExtractionResponse,
    summary="Extract candidate mathematical expressions from an uploaded attachment",
)
def extract_from_attachment(
    attachment_id: str,
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[ExtractionProvider, Depends(get_extraction_provider_dep)],
) -> ExtractionResponse:
    loaded = load_attachment_metadata(attachment_id, settings)
    if loaded is None:
        raise HTTPException(status_code=404, detail="Attachment not found or expired.")
    item, payload_path = loaded
    return provider.extract(item, payload_path)


@v1_router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Unified conversational orchestration endpoint for M1 derivation planning",
)
def chat_endpoint(
    payload: ChatRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    registry: Annotated[KnowledgeRegistry, Depends(get_registry)],
    store: Annotated[ConversationStore, Depends(get_conversation_store)],
    extraction_provider: Annotated[ExtractionProvider, Depends(get_extraction_provider_dep)],
    nl_interpreter: Annotated[NLInterpreterProtocol, Depends(get_nl_interpreter_dep)],
    symbolic_executor: Annotated[
        SymbolicExecutorProtocol | None, Depends(get_symbolic_executor_dep)
    ],
) -> ChatResponse:
    return process_chat_turn(
        request=payload,
        registry=registry,
        settings=settings,
        conversation_store=store,
        extraction_provider=extraction_provider,
        nl_interpreter=nl_interpreter,
        symbolic_executor=symbolic_executor,
    )


@v1_router.delete(
    "/chat/{conversation_id}",
    summary="Clear conversation context and start fresh",
)
def reset_chat_endpoint(
    conversation_id: str,
    store: Annotated[ConversationStore, Depends(get_conversation_store)],
) -> dict[str, object]:
    deleted = store.delete(conversation_id)
    return {"conversation_id": conversation_id, "cleared": deleted}
