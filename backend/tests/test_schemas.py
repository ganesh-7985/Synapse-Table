"""Round-trip + rejection tests for every handshake / context / protocol model."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.context import (
    BioProfile,
    FitnessGoal,
    KitchenContext,
    Mood,
    NegotiationRequest,
    PsychContext,
)
from app.schemas.handshake import AgentRole, AgentTurn, PriorityScores, TurnKind
from app.schemas.protocol import GoldenProtocol, MealItem, SynergyScore


def _scores(**kw) -> PriorityScores:
    base = {"health": 0.5, "taste": 0.5, "ease": 0.5, "mood": 0.5}
    base.update(kw)
    return PriorityScores(**base)


class TestPriorityScores:
    def test_l2_is_zero_for_identical(self) -> None:
        a = _scores()
        assert a.l2_distance(a) == 0.0

    def test_l2_max_diff(self) -> None:
        a = _scores(health=0.0, taste=0.0, ease=0.0, mood=0.0)
        b = _scores(health=1.0, taste=1.0, ease=1.0, mood=1.0)
        assert pytest.approx(a.l2_distance(b), rel=1e-6) == 2.0

    def test_rejects_out_of_range(self) -> None:
        with pytest.raises(ValidationError):
            _scores(health=1.5)


class TestAgentTurn:
    def test_round_trip(self) -> None:
        t = AgentTurn(
            role=AgentRole.CHEF,
            kind=TurnKind.OPENING,
            round=0,
            claim="Pan-seared chicken with greens.",
            evidence=["fast", "tasty"],
            priority_scores=_scores(taste=0.9, ease=0.8, health=0.4, mood=0.5),
            confidence=0.75,
        )
        dumped = t.model_dump(mode="json")
        t2 = AgentTurn.model_validate(dumped)
        assert t2.role == t.role
        assert t2.kind == t.kind
        assert t2.claim == t.claim

    def test_rejects_oversized_claim(self) -> None:
        with pytest.raises(ValidationError):
            AgentTurn(
                role=AgentRole.CHEF,
                kind=TurnKind.OPENING,
                round=0,
                claim="x" * 601,
                priority_scores=_scores(),
                confidence=0.5,
            )

    def test_rejects_unknown_role(self) -> None:
        with pytest.raises(ValidationError):
            AgentTurn.model_validate(
                {
                    "role": "hacker",
                    "kind": "opening",
                    "round": 0,
                    "claim": "x",
                    "priority_scores": {
                        "health": 0.5,
                        "taste": 0.5,
                        "ease": 0.5,
                        "mood": 0.5,
                    },
                    "confidence": 0.5,
                }
            )

    def test_rejects_extra_fields(self) -> None:
        with pytest.raises(ValidationError):
            AgentTurn.model_validate(
                {
                    "role": "chef",
                    "kind": "opening",
                    "round": 0,
                    "claim": "x",
                    "priority_scores": {
                        "health": 0.5,
                        "taste": 0.5,
                        "ease": 0.5,
                        "mood": 0.5,
                    },
                    "confidence": 0.5,
                    "extra_hidden_field": "boom",
                }
            )


class TestContext:
    def test_bio_profile_cleans_tags(self) -> None:
        b = BioProfile(
            goal=FitnessGoal.FAT_LOSS,
            age=30,
            weight_kg=70.0,
            height_cm=170.0,
            allergies=["  Peanut ", "", "SHELLFISH"],
        )
        assert b.allergies == ["peanut", "shellfish"]

    def test_kitchen_rejects_tiny_prep(self) -> None:
        with pytest.raises(ValidationError):
            KitchenContext(inventory=[], prep_time_minutes=1)

    def test_psych_mood_enum(self) -> None:
        p = PsychContext(mood=Mood.STRESSED)
        assert p.mood == Mood.STRESSED

    def test_negotiation_request_round_trip(self) -> None:
        req = NegotiationRequest(
            session_id="demo-session-01",
            bio=BioProfile(
                goal=FitnessGoal.HYPERTROPHY, age=29, weight_kg=78.0, height_cm=178.0
            ),
            kitchen=KitchenContext(inventory=["egg"], prep_time_minutes=25),
            psych=PsychContext(mood=Mood.FOCUSED),
        )
        assert req.session_id == "demo-session-01"


class TestProtocol:
    def test_golden_protocol_validates(self) -> None:
        gp = GoldenProtocol(
            debate_id="00000000-0000-0000-0000-000000000001",
            meal_plan=[
                MealItem(
                    name="Bowl",
                    ingredients=["rice"],
                    steps=["cook rice"],
                    prep_time_minutes=15,
                    approx_calories=400,
                )
            ],
            prep_time_minutes=15,
            synergy=SynergyScore(health=70, taste=70, ease=80, mood=70),
            rationale="ok",
        )
        assert gp.meal_plan[0].name == "Bowl"

    def test_synergy_rejects_over_100(self) -> None:
        with pytest.raises(ValidationError):
            SynergyScore(health=101, taste=50, ease=50, mood=50)
