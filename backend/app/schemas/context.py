"""User-supplied context schemas. Strictly bounded to reduce prompt-injection surface."""
from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class FitnessGoal(StrEnum):
    HYPERTROPHY = "hypertrophy"
    FAT_LOSS = "fat_loss"
    FOCUS = "focus"
    ENDURANCE = "endurance"
    MAINTENANCE = "maintenance"
    RECOVERY = "recovery"


class Mood(StrEnum):
    STRESSED = "stressed"
    TIRED = "tired"
    CELEBRATORY = "celebratory"
    FOCUSED = "focused"
    NEUTRAL = "neutral"
    ANXIOUS = "anxious"


class BioProfile(BaseModel):
    """Biological + health-goal context."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    goal: FitnessGoal
    age: int = Field(ge=12, le=100)
    weight_kg: float = Field(ge=25.0, le=250.0)
    height_cm: float = Field(ge=100.0, le=230.0)
    # Optional clinical flags; bounded free-tags to prevent abuse.
    conditions: list[str] = Field(default_factory=list, max_length=6)
    allergies: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("conditions", "allergies")
    @classmethod
    def _clean_tags(cls, v: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in v:
            s = (item or "").strip().lower()
            if not s:
                continue
            if len(s) > 40:
                raise ValueError("tag too long")
            cleaned.append(s)
        return cleaned


class KitchenContext(BaseModel):
    """Inventory + time-budget context."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    inventory: list[str] = Field(default_factory=list, max_length=30)
    prep_time_minutes: int = Field(ge=5, le=240)
    skill_level: int = Field(default=2, ge=1, le=5)

    @field_validator("inventory")
    @classmethod
    def _clean_inventory(cls, v: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in v:
            s = (item or "").strip().lower()
            if not s:
                continue
            if len(s) > 40:
                raise ValueError("inventory item too long")
            cleaned.append(s)
        return cleaned


class PsychContext(BaseModel):
    """Mood + sustainability context."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    mood: Mood
    stress_level: int = Field(default=3, ge=1, le=5)
    # Short free-text note, sanitized upstream.
    note: str = Field(default="", max_length=240)


class NegotiationRequest(BaseModel):
    """Top-level request payload to POST /negotiate."""

    model_config = ConfigDict(extra="forbid")

    bio: BioProfile
    kitchen: KitchenContext
    psych: PsychContext
    session_id: str = Field(min_length=8, max_length=128)
