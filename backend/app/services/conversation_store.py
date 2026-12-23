"""Thread-safe in-memory conversation context store for multi-turn M1 chat."""

from __future__ import annotations

import threading
import uuid
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from app.reasoning.plan_models import DerivationPlan, ValidationResult
from app.schemas.chat import ChatContextSnapshot, PendingExtractionItem
from app.schemas.common import ParameterInput


class ConversationTurn(BaseModel):
    """Single message turn in a conversation."""

    role: str
    message: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(UTC).isoformat()
    )


class ConversationState(BaseModel):
    """Mutable mathematical & conversational state for one session."""

    conversation_id: str
    target_equation_id: str | None = None
    confirmed_equations: list[str] = Field(default_factory=list)
    confirmed_equation_ids: list[str] = Field(default_factory=list)
    parameters: dict[str, ParameterInput] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    pending_extractions: list[PendingExtractionItem] = Field(default_factory=list)
    turns: list[ConversationTurn] = Field(default_factory=list)
    last_plan: DerivationPlan | None = None
    last_validation: ValidationResult | None = None

    def to_snapshot(self) -> ChatContextSnapshot:
        return ChatContextSnapshot(
            conversation_id=self.conversation_id,
            target_equation_id=self.target_equation_id,
            confirmed_equations=list(self.confirmed_equations),
            confirmed_equation_ids=list(self.confirmed_equation_ids),
            parameters=dict(self.parameters),
            assumptions=list(self.assumptions),
            pending_extractions=list(self.pending_extractions),
        )


class ConversationStore:
    """In-memory store managing multi-turn conversation contexts."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, ConversationState] = {}

    def get_or_create(
        self,
        conversation_id: str | None = None,
        new_conversation: bool = False,
    ) -> ConversationState:
        with self._lock:
            if new_conversation or not conversation_id:
                new_id = str(uuid.uuid4())
                state = ConversationState(conversation_id=new_id)
                self._sessions[new_id] = state
                return state
            existing = self._sessions.get(conversation_id)
            if existing is None:
                existing = ConversationState(conversation_id=conversation_id)
                self._sessions[conversation_id] = existing
            return existing

    def get(self, conversation_id: str) -> ConversationState | None:
        with self._lock:
            return self._sessions.get(conversation_id)

    def delete(self, conversation_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(conversation_id, None) is not None
