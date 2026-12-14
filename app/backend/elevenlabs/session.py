from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException

from config import settings

ELEVENLABS_API = "https://api.elevenlabs.io/v1"


def _headers() -> dict[str, str]:
    if not settings.elevenlabs_api_key:
        raise HTTPException(status_code=503, detail="ELEVENLABS_API_KEY is not configured")
    return {"xi-api-key": settings.elevenlabs_api_key}


def get_usage() -> dict[str, int | str | None]:
    try:
        response = httpx.get(f"{ELEVENLABS_API}/user/subscription", headers=_headers(), timeout=20.0)
    except Exception:
        return {"character_count": None, "character_limit": None, "remaining": None, "tier": None}
    if response.status_code >= 400:
        return {"character_count": None, "character_limit": None, "remaining": None, "tier": None}
    payload = response.json()
    used = int(payload.get("character_count") or 0)
    limit = int(payload.get("character_limit") or 0)
    remaining = max(limit - used, 0) if limit else None
    return {
        "character_count": used,
        "character_limit": limit,
        "remaining": remaining,
        "tier": payload.get("tier"),
        "status": payload.get("status"),
    }


def get_signed_url(agent_id: str | None = None) -> str:
    resolved = agent_id or settings.elevenlabs_agent_id
    if not resolved:
        raise HTTPException(status_code=503, detail="ELEVENLABS_AGENT_ID is not configured")
    try:
        response = httpx.get(
            f"{ELEVENLABS_API}/convai/conversation/get-signed-url",
            params={"agent_id": resolved},
            headers=_headers(),
            timeout=20.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"ElevenLabs signed URL failed: {exc}",
        ) from exc
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"ElevenLabs signed URL failed ({response.status_code})",
        )
    payload = response.json()
    signed = payload.get("signed_url")
    if not signed:
        raise HTTPException(status_code=502, detail="ElevenLabs did not return signed_url")
    return signed


def get_conversation_status(conversation_id: str) -> dict[str, Any]:
    response = httpx.get(
        f"{ELEVENLABS_API}/convai/conversations/{conversation_id}",
        headers=_headers(),
        timeout=20.0,
    )
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"ElevenLabs conversation lookup failed ({response.status_code})",
        )
    data = response.json()
    meta = data.get("metadata") or {}
    error = meta.get("error") or {}
    reason = meta.get("termination_reason") or error.get("reason")
    return {
        "conversation_id": conversation_id,
        "status": data.get("status"),
        "termination_reason": reason,
        "error_type": error.get("error_type"),
        "duration_secs": meta.get("call_duration_secs"),
    }
