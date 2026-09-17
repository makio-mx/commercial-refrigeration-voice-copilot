from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import settings
from elevenlabs.prompt import load_system_prompt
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
)

app = FastAPI(title="Commercial Refrigeration Voice Copilot", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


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
    return SessionResponse(
        work_order=wo.model_dump(),
        asset=asset.model_dump(),
        controller=controller.model_dump(),
        temperature_history=history.model_dump(),
        service_history=[item.model_dump() for item in visits],
        voice={
            "provider": "elevenlabs",
            "configured": bool(settings.elevenlabs_api_key and settings.elevenlabs_agent_id),
            "agent_id": settings.elevenlabs_agent_id or None,
        },
    )


@app.get("/api/agent/prompt")
def agent_prompt() -> dict[str, Any]:
    return {"prompt": load_system_prompt(), "tools": TOOL_DEFINITIONS}


@app.post("/api/tools/{name}")
def call_named_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    return _invoke(name, arguments or {})


@app.post("/api/tools")
def call_tool(payload: ToolCall) -> Any:
    return _invoke(payload.name, payload.arguments)


@app.post("/api/safety/review")
def safety_review(payload: dict[str, str]) -> dict[str, Any]:
    return review_user_text(payload.get("text", "")).model_dump()


@app.get("/api/knowledge")
def knowledge(q: str, k: int = 3) -> dict[str, Any]:
    return {"query": q, "hits": retrieve(q, k=k)}


def _invoke(name: str, arguments: dict[str, Any]) -> Any:
    try:
        if name == "get_asset":
            return _dump(get_asset(**arguments))
        if name == "get_controller_status":
            return _dump(get_controller_status(**arguments))
        if name == "get_temperature_history":
            return _dump(get_temperature_history(**arguments))
        if name == "get_service_history":
            return [_dump(item) for item in get_service_history(**arguments)]
        if name == "check_parts_inventory":
            return [_dump(item) for item in check_parts_inventory(**arguments)]
        if name == "create_or_update_work_order":
            return _dump(create_or_update_work_order(**arguments))
        if name == "escalate_to_expert":
            return _dump(escalate_to_expert(**arguments))
        if name == "retrieve_knowledge":
            return retrieve(arguments.get("query", ""))
    except (ToolError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    raise HTTPException(status_code=404, detail=f"Unknown tool: {name}")
