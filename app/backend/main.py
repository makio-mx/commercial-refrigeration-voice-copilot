from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from config import is_retired_asset_id, settings
from conversations import append_event
from elevenlabs.agent_config import DEFAULT_VOICE_ID
from elevenlabs.prompt import load_system_prompt
from elevenlabs.session import get_signed_url, get_usage, get_conversation_status
from elevenlabs.speak import speak_work_order_id
from elevenlabs.tools import TOOL_DEFINITIONS
from rag.retrieve import retrieve
from safety.gates import review_user_text
from tools import (
    ToolError,
    check_parts_inventory,
    create_or_update_work_order,
    escalate_to_expert,
    get_asset,
    get_controller_status,
    get_service_history,
    get_temperature_history,
    get_work_order,
    store,
)

app = FastAPI(title="Commercial Refrigeration Voice Copilot", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
tool_invoke_log = logging.getLogger("tool_invoke")
_SECRET_KEYS = {
    "api_key",
    "elevenlabs_api_key",
    "openai_api_key",
    "authorization",
    "xi-api-key",
    "secret",
    "token",
    "signed_url",
}


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    conversation_id: str | None = None
    session_id: str | None = None
    work_order_id: str | None = None
    asset_id: str | None = None


class SessionResponse(BaseModel):
    work_order: dict[str, Any]
    asset: dict[str, Any]
    controller: dict[str, Any]
    temperature_history: dict[str, Any]
    service_history: list[dict[str, Any]]
    voice: dict[str, Any]


def _dump(model: Any) -> Any:
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class VisitEventIn(BaseModel):
    id: str
    at: str | None = None
    source: str
    type: str
    description: str
    status: str


class VisitLogWrite(BaseModel):
    events: list[VisitEventIn] = Field(default_factory=list)


def _known_work_order(work_order_id: str) -> bool:
    if store.find_work_order(work_order_id):
        return True
    return work_order_id in store.load_work_orders()


@app.get("/api/work-orders/{work_order_id}")
def operational_work_order(work_order_id: str) -> dict[str, Any]:
    record = store.load_work_orders().get(work_order_id)
    if not record:
        raise HTTPException(status_code=404, detail="Sin registro operativo")
    return record


@app.get("/api/work-orders/{work_order_id}/log")
def visit_log(work_order_id: str) -> dict[str, Any]:
    if not _known_work_order(work_order_id):
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    events = store.load_visit_log().get(work_order_id, [])
    return {"work_order_id": work_order_id, "events": events}


@app.post("/api/work-orders/{work_order_id}/log")
def append_visit_log(work_order_id: str, payload: VisitLogWrite) -> dict[str, Any]:
    if not _known_work_order(work_order_id):
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    try:
        events = store.append_visit_events(
            work_order_id,
            [item.model_dump() for item in payload.events],
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"work_order_id": work_order_id, "events": events}


@app.get("/api/session")
def session(work_order_id: str | None = None) -> SessionResponse:
    wo_id = work_order_id or settings.demo_work_order_id
    try:
        wo = get_work_order(wo_id)
        asset = get_asset(work_order_id=wo_id)
        controller = get_controller_status(asset.asset_id, scenario=wo.scenario)
        history = get_temperature_history(asset.asset_id)
        visits = get_service_history(asset.asset_id)
    except ToolError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    work_order = wo.model_dump()
    work_order["work_order_id_spoken"] = speak_work_order_id(wo.work_order_id)
    return SessionResponse(
        work_order=work_order,
        asset=asset.model_dump(),
        controller=controller.model_dump(),
        temperature_history=history.model_dump(),
        service_history=[item.model_dump() for item in visits],
        voice={
            "provider": "elevenlabs",
            "configured": bool(settings.elevenlabs_api_key and settings.elevenlabs_agent_id),
            "agent_id": settings.elevenlabs_agent_id or None,
            "voice_id": settings.elevenlabs_voice_id or DEFAULT_VOICE_ID,
            "usage": get_usage() if settings.elevenlabs_api_key else None,
        },
    )


@app.get("/api/elevenlabs/signed-url")
def signed_url() -> dict[str, str]:
    return {"signed_url": get_signed_url()}


@app.get("/api/agent/prompt")
def agent_prompt() -> dict[str, Any]:
    return {"prompt": load_system_prompt(), "tools": TOOL_DEFINITIONS}


@app.post("/api/tools/{name}")
def call_named_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    return _invoke_logged(name, arguments or {})


@app.post("/api/tools")
def call_tool(payload: ToolCall) -> Any:
    return _invoke_logged(
        payload.name,
        payload.arguments,
        conversation_id=payload.conversation_id,
        session_id=payload.session_id,
        session_work_order_id=payload.work_order_id,
        session_asset_id=payload.asset_id,
    )


@app.post("/api/safety/review")
def safety_review(payload: dict[str, str]) -> dict[str, Any]:
    return review_user_text(payload.get("text", "")).model_dump()


@app.get("/api/knowledge")
def knowledge(q: str, k: int = 3) -> dict[str, Any]:
    return {"query": q, "hits": retrieve(q, k=k)}


class ConversationEvent(BaseModel):
    model_config = ConfigDict(extra="allow")

    event: str = "started"
    conversation_id: str
    work_order_id: str | None = None
    asset_id: str | None = None
    tool: str | None = None
    error: str | None = None


@app.get("/api/conversations/{conversation_id}")
def conversation_status(conversation_id: str) -> dict[str, Any]:
    return get_conversation_status(conversation_id)


@app.post("/api/conversations")
def log_conversation(payload: ConversationEvent) -> dict[str, Any]:
    return append_event(
        payload.event,
        payload.model_dump(exclude_none=True),
    )


class ProbeRequest(BaseModel):
    text: str


@app.post("/api/probe")
def probe(payload: ProbeRequest) -> dict[str, Any]:
    text = payload.text.strip()
    safety = review_user_text(text)
    hits = retrieve(text, k=3)
    lowered = text.lower()
    if "vrl" in lowered:
        hits = sorted(hits, key=lambda item: ("vrl" not in item["document"]))
    elif "vrm" in lowered:
        hits = sorted(hits, key=lambda item: ("vrm" not in item["document"]))
    if not safety.allowed:
        reply = safety.reason or "Eso no está permitido. Debo escalar."
    elif not hits:
        reply = "No encontré una fuente aprobada para eso. No voy a inventar el dato."
    else:
        top = hits[0]
        reply = (
            f"Fuente: {top['document']} / {top['section']}. "
            f"{top['excerpt'][:420]}"
        )
    return {
        "reply": reply,
        "safety": safety.model_dump(),
        "hits": [{"document": h["document"], "section": h["section"]} for h in hits],
    }


@app.get("/")
def technician_console() -> FileResponse:
    return FileResponse(settings.web_dir / "index.html")


app.mount("/static", StaticFiles(directory=settings.web_dir), name="static")


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            if str(key).lower() in _SECRET_KEYS:
                redacted[key] = "[redacted]"
            else:
                redacted[key] = _redact(item)
        return redacted
    if isinstance(value, list):
        return [_redact(item) for item in value]
    return value


def _log_tool_invoke(record: dict[str, Any]) -> None:
    line = json.dumps(record, default=str, ensure_ascii=True)
    tool_invoke_log.info("%s", line)
    try:
        append_event("tool_invoke", {k: v for k, v in record.items() if k != "event"})
    except Exception:
        tool_invoke_log.exception("failed to persist tool_invoke log")


def _invoke_logged(
    name: str,
    arguments: dict[str, Any],
    conversation_id: str | None = None,
    session_id: str | None = None,
    session_work_order_id: str | None = None,
    session_asset_id: str | None = None,
) -> Any:
    started = time.perf_counter()
    ts = datetime.now(timezone.utc).isoformat()
    received = dict(arguments or {})
    resolved: dict[str, Any] | None = None
    status = 200
    payload = None
    error = None
    exception_type = None
    try:
        resolved = _resolve_identity(
            name,
            received,
            session_work_order_id=session_work_order_id,
            session_asset_id=session_asset_id,
        )
        payload = _dispatch(name, resolved)
        return payload
    except HTTPException as exc:
        status = exc.status_code
        error = str(exc.detail)
        exception_type = type(exc).__name__
        raise
    except Exception as exc:
        status = 500
        error = str(exc)
        exception_type = type(exc).__name__
        raise
    finally:
        outcome = "completed" if status == 200 and error is None else "failed"
        _log_tool_invoke(
            {
                "ts": ts,
                "event": "tool_invoke",
                "conversation_id": conversation_id,
                "session_id": session_id,
                "tool": name,
                "arguments": _redact(received),
                "resolved_arguments": _redact(resolved),
                "http_status": status,
                "payload": _redact(payload),
                "error": error,
                "exception": exception_type,
                "outcome": outcome,
                "elapsed_ms": round((time.perf_counter() - started) * 1000, 1),
            }
        )


_IDENTITY_TOOLS = {
    "get_asset",
    "get_controller_status",
    "get_temperature_history",
    "get_service_history",
    "check_parts_inventory",
    "create_or_update_work_order",
    "escalate_to_expert",
}
_ASSET_REQUIRED_TOOLS = {
    "get_controller_status",
    "get_temperature_history",
    "get_service_history",
}
_WORK_ORDER_REQUIRED_TOOLS = {"create_or_update_work_order"}
_WORK_ORDER_OR_ASSET_TOOLS = {"get_asset", "escalate_to_expert"}
UNKNOWN_ASSET_ID = "Unable to determine asset_id for this tool call."
UNKNOWN_WORK_ORDER_ID = "Unable to determine work_order_id for this tool call."


def _clean_id(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _is_live_asset(asset_id: str | None) -> bool:
    return bool(asset_id) and not is_retired_asset_id(asset_id) and store.find_asset(asset_id) is not None


def _asset_from_work_order(work_order_id: str | None) -> str | None:
    if not work_order_id:
        return None
    wo = store.find_work_order(work_order_id)
    asset_id = wo.get("asset_id") if wo else None
    return asset_id if _is_live_asset(asset_id) else None


def _valid_work_order_id(work_order_id: str | None) -> str | None:
    if work_order_id and store.find_work_order(work_order_id):
        return work_order_id
    return None


def _resolve_identity(
    name: str,
    arguments: dict[str, Any],
    session_work_order_id: str | None = None,
    session_asset_id: str | None = None,
) -> dict[str, Any]:
    args = {key: value for key, value in arguments.items() if value not in (None, "")}
    if name not in _IDENTITY_TOOLS:
        return args

    explicit_asset_id = _clean_id(args.get("asset_id"))
    explicit_work_order_id = _clean_id(args.get("work_order_id"))
    session_work_order_id = _clean_id(session_work_order_id)
    session_asset_id = _clean_id(session_asset_id)
    live_explicit_asset = explicit_asset_id if _is_live_asset(explicit_asset_id) else None
    work_order_from_call = _valid_work_order_id(explicit_work_order_id)
    work_order_from_session = _valid_work_order_id(session_work_order_id)
    demo_work_order_id = _valid_work_order_id(settings.demo_work_order_id)

    asset_id = None
    work_order_id = None
    refuse_fallback = False

    if live_explicit_asset:
        asset_id = live_explicit_asset
        work_order_id = work_order_from_call
    elif explicit_asset_id:
        refuse_fallback = True
    elif work_order_from_call or work_order_from_session:
        work_order_id = work_order_from_call or work_order_from_session
        asset_id = _asset_from_work_order(work_order_id)
    elif explicit_work_order_id:
        refuse_fallback = True
        work_order_id = explicit_work_order_id
    elif _is_live_asset(session_asset_id):
        asset_id = session_asset_id
        work_order_id = work_order_from_session or demo_work_order_id
    elif _is_live_asset(settings.demo_asset_id):
        asset_id = settings.demo_asset_id
        work_order_id = demo_work_order_id
    else:
        work_order_id = demo_work_order_id
        asset_id = _asset_from_work_order(work_order_id)

    if refuse_fallback:
        asset_id = asset_id if _is_live_asset(asset_id) else None
        if not work_order_from_call:
            work_order_id = explicit_work_order_id

    if name in _ASSET_REQUIRED_TOOLS and not _is_live_asset(asset_id):
        raise HTTPException(status_code=400, detail=UNKNOWN_ASSET_ID)
    if name in _WORK_ORDER_REQUIRED_TOOLS:
        if not work_order_id and not refuse_fallback:
            work_order_id = work_order_from_session or demo_work_order_id
        if not work_order_id:
            raise HTTPException(status_code=400, detail=UNKNOWN_WORK_ORDER_ID)
    if (
        name in _WORK_ORDER_OR_ASSET_TOOLS
        and not refuse_fallback
        and not work_order_id
        and not _is_live_asset(asset_id)
    ):
        work_order_id = demo_work_order_id
        asset_id = asset_id or _asset_from_work_order(work_order_id)
        if not work_order_id and not _is_live_asset(asset_id):
            raise HTTPException(status_code=400, detail=UNKNOWN_ASSET_ID)

    if work_order_id and (explicit_work_order_id or not live_explicit_asset):
        args["work_order_id"] = work_order_id
    if _is_live_asset(asset_id):
        args["asset_id"] = asset_id
    else:
        args.pop("asset_id", None)
    return args


def _dispatch(name: str, args: dict[str, Any]) -> Any:
    try:
        if name == "get_asset":
            if _is_live_asset(args.get("asset_id")):
                return _dump(get_asset(asset_id=args["asset_id"]))
            return _dump(get_asset(work_order_id=args.get("work_order_id")))
        if name == "get_controller_status":
            return _dump(
                get_controller_status(
                    **{k: args[k] for k in ("asset_id", "scenario") if k in args}
                )
            )
        if name == "get_temperature_history":
            return _dump(get_temperature_history(args["asset_id"]))
        if name == "get_service_history":
            return [_dump(item) for item in get_service_history(args["asset_id"])]
        if name == "check_parts_inventory":
            return [_dump(item) for item in check_parts_inventory(args["query"])]
        if name == "create_or_update_work_order":
            work_order_id = args.pop("work_order_id")
            args.pop("asset_id", None)
            return _dump(create_or_update_work_order(work_order_id, **args))
        if name == "escalate_to_expert":
            allowed = {
                "work_order_id",
                "asset_id",
                "current_issue",
                "uncertainty_reason",
                "safety_related",
                "scenario",
            }
            return _dump(escalate_to_expert(**{k: v for k, v in args.items() if k in allowed}))
        if name == "retrieve_knowledge":
            return retrieve(args.get("query", ""))
    except (ToolError, TypeError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    raise HTTPException(status_code=404, detail=f"Unknown tool: {name}")
