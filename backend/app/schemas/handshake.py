"""Agent-to-agent handshake schemas. No free-form text between agents."""
from __future__ import annotations

import math
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class AgentRole(StrEnum):
    PATHOLOGIST = "pathologist"
    CHEF = "chef"
    ANCHOR = "anchor"
    CONSENSUS_LEAD = "consensus_lead"


class TurnKind(StrEnum):
    OPENING = "opening"
    REBUTTAL = "rebuttal"
    CONCESSION = "concession"
    PROPOSAL = "proposal"
    VETO = "veto"
    SYNTHESIS = "synthesis"


class PriorityScores(BaseModel):
    """Each agent normalizes how much it currently weights each axis."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    health: float = Field(ge=0.0, le=1.0)
    taste: float = Field(ge=0.0, le=1.0)
    ease: float = Field(ge=0.0, le=1.0)
    mood: float = Field(ge=0.0, le=1.0)

    def vector(self) -> tuple[float, float, float, float]:
        return (self.health, self.taste, self.ease, self.mood)

    def l2_distance(self, other: PriorityScores) -> float:
        return math.sqrt(
            sum((a - b) ** 2 for a, b in zip(self.vector(), other.vector(), strict=True))
        )


class AgentTurn(BaseModel):
    """A single validated utterance in the debate."""

    model_config = ConfigDict(extra="forbid")

    turn_id: UUID = Field(default_factory=uuid4)
    role: AgentRole
    kind: TurnKind
    addressed_to: AgentRole | None = None
    round: int = Field(ge=0, le=10)
    claim: str = Field(min_length=1, max_length=600)
    evidence: list[str] = Field(default_factory=list, max_length=4)
    priority_scores: PriorityScores
    confidence: float = Field(ge=0.0, le=1.0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DebateState(BaseModel):
    """Mutable orchestration state maintained by the Director."""

    model_config = ConfigDict(extra="forbid")

    debate_id: UUID = Field(default_factory=uuid4)
    session_id: str
    turns: list[AgentTurn] = Field(default_factory=list)
    round: int = 0
    deadlocked: bool = False
    converged: bool = False

    def append(self, turn: AgentTurn) -> None:
        self.turns.append(turn)

    def last_by(self, role: AgentRole) -> AgentTurn | None:
        for t in reversed(self.turns):
            if t.role == role:
                return t
        return None
