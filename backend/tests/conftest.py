"""Shared fixtures. Forces a hermetic environment (no GCP) for every test."""
from __future__ import annotations

import os
from typing import Any

import pytest

# Ensure settings pick up a predictable env *before* anything imports config.
os.environ.setdefault("APP_ENV", "local")
os.environ.setdefault("USE_FAKE_VERTEX", "1")
os.environ.setdefault("GCP_PROJECT", "test-project")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:5173")


@pytest.fixture
def sample_request_payload() -> dict[str, Any]:
    return {
        "session_id": "demo-session-01",
        "bio": {
            "goal": "hypertrophy",
            "age": 29,
            "weight_kg": 78.0,
            "height_cm": 178.0,
            "conditions": [],
            "allergies": ["peanut"],
        },
        "kitchen": {
            "inventory": ["chicken breast", "spinach", "olive oil", "quinoa", "lemon"],
            "prep_time_minutes": 25,
            "skill_level": 3,
        },
        "psych": {
            "mood": "stressed",
            "stress_level": 4,
            "note": "long day, low energy",
        },
    }


@pytest.fixture
def settings():
    from app.core.config import Settings, get_settings

    get_settings.cache_clear()  # type: ignore[attr-defined]
    s = Settings()
    return s


@pytest.fixture
def fake_vertex():
    from app.core.fake_vertex import FakeVertexClient

    return FakeVertexClient()


@pytest.fixture(autouse=True)
def reset_sse_starlette_appstatus():
    from sse_starlette.sse import AppStatus

    AppStatus.should_exit_event = None
