"""Agent personas."""

from app.agents.anchor import AnchorAgent
from app.agents.base import Agent
from app.agents.chef import ChefAgent
from app.agents.consensus_lead import ConsensusLeadAgent
from app.agents.pathologist import PathologistAgent

__all__ = ["Agent", "AnchorAgent", "ChefAgent", "ConsensusLeadAgent", "PathologistAgent"]
