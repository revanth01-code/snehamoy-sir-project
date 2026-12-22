"""Placeholder model loader for future Hugging Face model integration.

No model weights are downloaded or loaded during Phase 1 initialization.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    """Metadata describing a candidate model."""

    model_id: str
    execution_mode: str  # e.g., "local" or "hosted"


CANDIDATE_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(model_id="Qwen/Qwen2.5-Math-7B-Instruct", execution_mode="undecided"),
    ModelSpec(model_id="Qwen/Qwen2.5-Math-1.5B-Instruct", execution_mode="undecided"),
)


def get_loaded_model_status() -> dict[str, object]:
    """Report that no AI model is loaded in Phase 1."""
    return {
        "loaded": False,
        "model_id": None,
        "reason": "Phase 1 initialization does not download or load model weights.",
    }
