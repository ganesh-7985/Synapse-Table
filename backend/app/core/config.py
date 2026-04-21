"""Centralized 12-factor configuration via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Immutable runtime settings resolved from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["local", "staging", "prod"] = "local"
    log_level: str = "INFO"

    # GCP
    gcp_project: str = "synapse-local"
    vertex_location: str = "asia-south1"
    gemini_model_id: str = "gemini-2.5-pro"

    # Gemini API key (for local dev without gcloud; leave blank to use Vertex AI)
    gemini_api_key: str = ""

    # CORS
    cors_allowed_origins: str = "http://localhost:5173"

    # Auth seam
    auth_mode: Literal["anonymous", "firebase"] = "anonymous"

    # Director tuning
    max_debate_rounds: int = Field(default=3, ge=1, le=6)
    convergence_l2_threshold: float = Field(default=0.25, ge=0.0, le=2.0)
    conflict_l2_threshold: float = Field(default=0.35, ge=0.0, le=2.0)
    lead_confidence_threshold: float = Field(default=0.8, ge=0.0, le=1.0)

    # Safety
    request_body_max_bytes: int = Field(default=32_768, ge=1024)
    per_ip_rate_limit: str = "30/minute"

    # Mock / test
    use_fake_vertex: bool = False

    @field_validator("cors_allowed_origins")
    @classmethod
    def _strip_origins(cls, v: str) -> str:
        return ",".join(o.strip() for o in v.split(",") if o.strip())

    @property
    def cors_origins_list(self) -> list[str]:
        return [o for o in self.cors_allowed_origins.split(",") if o]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
