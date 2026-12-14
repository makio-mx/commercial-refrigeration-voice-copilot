#!/usr/bin/env python3
"""Create a new starter ElevenLabs agent from the repository template.

Does not update an existing agent. Does not copy a dashboard workflow, voice,
or model. Never prints the API key.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

import httpx  # noqa: E402
from config import settings  # noqa: E402
from elevenlabs.agent_config import DEFAULT_VOICE_ID, conversation_config, platform_settings  # noqa: E402

API = "https://api.elevenlabs.io/v1"


def _write_env(agent_id: str, voice_id: str) -> None:
    path = ROOT / ".env"
    text = path.read_text(encoding="utf-8")
    if re.search(r"^ELEVENLABS_AGENT_ID=.*$", text, re.M):
        text = re.sub(r"^ELEVENLABS_AGENT_ID=.*$", f"ELEVENLABS_AGENT_ID={agent_id}", text, flags=re.M)
    else:
        text += f"\nELEVENLABS_AGENT_ID={agent_id}\n"
    if re.search(r"^ELEVENLABS_VOICE_ID=.*$", text, re.M):
        text = re.sub(r"^ELEVENLABS_VOICE_ID=.*$", f"ELEVENLABS_VOICE_ID={voice_id}", text, flags=re.M)
    else:
        text += f"ELEVENLABS_VOICE_ID={voice_id}\n"
    path.write_text(text, encoding="utf-8")


def main() -> int:
    if not settings.elevenlabs_api_key:
        print("Missing ELEVENLABS_API_KEY in .env", file=sys.stderr)
        return 1
    headers = {"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"}
    voice_id = settings.elevenlabs_voice_id or DEFAULT_VOICE_ID
    payload = {
        "name": "Commercial Refrigeration Voice Copilot",
        "conversation_config": conversation_config(voice_id),
        "platform_settings": platform_settings(),
        "tags": ["refrigeration", "field-service", "mvp"],
    }
    response = httpx.post(f"{API}/convai/agents/create", headers=headers, json=payload, timeout=30.0)
    if response.status_code >= 400:
        print(f"Create agent failed: {response.status_code}", file=sys.stderr)
        print(response.text[:2000], file=sys.stderr)
        return 1
    body = response.json()
    agent_id = body.get("agent_id") or body.get("id")
    if not agent_id:
        print("No agent_id in response:", json.dumps(body)[:500], file=sys.stderr)
        return 1
    _write_env(agent_id, voice_id)
    print(f"Agent ready: {agent_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
