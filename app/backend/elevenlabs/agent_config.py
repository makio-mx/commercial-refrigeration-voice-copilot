"""Starter template for creating a new ElevenLabs agent.

This is not a snapshot of a live dashboard agent. Voice, LLM, workflow nodes,
and interruption settings configured in the ElevenLabs UI are not stored here.
`scripts/provision_elevenlabs_agent.py` creates a new agent from this template.
It does not update or reproduce an agent that already exists.
"""

from __future__ import annotations

from elevenlabs.client_tools import CLIENT_TOOLS
from elevenlabs.prompt import load_system_prompt

DEFAULT_VOICE_ID = "EXAVITQu4vr4xnSDxMaL"  # Public ElevenLabs sample voice used only by the starter template.


def conversation_config(voice_id: str | None = None) -> dict:
    return {
        "agent": {
            "first_message": (
                "Hola, soy tu copilot de refrigeración. "
                "Tengo la orden {{work_order_id_spoken}}. ¿Qué puedes ver en campo?"
            ),
            "language": "es",
            "prompt": {
                "prompt": load_system_prompt(),
                "llm": "gemini-2.0-flash",
                "temperature": 0.2,
                "tools": CLIENT_TOOLS,
            },
        },
        "tts": {
            "voice_id": voice_id or DEFAULT_VOICE_ID,
            "model_id": "eleven_flash_v2_5",
        },
        "turn": {"turn_eagerness": "normal"},
        "conversation": {
            "max_duration_seconds": 600,
        },
    }


def platform_settings() -> dict:
    return {
        "auth": {"enable_auth": True},
        "privacy": {"record_voice": False, "zero_retention_mode": False},
    }
