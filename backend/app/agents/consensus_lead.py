"""Consensus Lead agent — Director / Orchestrator persona.

Unlike the other agents, this one emits a SYNTHESIS turn plus an embedded
`protocol` payload. The Director code (not the LLM) is the true orchestrator;
this agent only *writes* the final synthesis.
"""
from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from app.agents.base import Agent, AgentError
from app.core.security import sanitize_text
from app.schemas.handshake import AgentRole, AgentTurn, TurnKind
from app.schemas.protocol import GoldenProtocol


class ConsensusLeadAgent(Agent):
    role = AgentRole.CONSENSUS_LEAD
    prompt_file = "consensus_lead.md"

    async def synthesize(
        self,
        *,
        round_index: int,
        debate_context: str,
        debate_id: Any,  # UUID, kept as Any to avoid circular import
        prep_time_limit: int,
    ) -> tuple[AgentTurn, GoldenProtocol]:
        """Produce both the SYNTHESIS turn and the embedded GoldenProtocol."""
        user_prompt = (
            f"REQUESTED_KIND: {TurnKind.SYNTHESIS.value}\n"
            f"ROUND: {round_index}\n"
            f"PREP_TIME_LIMIT: {prep_time_limit}\n"
            "---\n"
            f"{debate_context}\n"
            "---\n"
            "Respond with JSON only including a top-level `protocol` object."
        )
        raw = await self._vertex.generate_json(
            system_instruction=self._system,
            user_prompt=user_prompt,
            temperature=0.3,
            max_output_tokens=2048,
        )
        protocol_raw = raw.pop("protocol", None)
        if not isinstance(protocol_raw, dict):
            raise AgentError("consensus_lead output missing `protocol` object")

        # Sanitize free-text in protocol.
        if "rationale" in protocol_raw:
            protocol_raw["rationale"] = sanitize_text(
                str(protocol_raw["rationale"]), max_len=1200
            ).value
        if "conceded_points" in protocol_raw and isinstance(
            protocol_raw["conceded_points"], list
        ):
            protocol_raw["conceded_points"] = [
                sanitize_text(str(p), max_len=200).value for p in protocol_raw["conceded_points"]
            ][:8]

        turn = self._validate(raw, requested_kind=TurnKind.SYNTHESIS, round_index=round_index)

        protocol_raw["debate_id"] = str(debate_id)
        protocol_raw.setdefault("sourced_turns", [])
        try:
            protocol = GoldenProtocol.model_validate(protocol_raw)
        except ValidationError as e:
            raise AgentError(f"consensus_lead produced invalid protocol: {e}") from e

        # Enforce prep_time ceiling at the validator level too.
        if protocol.prep_time_minutes > prep_time_limit:
            raise AgentError(
                f"protocol prep_time {protocol.prep_time_minutes} exceeds limit {prep_time_limit}"
            )
        for item in protocol.meal_plan:
            if item.prep_time_minutes > prep_time_limit:
                raise AgentError(
                    f"meal item '{item.name}' prep_time {item.prep_time_minutes} "
                    f"exceeds limit {prep_time_limit}"
                )
        return turn, protocol
