"""Abstract Agent base: loads a persona prompt and produces validated turns."""
from __future__ import annotations

import json
from abc import ABC
from importlib import resources
from typing import Any

from pydantic import ValidationError

from app.core.security import detect_persona_bleed, sanitize_text
from app.core.vertex_client import VertexClient
from app.schemas.handshake import AgentRole, AgentTurn, TurnKind


class AgentError(Exception):
    """Raised when an agent response fails validation or persona checks."""


class Agent(ABC):
    role: AgentRole
    prompt_file: str

    def __init__(self, vertex: VertexClient) -> None:
        self._vertex = vertex
        self._system = _load_prompt(self.prompt_file)

    async def speak(
        self,
        *,
        requested_kind: TurnKind,
        round_index: int,
        debate_context: str,
        addressed_to: AgentRole | None = None,
        temperature: float = 0.4,
    ) -> AgentTurn:
        user_prompt = _build_user_prompt(
            requested_kind=requested_kind,
            round_index=round_index,
            debate_context=debate_context,
            addressed_to=addressed_to,
        )
        raw = await self._vertex.generate_json(
            system_instruction=self._system,
            user_prompt=user_prompt,
            temperature=temperature,
        )
        return self._validate(raw, requested_kind=requested_kind, round_index=round_index)

    # ------------------------------------------------------------------ #
    def _validate(
        self,
        raw: dict[str, Any],
        *,
        requested_kind: TurnKind,
        round_index: int,
    ) -> AgentTurn:
        # Coerce role + round so misbehaving models still land in schema.
        raw.setdefault("role", self.role.value)
        raw["round"] = round_index

        # Sanitize free-text fields from the model output.
        claim = sanitize_text(str(raw.get("claim", "")), max_len=600)
        raw["claim"] = claim.value or "[redacted-empty]"
        evidence_raw = raw.get("evidence") or []
        if isinstance(evidence_raw, list):
            raw["evidence"] = [sanitize_text(str(e), max_len=200).value for e in evidence_raw][:4]

        try:
            turn = AgentTurn.model_validate(raw)
        except ValidationError as e:
            raise AgentError(f"{self.role.value} produced invalid turn: {e}") from e

        if turn.role != self.role:
            raise AgentError(
                f"role mismatch: agent={self.role.value} turn.role={turn.role.value}"
            )

        violations = detect_persona_bleed(turn)
        if violations:
            raise AgentError(f"persona bleed detected: {violations}")

        # Enforce allowed kinds per role.
        if turn.kind == TurnKind.SYNTHESIS and self.role != AgentRole.CONSENSUS_LEAD:
            raise AgentError(f"{self.role.value} cannot emit SYNTHESIS")
        return turn


def _build_user_prompt(
    *,
    requested_kind: TurnKind,
    round_index: int,
    debate_context: str,
    addressed_to: AgentRole | None,
) -> str:
    return (
        f"REQUESTED_KIND: {requested_kind.value}\n"
        f"ROUND: {round_index}\n"
        f"ADDRESSED_TO: {addressed_to.value if addressed_to else 'null'}\n"
        "---\n"
        f"{debate_context}\n"
        "---\n"
        "Respond with JSON only, matching the schema in your system lock."
    )


def _load_prompt(filename: str) -> str:
    """Load a persona prompt from the packaged `app.prompts` resources."""
    try:
        pkg = resources.files("app").joinpath("prompts").joinpath(filename)
        return pkg.read_text(encoding="utf-8")
    except (FileNotFoundError, ModuleNotFoundError) as e:
        raise AgentError(f"missing persona prompt file: {filename}") from e


# Exported for the Director so it can build debate-context blobs uniformly.
def render_debate_context(
    *,
    context_block: str,
    prior_turns_json: list[dict[str, Any]],
    extra: str = "",
) -> str:
    """Produce the shared `debate_context` string. Prior turns are embedded
    as JSON so agents cannot 'hide' free text between them."""
    head = "<debate>\n"
    head += f"{context_block}\n"
    head += "<prior_turns>\n"
    head += json.dumps(prior_turns_json, ensure_ascii=False, separators=(",", ":"))
    head += "\n</prior_turns>\n"
    if extra:
        head += f"<directive>{extra}</directive>\n"
    head += "</debate>"
    return head
