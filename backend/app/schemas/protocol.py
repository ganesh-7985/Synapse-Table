"""Final 'Golden Protocol' output schema."""
from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MealItem(BaseModel):
    """One concrete meal / dish in the final plan."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1, max_length=120)
    ingredients: list[str] = Field(min_length=1, max_length=20)
    steps: list[str] = Field(min_length=1, max_length=12)
    prep_time_minutes: int = Field(ge=1, le=240)
    approx_calories: int = Field(ge=0, le=3000)
    macros: dict[str, float] = Field(default_factory=dict)


class SynergyScore(BaseModel):
    """0-100 on each axis, rendered by the frontend's Synergy Gauge."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    health: int = Field(ge=0, le=100)
    taste: int = Field(ge=0, le=100)
    ease: int = Field(ge=0, le=100)
    mood: int = Field(ge=0, le=100)


class GoldenProtocol(BaseModel):
    """The final synthesized recommendation."""

    model_config = ConfigDict(extra="forbid")

    debate_id: UUID
    meal_plan: list[MealItem] = Field(min_length=1, max_length=5)
    prep_time_minutes: int = Field(ge=1, le=240)
    synergy: SynergyScore
    rationale: str = Field(min_length=1, max_length=1200)
    conceded_points: list[str] = Field(default_factory=list, max_length=8)
    sourced_turns: list[UUID] = Field(default_factory=list, max_length=20)
