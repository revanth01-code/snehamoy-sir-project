"""Versioned REST API endpoints (/api/v1) for knowledge-base queries and problem analysis."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.config import Settings, get_settings
from app.knowledge.loader import load_knowledge_base
from app.knowledge.registry import KnowledgeRegistry
from app.schemas.requests import AnalyzeProblemRequest
from app.schemas.responses import AnalyzeProblemResponse
from app.services.analyze_service import analyze_problem
from app.services.health import get_health_status

v1_router = APIRouter(prefix="/api/v1")


@lru_cache
def _get_cached_registry(kb_dir_str: str) -> KnowledgeRegistry:
    from pathlib import Path

    bundle = load_knowledge_base(Path(kb_dir_str))
    return KnowledgeRegistry(bundle)


def get_registry(settings: Annotated[Settings, Depends(get_settings)]) -> KnowledgeRegistry:
    return _get_cached_registry(str(settings.knowledge_base_dir.resolve()))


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
        "ai_model": "not_configured",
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
