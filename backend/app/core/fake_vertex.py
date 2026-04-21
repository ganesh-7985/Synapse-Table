"""Deterministic in-memory Vertex client for tests and offline dev.

Matches the :class:`VertexClient` protocol. Returns scripted JSON turns based
on simple heuristics about which agent role is being called and which round.
"""
from __future__ import annotations

import re
from typing import Any


class FakeVertexClient:
    """Scripted responses. Caller can override `queue` to inject fixtures."""

    def __init__(self, queue: list[dict[str, Any]] | None = None) -> None:
        self.queue: list[dict[str, Any]] = list(queue or [])
        self.calls: list[tuple[str, str]] = []

    async def generate_json(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        temperature: float = 0.4,
        max_output_tokens: int = 1024,
    ) -> dict[str, Any]:
        self.calls.append((system_instruction[:80], user_prompt[:120]))
        if self.queue:
            return self.queue.pop(0)
        return self._heuristic(system_instruction, user_prompt)

    # ------------------------------------------------------------------ #
    # Fallback heuristic so a Director run works end-to-end with no queue.
    # ------------------------------------------------------------------ #
    def _heuristic(self, system_instruction: str, user_prompt: str) -> dict[str, Any]:
        role = self._detect_role(system_instruction)
        kind = self._detect_kind(user_prompt)

        if role == "consensus_lead" and kind == "synthesis":
            return _synthesis_payload(user_prompt)

        base = {
            "role": role,
            "kind": kind,
            "addressed_to": None,
            "claim": f"[fake {role}] position on {kind}.",
            "evidence": ["deterministic stub"],
            "priority_scores": _default_scores(role),
            "confidence": 0.7,
        }
        return base

    @staticmethod
    def _detect_role(system_instruction: str) -> str:
        # Key off the unique 'You are THE …' line to avoid picking up roles
        # mentioned in the CHARACTER LOCK section of every persona.
        s = system_instruction.lower()
        if "you are the pathologist" in s:
            return "pathologist"
        if "you are the executive chef" in s:
            return "chef"
        if "you are the behavioral anchor" in s:
            return "anchor"
        if "you are the consensus lead" in s:
            return "consensus_lead"
        return "consensus_lead"

    @staticmethod
    def _detect_kind(user_prompt: str) -> str:
        m = re.search(r"REQUESTED_KIND:\s*(\w+)", user_prompt)
        return m.group(1).lower() if m else "opening"


def _default_scores(role: str) -> dict[str, float]:
    if role == "pathologist":
        return {"health": 0.9, "taste": 0.4, "ease": 0.5, "mood": 0.4}
    if role == "chef":
        return {"health": 0.4, "taste": 0.9, "ease": 0.8, "mood": 0.5}
    if role == "anchor":
        return {"health": 0.5, "taste": 0.6, "ease": 0.7, "mood": 0.9}
    return {"health": 0.7, "taste": 0.7, "ease": 0.7, "mood": 0.7}


def _synthesis_payload(user_prompt: str) -> dict[str, Any]:
    m = re.search(r"PREP_TIME_LIMIT:\s*(\d+)", user_prompt)
    limit = int(m.group(1)) if m else 30
    prep = min(limit, 20)
    return {
        "role": "consensus_lead",
        "kind": "synthesis",
        "addressed_to": None,
        "claim": "Balanced protein-forward bowl prioritizing glucose stability and mood.",
        "evidence": [
            "Pathologist opened with glucose-stability priority",
            "Chef proposed a fast stir-fry",
            "Anchor flagged high stress — keep prep minimal",
        ],
        "priority_scores": {"health": 0.75, "taste": 0.7, "ease": 0.8, "mood": 0.75},
        "confidence": 0.82,
        "protocol": {
            "meal_plan": [
                {
                    "name": "Chicken & greens power bowl",
                    "ingredients": ["chicken breast", "spinach", "olive oil", "lemon", "quinoa"],
                    "steps": [
                        "Cook quinoa.",
                        "Sear sliced chicken in olive oil, 6 min.",
                        "Wilt spinach, finish with lemon.",
                        "Plate over quinoa.",
                    ],
                    "prep_time_minutes": prep,
                    "approx_calories": 520,
                    "macros": {"protein_g": 42.0, "carbs_g": 38.0, "fat_g": 18.0},
                }
            ],
            "prep_time_minutes": prep,
            "synergy": {"health": 82, "taste": 74, "ease": 80, "mood": 78},
            "rationale": (
                "Honors the Pathologist's glucose-stability priority via "
                "lean protein + fibrous greens; respects the Chef's flavor "
                "bar with lemon and sear; and protects the user's stress "
                "state by keeping total prep under the declared limit."
            ),
            "conceded_points": [
                "Chef conceded on heavier starches given goal=fat_loss",
                "Pathologist conceded on a small olive-oil allowance for palatability",
            ],
            "sourced_turns": [],
        },
    }
