"""Pathologist agent — clinical science persona."""
from __future__ import annotations

from app.agents.base import Agent
from app.schemas.handshake import AgentRole


class PathologistAgent(Agent):
    role = AgentRole.PATHOLOGIST
    prompt_file = "pathologist.md"
