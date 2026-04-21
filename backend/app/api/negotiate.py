"""POST /negotiate (SSE) and GET /debates/{id}."""
from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from slowapi.util import get_remote_address
from sse_starlette.sse import EventSourceResponse

from app.core.config import get_settings
from app.core.director import Director, DirectorEvent
from app.core.firestore_client import FirestoreClient, build_firestore_client
from app.core.vertex_client import VertexClient, build_vertex_client
from app.schemas.context import NegotiationRequest
from app.schemas.handshake import AgentTurn, DebateState
from app.schemas.protocol import GoldenProtocol

log = logging.getLogger("synapse.api")

router = APIRouter()


def _vertex() -> VertexClient:
    return build_vertex_client(get_settings())


def _firestore() -> FirestoreClient:
    return build_firestore_client(get_settings())


@router.post("/negotiate", tags=["negotiate"])
async def negotiate(
    payload: NegotiationRequest,
    request: Request,
) -> EventSourceResponse:
    """Stream the multi-agent debate back as Server-Sent Events.

    Event types: ``turn``, ``phase``, ``protocol``, ``error``, ``debate_started``,
    ``debate_completed``. Each payload is a JSON object in ``data:``.

    Per-IP rate limiting is applied via the app-scoped ``slowapi`` limiter
    resolved from ``request.app.state`` so this module avoids a hard
    dependency on ``app.main`` (which would be a circular import).
    """
    _check_rate_limit(request)
    settings = get_settings()
    vertex = _vertex()
    fs = _firestore()
    director = Director(settings, vertex)

    async def stream() -> AsyncIterator[dict[str, str]]:
        debate_id: UUID | None = None
        try:
            async for ev in director.run(payload):
                if await request.is_disconnected():
                    log.info("client disconnected; aborting debate")
                    return

                # Side-effects: persistence.
                await _persist(ev, fs, payload, state_holder={"id": debate_id})

                if ev.event == "debate_started":
                    debate_id = UUID(ev.data["debate_id"])

                yield {
                    "event": ev.event,
                    "data": json.dumps(ev.data, ensure_ascii=False),
                }
        except Exception as e:
            log.exception("director failure", extra={"debate_id": str(debate_id)})
            yield {"event": "error", "data": json.dumps({"message": str(e)})}

    return EventSourceResponse(stream(), ping=15)


@router.get("/debates/{debate_id}", tags=["negotiate"])
async def get_debate(debate_id: UUID) -> dict:
    fs = _firestore()
    doc = await fs.get_debate(debate_id)
    if not doc:
        raise HTTPException(status_code=404, detail="debate not found")
    return doc


def _check_rate_limit(request: Request) -> None:
    """Invoke the app-scoped slowapi limiter. Raises ``RateLimitExceeded``
    (handled by the registered exception handler) when the bucket is empty."""
    from limits import parse
    from slowapi.errors import RateLimitExceeded  # local import; small module

    limiter = getattr(request.app.state, "limiter", None)
    if limiter is None:  # dev/test path: limiter not installed
        return
    limit = parse(get_settings().per_ip_rate_limit)
    key = get_remote_address(request)
    if not limiter.limiter.hit(limit, key, "negotiate"):
        raise RateLimitExceeded(limit)


async def _persist(
    ev: DirectorEvent,
    fs: FirestoreClient,
    payload: NegotiationRequest,
    state_holder: dict,
) -> None:
    """Mirror Director events into Firestore."""
    if ev.event == "debate_started":
        debate_id = UUID(ev.data["debate_id"])
        state_holder["id"] = debate_id
        state = DebateState(debate_id=debate_id, session_id=payload.session_id)
        await fs.create_debate(state, context=payload.model_dump(mode="json"))
    elif ev.event == "turn":
        debate_id = state_holder.get("id")
        if debate_id is None:
            return
        turn = AgentTurn.model_validate(ev.data["turn"])
        await fs.append_turn(debate_id, turn)
    elif ev.event == "protocol":
        debate_id = state_holder.get("id")
        if debate_id is None:
            return
        protocol = GoldenProtocol.model_validate(ev.data["protocol"])
        await fs.finalize(debate_id, protocol)
