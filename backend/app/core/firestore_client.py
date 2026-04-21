"""Async Firestore wrapper for debate + protocol persistence.

Uses `google-cloud-firestore`'s AsyncClient. Lazy-imported so tests can run
without the dependency being available.
"""
from __future__ import annotations

from typing import Any, Protocol
from uuid import UUID

from app.core.config import Settings
from app.schemas.handshake import AgentTurn, DebateState
from app.schemas.protocol import GoldenProtocol


class FirestoreClient(Protocol):
    async def create_debate(self, state: DebateState, *, context: dict[str, Any]) -> None: ...
    async def append_turn(self, debate_id: UUID, turn: AgentTurn) -> None: ...
    async def finalize(self, debate_id: UUID, protocol: GoldenProtocol) -> None: ...
    async def get_debate(self, debate_id: UUID) -> dict[str, Any] | None: ...


class RealFirestoreClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Any | None = None

    def _db(self) -> Any:
        if self._client is None:
            from google.cloud.firestore import AsyncClient  # type: ignore

            self._client = AsyncClient(project=self._settings.gcp_project)
        return self._client

    async def create_debate(self, state: DebateState, *, context: dict[str, Any]) -> None:
        doc = self._db().collection("debates").document(str(state.debate_id))
        await doc.set(
            {
                "meta": {
                    "session_id": state.session_id,
                    "status": "in_progress",
                    "round": state.round,
                },
                "context": context,
                "protocol": None,
            }
        )

    async def append_turn(self, debate_id: UUID, turn: AgentTurn) -> None:
        doc = (
            self._db()
            .collection("debates")
            .document(str(debate_id))
            .collection("turns")
            .document(str(turn.turn_id))
        )
        await doc.set(turn.model_dump(mode="json"))

    async def finalize(self, debate_id: UUID, protocol: GoldenProtocol) -> None:
        doc = self._db().collection("debates").document(str(debate_id))
        await doc.update(
            {
                "protocol": protocol.model_dump(mode="json"),
                "meta.status": "completed",
            }
        )

    async def get_debate(self, debate_id: UUID) -> dict[str, Any] | None:
        doc = await self._db().collection("debates").document(str(debate_id)).get()
        return doc.to_dict() if doc.exists else None


class InMemoryFirestoreClient:
    """Non-persistent stand-in used when APP_ENV=local without GCP creds."""

    def __init__(self) -> None:
        self._debates: dict[str, dict[str, Any]] = {}

    async def create_debate(self, state: DebateState, *, context: dict[str, Any]) -> None:
        self._debates[str(state.debate_id)] = {
            "meta": {
                "session_id": state.session_id,
                "status": "in_progress",
                "round": state.round,
            },
            "context": context,
            "turns": [],
            "protocol": None,
        }

    async def append_turn(self, debate_id: UUID, turn: AgentTurn) -> None:
        d = self._debates.setdefault(str(debate_id), {"turns": []})
        d.setdefault("turns", []).append(turn.model_dump(mode="json"))

    async def finalize(self, debate_id: UUID, protocol: GoldenProtocol) -> None:
        d = self._debates.setdefault(str(debate_id), {})
        d["protocol"] = protocol.model_dump(mode="json")
        d.setdefault("meta", {})["status"] = "completed"

    async def get_debate(self, debate_id: UUID) -> dict[str, Any] | None:
        return self._debates.get(str(debate_id))


def build_firestore_client(settings: Settings) -> FirestoreClient:
    if settings.app_env == "local" or settings.use_fake_vertex:
        return InMemoryFirestoreClient()
    return RealFirestoreClient(settings)
