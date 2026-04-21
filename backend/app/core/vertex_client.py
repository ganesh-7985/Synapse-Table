"""Thin async wrapper around Vertex AI Gemini generation.

Lazy-imports the Google SDK so tests and local dev without GCP deps can still
boot the app with USE_FAKE_VERTEX=1.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any, Protocol

from app.core.config import Settings


class VertexClient(Protocol):
    """Interface the Director depends on. Both real + fake implement this."""

    async def generate_json(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        temperature: float = 0.4,
        max_output_tokens: int = 4096,
    ) -> dict[str, Any]:
        ...


class RealVertexClient:
    """Production client backed by `google-cloud-aiplatform` (Vertex AI)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: Any | None = None
        self._init_lock = asyncio.Lock()

    async def _ensure_model(self) -> Any:
        if self._model is not None:
            return self._model
        async with self._init_lock:
            if self._model is not None:
                return self._model
            # Lazy import: avoid SDK load during tests.
            from vertexai import init as vertex_init  # type: ignore
            from vertexai.generative_models import (  # type: ignore
                GenerativeModel,
                HarmBlockThreshold,
                HarmCategory,
            )

            vertex_init(
                project=self._settings.gcp_project,
                location=self._settings.vertex_location,
            )
            block = HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
            safety = {
                HarmCategory.HARM_CATEGORY_HARASSMENT: block,
                HarmCategory.HARM_CATEGORY_HATE_SPEECH: block,
                HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: block,
                HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: block,
            }
            self._model = GenerativeModel(
                self._settings.gemini_model_id,
                safety_settings=safety,
            )
            return self._model

    async def generate_json(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        temperature: float = 0.4,
        max_output_tokens: int = 4096,
    ) -> dict[str, Any]:
        from vertexai.generative_models import GenerationConfig  # type: ignore

        model = await self._ensure_model()

        cfg = GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json",
        )

        # Run the blocking SDK call off the event loop.
        def _call() -> str:
            resp = model.generate_content(
                [system_instruction, user_prompt],
                generation_config=cfg,
            )
            return resp.text or ""

        raw = await asyncio.to_thread(_call)
        return _parse_json_strict(raw)


class ApiKeyGeminiClient:
    """Local dev client using google-generativeai with a plain API key."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model: Any | None = None

    def _build_model(self, system_instruction: str) -> Any:
        import google.generativeai as genai  # type: ignore
        from google.generativeai.types import HarmBlockThreshold, HarmCategory  # type: ignore

        genai.configure(api_key=self._settings.gemini_api_key)
        safety = {
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }
        return genai.GenerativeModel(
            self._settings.gemini_model_id,
            system_instruction=system_instruction,
            safety_settings=safety,
        )

    async def generate_json(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        temperature: float = 0.4,
        max_output_tokens: int = 4096,
    ) -> dict[str, Any]:
        import google.generativeai as genai  # type: ignore

        model = self._build_model(system_instruction)

        cfg = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json",
        )

        def _call() -> str:
            resp = model.generate_content(
                user_prompt,
                generation_config=cfg,
            )
            if not resp.parts:
                reason = getattr(resp.candidates[0], "finish_reason", "unknown") if resp.candidates else "no candidates"
                raise ValueError(f"Gemini returned empty response (finish_reason={reason})")
            return resp.text or ""

        raw = await asyncio.to_thread(_call)
        return _parse_json_strict(raw)


def _parse_json_strict(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    if raw.startswith("```"):
        # Strip accidental markdown fences.
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:].lstrip()
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"model did not return valid JSON: {e}: {raw[:200]!r}") from e
    if not isinstance(parsed, dict):
        raise ValueError(f"model JSON root is not an object: {type(parsed).__name__}")
    return parsed


def build_vertex_client(settings: Settings) -> VertexClient:
    """Factory that picks real vs fake based on settings.

    Priority: fake > API-key client > full Vertex AI SDK.
    """
    if settings.use_fake_vertex:
        from app.core.fake_vertex import FakeVertexClient

        return FakeVertexClient()
    if settings.gemini_api_key:
        return ApiKeyGeminiClient(settings)
    return RealVertexClient(settings)
