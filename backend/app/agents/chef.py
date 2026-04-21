"""Executive Chef agent — culinary utility persona."""
from __future__ import annotations

from app.agents.base import Agent
from app.schemas.handshake import AgentRole


class ChefAgent(Agent):
    role = AgentRole.CHEF
    prompt_file = "chef.md"
