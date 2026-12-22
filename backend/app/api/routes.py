"""API route definitions."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.services.health import get_app_info, get_health_status

router = APIRouter()


@router.get("/", summary="Application information")
def read_root(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str]:
    """Return basic application metadata."""
    return get_app_info(settings)


@router.get("/health", summary="Health check")
def health_check(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, object]:
    """Return application health and component readiness status."""
    return get_health_status(settings)
