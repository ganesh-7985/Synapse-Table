"""The Director — the deterministic multi-agent consensus loop.

Flow (plan §2):
    round 0  OPENING     Pathologist → Chef → Anchor (each emits an opening turn)
    round 1  CONFLICT    Director detects Pathologist↔Chef priority divergence
                         (L2 > conflict_threshold) → requests targeted REBUTTALS.
    round 2  MEDIATION   Anchor grounds; Chef & Pathologist each emit a
                         CONCESSION or PROPOSAL.
    round 3  SYNTHESIS   Consensus Lead emits a single SYNTHESIS turn with an
                         embedded GoldenProtocol (schema-validated, prep-time-capped).

Termination: early if L2(Pathologist, Chef) < convergence_threshold after the
Anchor round OR Lead confidence >= lead_threshold. Otherwise at MAX_ROUNDS.
"""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from typing import Any

from app.agents import AnchorAgent, ChefAgent, ConsensusLeadAgent, PathologistAgent
from app.agents.base import render_debate_context
from app.core.config import Settings
from app.core.security import sanitize_text, wrap_untrusted
from app.core.vertex_client import VertexClient
from app.schemas.context import NegotiationRequest
from app.schemas.handshake import AgentRole, DebateState, TurnKind

log = logging.getLogger("synapse.director")


class DirectorEvent:
    """Tagged union of events streamed out of :meth:`Director.run`."""

    __slots__ = ("data", "event")

    def __init__(self, event: str, data: dict[str, Any]) -> None:
        self.event = event
        self.data = data

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"DirectorEvent({self.event!r}, {self.data!r})"


class Director:
    def __init__(self, settings: Settings, vertex: VertexClient) -> None:
        self._settings = settings
        self._vertex = vertex
        self.pathologist = PathologistAgent(vertex)
        self.chef = ChefAgent(vertex)
        self.anchor = AnchorAgent(vertex)
        self.lead = ConsensusLeadAgent(vertex)

    # ------------------------------------------------------------------ #
    async def run(self, request: NegotiationRequest) -> AsyncIterator[DirectorEvent]:
        """Run the debate; yield :class:`DirectorEvent` instances.

        Emits:
            event="turn"     → {"turn": AgentTurn.model_dump(mode="json")}
            event="phase"    → {"round": int, "label": str}
            event="protocol" → {"protocol": GoldenProtocol.model_dump(mode="json")}
            event="error"    → {"message": str}
        """
        state = DebateState(session_id=request.session_id)
        context_block = _render_context_block(request)

        yield DirectorEvent("debate_started", {"debate_id": str(state.debate_id)})

        # ---------- round 0: OPENING ----------
        state.round = 0
        yield DirectorEvent("phase", {"round": 0, "label": "opening"})
        for agent, role in (
            (self.pathologist, AgentRole.PATHOLOGIST),
            (self.chef, AgentRole.CHEF),
            (self.anchor, AgentRole.ANCHOR),
        ):
            turn = await agent.speak(
                requested_kind=TurnKind.OPENING,
                round_index=0,
                debate_context=render_debate_context(
                    context_block=context_block,
                    prior_turns_json=[t.model_dump(mode="json") for t in state.turns],
                ),
            )
            assert turn.role == role
            state.append(turn)
            yield DirectorEvent("turn", {"turn": turn.model_dump(mode="json")})

        # ---------- round 1: CONFLICT / REBUTTALS ----------
        state.round = 1
        yield DirectorEvent("phase", {"round": 1, "label": "conflict"})
        patho_open = state.last_by(AgentRole.PATHOLOGIST)
        chef_open = state.last_by(AgentRole.CHEF)
        assert patho_open and chef_open
        divergence = patho_open.priority_scores.l2_distance(chef_open.priority_scores)
        log.info("director.divergence", extra={"l2": divergence})

        if divergence > self._settings.conflict_l2_threshold:
            for agent, target in (
                (self.pathologist, AgentRole.CHEF),
                (self.chef, AgentRole.PATHOLOGIST),
            ):
                turn = await agent.speak(
                    requested_kind=TurnKind.REBUTTAL,
                    round_index=1,
                    addressed_to=target,
                    debate_context=render_debate_context(
                        context_block=context_block,
                        prior_turns_json=[t.model_dump(mode="json") for t in state.turns],
                        extra=(
                            f"Priority-score divergence with {target.value} is "
                            f"{divergence:.2f} (threshold "
                            f"{self._settings.conflict_l2_threshold}). Rebut."
                        ),
                    ),
                )
                state.append(turn)
                yield DirectorEvent("turn", {"turn": turn.model_dump(mode="json")})
        else:
            yield DirectorEvent(
                "phase", {"round": 1, "label": "conflict_skipped", "l2": divergence}
            )

        # ---------- round 2: MEDIATION ----------
        state.round = 2
        yield DirectorEvent("phase", {"round": 2, "label": "mediation"})
        anchor_turn = await self.anchor.speak(
            requested_kind=TurnKind.PROPOSAL,
            round_index=2,
            debate_context=render_debate_context(
                context_block=context_block,
                prior_turns_json=[t.model_dump(mode="json") for t in state.turns],
                extra="Ground the panel; name the emotional tension; propose a middle path.",
            ),
        )
        state.append(anchor_turn)
        yield DirectorEvent("turn", {"turn": anchor_turn.model_dump(mode="json")})

        for agent in (self.pathologist, self.chef):
            kind = TurnKind.CONCESSION if divergence > 0.15 else TurnKind.PROPOSAL
            turn = await agent.speak(
                requested_kind=kind,
                round_index=2,
                debate_context=render_debate_context(
                    context_block=context_block,
                    prior_turns_json=[t.model_dump(mode="json") for t in state.turns],
                    extra=f"Yield or propose given Anchor's mediation. Kind={kind.value}.",
                ),
            )
            state.append(turn)
            yield DirectorEvent("turn", {"turn": turn.model_dump(mode="json")})

        # ---------- convergence check ----------
        patho_last = state.last_by(AgentRole.PATHOLOGIST)
        chef_last = state.last_by(AgentRole.CHEF)
        assert patho_last and chef_last
        post_divergence = patho_last.priority_scores.l2_distance(chef_last.priority_scores)
        if post_divergence < self._settings.convergence_l2_threshold:
            state.converged = True
        else:
            state.deadlocked = post_divergence >= self._settings.conflict_l2_threshold
        yield DirectorEvent(
            "phase",
            {
                "round": 2,
                "label": "post_mediation",
                "l2": post_divergence,
                "converged": state.converged,
                "deadlocked": state.deadlocked,
            },
        )

        # ---------- round 3: SYNTHESIS ----------
        state.round = 3
        yield DirectorEvent("phase", {"round": 3, "label": "synthesis"})
        lead_turn, protocol = await self.lead.synthesize(
            round_index=3,
            debate_context=render_debate_context(
                context_block=context_block,
                prior_turns_json=[t.model_dump(mode="json") for t in state.turns],
                extra=(
                    f"Convergence L2={post_divergence:.2f} "
                    f"(deadlocked={state.deadlocked}). "
                    f"Produce a best-effort protocol within "
                    f"{request.kitchen.prep_time_minutes} minutes."
                ),
            ),
            debate_id=state.debate_id,
            prep_time_limit=request.kitchen.prep_time_minutes,
        )
        state.append(lead_turn)
        # Always stamp the real debate_id.
        protocol = protocol.model_copy(update={"debate_id": state.debate_id})
        yield DirectorEvent("turn", {"turn": lead_turn.model_dump(mode="json")})
        yield DirectorEvent("protocol", {"protocol": protocol.model_dump(mode="json")})

        yield DirectorEvent(
            "debate_completed",
            {
                "debate_id": str(state.debate_id),
                "converged": state.converged,
                "deadlocked": state.deadlocked,
                "rounds": state.round + 1,
            },
        )


def _render_context_block(request: NegotiationRequest) -> str:
    """Render Bio/Kitchen/Psych contexts as trust-tagged XML-ish blocks."""
    bio = request.bio.model_dump(mode="json")
    kitchen = request.kitchen.model_dump(mode="json")
    psych = request.psych.model_dump(mode="json")
    # Free-text `psych.note` gets wrapped + sanitized.
    note_clean = sanitize_text(psych.get("note", ""), max_len=240).value
    psych["note"] = note_clean
    import json as _json

    def _wrap(label: str, obj: dict[str, Any]) -> str:
        return wrap_untrusted(label, _json.dumps(obj, ensure_ascii=False))

    return (
        _wrap("bio_profile", bio) + "\n" + _wrap("kitchen_context", kitchen) + "\n"
        + _wrap("psych_context", psych)
    )
