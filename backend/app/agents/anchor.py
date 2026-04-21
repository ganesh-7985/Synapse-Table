"""Behavioral Anchor agent — psychology & sustainability persona."""
from __future__ import annotations

from app.agents.base import Agent
from app.schemas.handshake import AgentRole


class AnchorAgent(Agent):
    role = AgentRole.ANCHOR
    prompt_file = "anchor.md"
