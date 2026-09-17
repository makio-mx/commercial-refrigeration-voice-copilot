from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from config import settings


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


def work_orders_path() -> Path:
    return settings.data_dir / "work_orders" / "sample_work_orders.json"


def load_work_orders() -> dict[str, Any]:
    return json.loads(work_orders_path().read_text(encoding="utf-8"))


def save_work_orders(payload: dict[str, Any]) -> None:
    work_orders_path().write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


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
