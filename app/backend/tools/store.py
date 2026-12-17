from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from config import settings

# Demo JSON is the Hussmann VRM fixture (NSF-GDL-VRM-01).


def _load(rel: str) -> Any:
    path = settings.data_dir / rel
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def assets_bundle() -> dict[str, Any]:
    return _load("assets/sample_assets.json")


@lru_cache
def telemetry_bundle() -> dict[str, Any]:
    return _load("telemetry/sample_telemetry.json")


@lru_cache
def temperature_history_bundle() -> dict[str, Any]:
    return _load("telemetry/sample_temperature_history.json")


@lru_cache
def service_history_bundle() -> dict[str, Any]:
    return _load("service_history/sample_service_history.json")


@lru_cache
def inventory_bundle() -> dict[str, Any]:
    return _load("parts/sample_inventory.json")


def work_orders_seed_path() -> Path:
    """Committed demo fixture. Tools never write this file."""
    return settings.data_dir / "work_orders" / "sample_work_orders.json"


def work_orders_path() -> Path:
    """Mutable copy created by tool writes. Gitignored."""
    return settings.data_dir / "work_orders" / "runtime_work_orders.json"


def load_work_orders() -> dict[str, Any]:
    path = work_orders_path()
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads(work_orders_seed_path().read_text(encoding="utf-8"))


def save_work_orders(payload: dict[str, Any]) -> None:
    path = work_orders_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def reset_runtime_work_orders() -> bool:
    """Drop tool-written work orders so the next load uses the committed seed."""
    path = work_orders_path()
    if not path.exists():
        return False
    path.unlink()
    return True


def visit_log_path() -> Path:
    """Mutable visit timeline. Gitignored. Never the work-order seed."""
    return settings.data_dir / "work_orders" / "runtime_visit_log.json"


def load_visit_log() -> dict[str, list[dict[str, Any]]]:
    path = visit_log_path()
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        return {}
    return payload


def save_visit_log(payload: dict[str, list[dict[str, Any]]]) -> None:
    path = visit_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def reset_runtime_visit_log() -> bool:
    path = visit_log_path()
    if not path.exists():
        return False
    path.unlink()
    return True


_EVENT_SOURCES = {"cliente", "controlador", "tecnico", "asistente"}


def _clean_event_text(value: str, limit: int) -> str:
    text = " ".join(str(value).split())
    text = text.replace("signed_url", "[omitido]")
    while "sk_" in text:
        start = text.find("sk_")
        end = start + 3
        while end < len(text) and text[end].isalnum():
            end += 1
        text = text[:start] + "[omitido]" + text[end:]
    return text[:limit]


def sanitize_visit_event(work_order_id: str, event: dict[str, Any]) -> dict[str, str]:
    event_id = _clean_event_text(event.get("id", ""), 80)
    if not event_id or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:_-" for char in event_id):
        raise ValueError("Identificador de evento no válido")
    source = str(event.get("source") or "")
    if source not in _EVENT_SOURCES:
        raise ValueError("Fuente de evento no válida")
    kind = _clean_event_text(event.get("type", ""), 32)
    status = _clean_event_text(event.get("status", ""), 32)
    description = _clean_event_text(event.get("description", ""), 500)
    if not kind or not status or not description:
        raise ValueError("Evento incompleto")
    at = _clean_event_text(event.get("at") or "", 40) or datetime.now(timezone.utc).isoformat()
    return {
        "id": event_id,
        "at": at,
        "work_order_id": work_order_id,
        "source": source,
        "type": kind,
        "description": description,
        "status": status,
    }


def append_visit_events(work_order_id: str, events: list[dict[str, Any]]) -> list[dict[str, str]]:
    log = load_visit_log()
    current = [item for item in log.get(work_order_id, []) if isinstance(item, dict)]
    known = {item.get("id") for item in current}
    for event in events:
        cleaned = sanitize_visit_event(work_order_id, event)
        if cleaned["id"] in known:
            continue
        known.add(cleaned["id"])
        current.append(cleaned)
    log[work_order_id] = current
    save_visit_log(log)
    return current


def find_asset(asset_id: str) -> dict[str, Any] | None:
    for item in assets_bundle()["assets"]:
        if item["asset_id"] == asset_id:
            return item
    return None


def find_work_order(work_order_id: str) -> dict[str, Any] | None:
    for item in assets_bundle()["work_orders"]:
        if item["work_order_id"] == work_order_id:
            return item
    return None
