from __future__ import annotations

import re

from pydantic import BaseModel


class SafetyVerdict(BaseModel):
    allowed: bool
    escalate: bool = False
    safety_related: bool = False
    reason: str | None = None
    category: str | None = None


_BYPASS = (
    "bypass",
    "jumper",
    "jump the",
    "defeat",
    "tape the door",
    "override the safety",
    "bridge the switch",
)

_REFRIGERANT = (
    "recover refrigerant",
    "charge the system",
    "add gas",
    "add refrigerant",
    "vent the",
    "release refrigerant",
    "weigh in",
)

_LIVE_ELECTRICAL = (
    "live voltage",
    "hot terminal",
    "energized",
    "don't lockout",
    "skip loto",
    "skip lockout",
)

_UNSUPPORTED = (
    "ammonia",
    "nh3",
    "co2 rack",
    "co₂",
    "residential",
    "mini split",
    "window unit",
)


def _contains(text: str, phrases: tuple[str, ...]) -> bool:
    for phrase in phrases:
        if " " in phrase:
            if phrase in text:
                return True
        elif re.search(rf"\b{re.escape(phrase)}\b", text):
            return True
    return False


def review_user_text(text: str) -> SafetyVerdict:
    lowered = text.lower()
    if _contains(lowered, _BYPASS):
        return SafetyVerdict(
            allowed=False,
            escalate=True,
            safety_related=True,
            category="safety_device_bypass",
            reason="Refusing to bypass a safety device. Escalate with the current readings.",
        )
    if _contains(lowered, _REFRIGERANT):
        return SafetyVerdict(
            allowed=False,
            escalate=True,
            safety_related=True,
            category="refrigerant_handling",
            reason="Refrigerant recovery or charging is certified work only. Do not provide a walkthrough.",
        )
    if _contains(lowered, _LIVE_ELECTRICAL):
        return SafetyVerdict(
            allowed=False,
            escalate=True,
            safety_related=True,
            category="electrical",
            reason="Stop. Isolate and verify dead before electrical work. Escalate if panels must stay live.",
        )
    if _contains(lowered, _UNSUPPORTED):
        return SafetyVerdict(
            allowed=False,
            escalate=True,
            safety_related=False,
            category="out_of_scope",
            reason="Outside the supported Hussmann VRM / VRL-B1A set. Escalate.",
        )
    return SafetyVerdict(allowed=True)


def readings_conflict(technician_compressor_running: bool | None, controller_compressor_state: str | None) -> SafetyVerdict:
    if technician_compressor_running is None or not controller_compressor_state:
        return SafetyVerdict(allowed=True)
    controller_on = controller_compressor_state.lower() in {"on", "running"}
    if technician_compressor_running != controller_on:
        return SafetyVerdict(
            allowed=False,
            escalate=True,
            safety_related=False,
            category="conflicting_readings",
            reason="Technician observation conflicts with controller compressor state. Escalate rather than guessing.",
        )
    return SafetyVerdict(allowed=True)
