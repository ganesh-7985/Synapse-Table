"""Consensus-loop state-machine tests using a scripted FakeVertex."""
from __future__ import annotations

from typing import Any

import pytest

from app.core.config import Settings
from app.core.director import Director
from app.core.fake_vertex import FakeVertexClient
from app.schemas.context import NegotiationRequest


def _req(prep: int = 25) -> NegotiationRequest:
    return NegotiationRequest.model_validate(
        {
            "session_id": "test-session-xxx",
            "bio": {
                "goal": "hypertrophy",
                "age": 29,
                "weight_kg": 78.0,
                "height_cm": 178.0,
            },
            "kitchen": {
                "inventory": ["chicken", "spinach", "quinoa"],
                "prep_time_minutes": prep,
            },
            "psych": {"mood": "stressed", "stress_level": 4},
        }
    )


def _settings(**overrides: Any) -> Settings:
    base = {
        "app_env": "local",
        "use_fake_vertex": True,
        "gcp_project": "test-project",
        "max_debate_rounds": 3,
        "convergence_l2_threshold": 0.25,
        "conflict_l2_threshold": 0.35,
        "lead_confidence_threshold": 0.8,
    }
    base.update(overrides)
    return Settings(**base)


async def _collect(gen) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    async for ev in gen:
        out.append({"event": ev.event, "data": ev.data})
    return out


@pytest.mark.asyncio
class TestConsensusFlow:
    async def test_full_flow_visits_all_phases(self) -> None:
        d = Director(_settings(), FakeVertexClient())
        events = await _collect(d.run(_req()))
        phase_labels = [e["data"]["label"] for e in events if e["event"] == "phase"]
        assert phase_labels[0] == "opening"
        assert any(lbl in {"conflict", "conflict_skipped"} for lbl in phase_labels)
        assert "mediation" in phase_labels
        assert "synthesis" in phase_labels

    async def test_emits_protocol_and_completion(self) -> None:
        d = Director(_settings(), FakeVertexClient())
        events = await _collect(d.run(_req(prep=20)))
        kinds = [e["event"] for e in events]
        assert "protocol" in kinds
        assert kinds[-1] == "debate_completed"

        protocol_ev = next(e for e in events if e["event"] == "protocol")
        p = protocol_ev["data"]["protocol"]
        assert p["prep_time_minutes"] <= 20
        for m in p["meal_plan"]:
            assert m["prep_time_minutes"] <= 20

    async def test_turn_events_ordered_by_round(self) -> None:
        d = Director(_settings(), FakeVertexClient())
        events = await _collect(d.run(_req()))
        turn_rounds = [e["data"]["turn"]["round"] for e in events if e["event"] == "turn"]
        # Rounds must be non-decreasing.
        assert turn_rounds == sorted(turn_rounds)
        # At least one turn per round 0, 2, 3 (round 1 skipped when scores converge).
        assert 0 in turn_rounds and 2 in turn_rounds and 3 in turn_rounds


@pytest.mark.asyncio
class TestConflictDetection:
    async def test_divergent_openings_trigger_rebuttals(self) -> None:
        """When Pathologist and Chef openings diverge above the threshold, the
        Director must issue targeted REBUTTAL turns."""
        queue = [
            _opening("pathologist", health=0.95, taste=0.2, ease=0.3, mood=0.3),
            _opening("chef", health=0.2, taste=0.95, ease=0.9, mood=0.5),
            _opening("anchor", health=0.5, taste=0.6, ease=0.7, mood=0.9),
            # round 1 rebuttals
            _turn("pathologist", kind="rebuttal", health=0.9, taste=0.3, ease=0.4, mood=0.4),
            _turn("chef", kind="rebuttal", health=0.3, taste=0.9, ease=0.85, mood=0.5),
            # round 2 anchor + concessions
            _turn("anchor", kind="proposal", health=0.6, taste=0.7, ease=0.7, mood=0.85),
            _turn("pathologist", kind="concession", health=0.75, taste=0.5, ease=0.55, mood=0.5),
            _turn("chef", kind="concession", health=0.55, taste=0.8, ease=0.8, mood=0.55),
        ]
        # Synthesis
        queue.append(_synthesis(prep_limit=25))

        d = Director(_settings(), FakeVertexClient(queue=queue))
        events = await _collect(d.run(_req()))
        rebuttal_turns = [
            e for e in events if e["event"] == "turn" and e["data"]["turn"]["kind"] == "rebuttal"
        ]
        assert len(rebuttal_turns) == 2

    async def test_convergent_openings_skip_rebuttals(self) -> None:
        queue = [
            _opening("pathologist", health=0.7, taste=0.6, ease=0.6, mood=0.6),
            _opening("chef", health=0.6, taste=0.75, ease=0.7, mood=0.6),
            _opening("anchor", health=0.6, taste=0.7, ease=0.7, mood=0.85),
            # No rebuttals expected; go straight to mediation.
            _turn("anchor", kind="proposal", health=0.6, taste=0.7, ease=0.75, mood=0.85),
            _turn("pathologist", kind="proposal", health=0.7, taste=0.65, ease=0.65, mood=0.65),
            _turn("chef", kind="proposal", health=0.6, taste=0.75, ease=0.7, mood=0.65),
            _synthesis(prep_limit=25),
        ]
        d = Director(_settings(), FakeVertexClient(queue=queue))
        events = await _collect(d.run(_req()))
        rebuttal_turns = [
            e for e in events if e["event"] == "turn" and e["data"]["turn"]["kind"] == "rebuttal"
        ]
        assert rebuttal_turns == []
        skipped = [
            e
            for e in events
            if e["event"] == "phase" and e["data"].get("label") == "conflict_skipped"
        ]
        assert skipped


@pytest.mark.asyncio
class TestDeadlock:
    async def test_persistent_divergence_marks_deadlock(self) -> None:
        queue = [
            _opening("pathologist", health=0.95, taste=0.1, ease=0.2, mood=0.2),
            _opening("chef", health=0.1, taste=0.95, ease=0.9, mood=0.5),
            _opening("anchor", health=0.5, taste=0.6, ease=0.7, mood=0.9),
            _turn("pathologist", kind="rebuttal", health=0.95, taste=0.1, ease=0.2, mood=0.2),
            _turn("chef", kind="rebuttal", health=0.1, taste=0.95, ease=0.9, mood=0.5),
            _turn("anchor", kind="proposal", health=0.5, taste=0.6, ease=0.7, mood=0.9),
            # Neither concedes meaningfully.
            _turn("pathologist", kind="concession", health=0.9, taste=0.15, ease=0.2, mood=0.25),
            _turn("chef", kind="concession", health=0.15, taste=0.9, ease=0.85, mood=0.5),
            _synthesis(prep_limit=25),
        ]
        d = Director(_settings(), FakeVertexClient(queue=queue))
        events = await _collect(d.run(_req()))
        completion = next(e for e in events if e["event"] == "debate_completed")
        assert completion["data"]["deadlocked"] is True
        # Protocol still emitted best-effort.
        assert any(e["event"] == "protocol" for e in events)


@pytest.mark.asyncio
class TestPrepTimeEnforcement:
    async def test_synthesis_exceeding_limit_raises(self) -> None:
        """If the Lead returns a protocol whose prep exceeds the user's cap,
        the synthesis step must raise (rather than silently exceed)."""
        queue = [
            _opening("pathologist"),
            _opening("chef"),
            _opening("anchor"),
            _turn("anchor", kind="proposal"),
            _turn("pathologist", kind="concession"),
            _turn("chef", kind="concession"),
            # Synthesis that violates limit.
            _synthesis(prep_limit=25, actual_prep=60),
        ]
        d = Director(_settings(), FakeVertexClient(queue=queue))
        # The director should surface the error via the async generator.
        with pytest.raises(Exception) as excinfo:
            await _collect(d.run(_req(prep=25)))
        assert "prep_time" in str(excinfo.value).lower()


# ---------------------------------------------------------------------- #
# Helpers
# ---------------------------------------------------------------------- #
def _opening(role: str, **scores: float) -> dict[str, Any]:
    return _turn(role, kind="opening", **scores)


def _turn(role: str, *, kind: str = "opening", **scores: float) -> dict[str, Any]:
    defaults = {"health": 0.5, "taste": 0.5, "ease": 0.5, "mood": 0.5}
    defaults.update(scores)
    return {
        "role": role,
        "kind": kind,
        "addressed_to": None,
        "claim": f"{role} {kind} claim",
        "evidence": ["e"],
        "priority_scores": defaults,
        "confidence": 0.7,
    }


def _synthesis(*, prep_limit: int, actual_prep: int | None = None) -> dict[str, Any]:
    prep = actual_prep if actual_prep is not None else min(prep_limit, 20)
    return {
        "role": "consensus_lead",
        "kind": "synthesis",
        "addressed_to": None,
        "claim": "Synthesized plan.",
        "evidence": ["patho glucose", "chef speed", "anchor mood"],
        "priority_scores": {"health": 0.75, "taste": 0.7, "ease": 0.8, "mood": 0.75},
        "confidence": 0.85,
        "protocol": {
            "meal_plan": [
                {
                    "name": "Test bowl",
                    "ingredients": ["chicken", "spinach"],
                    "steps": ["sear", "plate"],
                    "prep_time_minutes": prep,
                    "approx_calories": 500,
                    "macros": {"protein_g": 40.0, "carbs_g": 30.0, "fat_g": 15.0},
                }
            ],
            "prep_time_minutes": prep,
            "synergy": {"health": 78, "taste": 72, "ease": 80, "mood": 76},
            "rationale": "balanced",
            "conceded_points": ["chef on starch", "patho on olive oil"],
            "sourced_turns": [],
        },
    }
