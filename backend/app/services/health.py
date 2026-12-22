"""Service layer for application metadata and health status."""

from app.config import Settings


def get_app_info(settings: Settings) -> dict[str, str]:
    """Return basic informational metadata about the service."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "status": "initialized",
    }


def get_health_status(settings: Settings) -> dict[str, object]:
    """Return honest component readiness without false claims."""
    return {
        "status": "ok",
        "application": settings.app_name,
        "version": settings.app_version,
        "components": {
            "api": "ready",
            "knowledge_base": "not_loaded",
            "ai_model": "not_configured",
        },
        "knowledge_base_ready": False,
        "ai_model_ready": False,
    }
