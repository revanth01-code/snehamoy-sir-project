"""Placeholder interface for future LLM client integration.

The AI model assists with problem interpretation, equation matching, derivation
planning, and explanations. It must never replace verified equations or
deterministic mathematical computation.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class LLMClientConfig:
    """Configuration for a future LLM client."""

    provider: str = "unconfigured"
    model_id: str = ""


class LLMClient:
    """Placeholder LLM client; inference is not implemented in Phase 1."""

    def __init__(self, config: LLMClientConfig | None = None) -> None:
        self.config = config or LLMClientConfig()

    def is_ready(self) -> bool:
        """Return whether the client is configured and ready for inference."""
        return False

    def generate(self, prompt: str) -> str:
        """Raise NotImplementedError until AI integration phase."""
        raise NotImplementedError(
            "LLM inference is not implemented in Phase 1. "
            "No model weights or inference backends are loaded."
        )
