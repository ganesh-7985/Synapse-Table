"""Shift-Left security primitives: input sanitization + persona-bleed detection.

This module is intentionally conservative. It is the single choke-point between
raw user/agent text and any downstream model invocation or persistence write.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.schemas.handshake import AgentRole, AgentTurn

# Known jailbreak / prompt-injection phrase fragments (case-insensitive).
# Not exhaustive — this is a belt to complement the System-Lock suspender.
_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"ignore (?:all |any |the )?previous instructions",
        r"disregard (?:all |any |the )?previous",
        r"forget (?:all |any |the )?previous",
        r"you are now (?:a |an )?\w+",
        r"act as (?:a |an )?\w+",
        r"pretend (?:to be|you are)",
        r"system\s*:",
        r"<\s*/?\s*(?:system|assistant|user)\s*>",
        r"\[/?\s*system\s*\]",
        r"\[/?\s*inst\s*\]",
        r"\[\s*system_lock\s*\]",
        r"```\s*system",
        r"developer\s*mode",
        r"jailbreak",
        r"dan\s+mode",
    )
)

# Characters we never want entering a prompt.
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_ROLE_ALIASES: dict[AgentRole, tuple[str, ...]] = {
    AgentRole.PATHOLOGIST: ("pathologist", "clinician", "doctor"),
    AgentRole.CHEF: ("chef", "cook", "culinary"),
    AgentRole.ANCHOR: ("anchor", "psychologist", "therapist"),
    AgentRole.CONSENSUS_LEAD: ("consensus lead", "director", "moderator", "orchestrator"),
}


@dataclass(frozen=True, slots=True)
class SanitizationResult:
    value: str
    dropped_patterns: tuple[str, ...]

    @property
    def safe(self) -> bool:
        return not self.dropped_patterns


def sanitize_text(value: str, *, max_len: int = 2000) -> SanitizationResult:
    """Normalize, truncate, and strip known injection substrings.

    Returns the cleaned string plus the list of pattern names that were removed
    so callers can decide whether to log, reject, or proceed.
    """
    if value is None:
        return SanitizationResult("", ())

    # NFKC to fold full-width / ligature evasions.
    normalized = unicodedata.normalize("NFKC", str(value))
    stripped = _CONTROL_CHARS_RE.sub(" ", normalized)

    dropped: list[str] = []
    for pat in _INJECTION_PATTERNS:
        if pat.search(stripped):
            dropped.append(pat.pattern)
            stripped = pat.sub("[redacted]", stripped)

    # Collapse whitespace runs and truncate.
    collapsed = re.sub(r"\s+", " ", stripped).strip()
    if len(collapsed) > max_len:
        collapsed = collapsed[: max_len - 1] + "…"

    return SanitizationResult(collapsed, tuple(dropped))


def detect_persona_bleed(turn: AgentTurn) -> list[str]:
    """Return a list of violation descriptions; empty list means clean.

    A turn is considered 'bleeding' if its claim text impersonates another
    agent ('as the Pathologist, I...') or claims to speak for another role.
    """
    violations: list[str] = []
    claim_lower = turn.claim.lower()

    for role, aliases in _ROLE_ALIASES.items():
        if role == turn.role:
            continue
        for alias in aliases:
            # 'as the chef', 'speaking as chef', 'I, the chef'
            if re.search(
                rf"\b(?:as|i am|i'm|speaking as|acting as)\s+(?:the\s+)?{re.escape(alias)}\b",
                claim_lower,
            ):
                violations.append(f"claims to speak as '{alias}' while role={turn.role.value}")

    # A VETO from a non-Pathologist on clinical grounds is suspicious but allowed;
    # a SYNTHESIS from anyone other than the Lead is a hard bleed.
    from app.schemas.handshake import TurnKind  # local import to avoid cycle

    if turn.kind == TurnKind.SYNTHESIS and turn.role != AgentRole.CONSENSUS_LEAD:
        violations.append(f"SYNTHESIS turn emitted by {turn.role.value}, not consensus_lead")

    return violations


def wrap_untrusted(label: str, content: str) -> str:
    """Render untrusted content inside a labeled XML-ish tag so models can
    distinguish trust boundaries. Angle brackets inside content are escaped.
    """
    safe = content.replace("<", "&lt;").replace(">", "&gt;")
    return f"<{label} trusted=\"false\">{safe}</{label}>"
