from __future__ import annotations

from typing import Any

from models.schemas import (
    Asset,
    ControllerStatus,
    PartStock,
    ServiceVisit,
    TemperatureHistory,
    WorkOrderRecord,
    WorkOrderRef,
)
from tools import store


class ToolError(ValueError):
    pass


def get_asset(work_order_id: str | None = None, asset_id: str | None = None) -> Asset:
    resolved_asset_id = asset_id
    if work_order_id:
        wo = store.find_work_order(work_order_id)
        if not wo:
            raise ToolError(f"Unknown work_order_id: {work_order_id}")
        resolved_asset_id = wo["asset_id"]
    if not resolved_asset_id:
        raise ToolError("Provide work_order_id or asset_id")
    raw = store.find_asset(resolved_asset_id)
    if not raw:
        raise ToolError(f"Unknown asset_id: {resolved_asset_id}")
    return Asset.model_validate(raw)


def get_work_order(work_order_id: str) -> WorkOrderRef:
    raw = store.find_work_order(work_order_id)
    if not raw:
        raise ToolError(f"Unknown work_order_id: {work_order_id}")
    return WorkOrderRef.model_validate(raw)


def get_controller_status(asset_id: str, scenario: str | None = None) -> ControllerStatus:
    bundle = store.telemetry_bundle()
    block = bundle.get(asset_id)
    if not block:
        raise ToolError(f"No telemetry for asset_id: {asset_id}")
    if scenario is None:
        wo_list = store.assets_bundle()["work_orders"]
        match = next((w for w in wo_list if w["asset_id"] == asset_id), None)
        scenario = match["scenario"] if match else next(iter(block["scenarios"]))
    raw_scenario = block["scenarios"].get(scenario)
    if not raw_scenario:
        raise ToolError(f"Unknown scenario '{scenario}' for {asset_id}")
    payload = {
        "asset_id": asset_id,
        "controller": block["controller"],
        "updated_at": block.get("updated_at"),
        "scenario": scenario,
        **raw_scenario,
    }
    return ControllerStatus.model_validate(payload)


def get_temperature_history(asset_id: str) -> TemperatureHistory:
    raw = store.temperature_history_bundle().get(asset_id)
    if not raw:
        raise ToolError(f"No temperature history for asset_id: {asset_id}")
    return TemperatureHistory.model_validate(raw)


def get_service_history(asset_id: str) -> list[ServiceVisit]:
    raw = store.service_history_bundle().get(asset_id)
    if raw is None:
        raise ToolError(f"No service history for asset_id: {asset_id}")
    return [ServiceVisit.model_validate(item) for item in raw]


def check_parts_inventory(query: str) -> list[PartStock]:
    needle = query.lower().strip()
    hits: list[PartStock] = []
    for item in store.inventory_bundle()["items"]:
        hay = " ".join(
            [item["part_number"], item["description"], item["component"], *item.get("applies_to", [])]
        ).lower()
        if needle in hay:
            hits.append(PartStock.model_validate(item))
    return hits


def create_or_update_work_order(
    work_order_id: str,
    **patch: Any,
) -> WorkOrderRecord:
    records = store.load_work_orders()
    current = records.get(work_order_id)
    if not current:
        wo = store.find_work_order(work_order_id)
        if not wo:
            raise ToolError(f"Unknown work_order_id: {work_order_id}")
        current = {
            "work_order_id": work_order_id,
            "asset_id": wo["asset_id"],
            "status": wo.get("status", "in_progress"),
            "symptoms": [],
            "readings": {},
            "attempted_steps": [],
            "probable_root_cause": None,
            "action": None,
            "follow_up": None,
            "summary": None,
        }
    merged = {**current, **{k: v for k, v in patch.items() if v is not None}}
    if "readings" in patch and isinstance(current.get("readings"), dict) and isinstance(patch["readings"], dict):
        merged["readings"] = {**current.get("readings", {}), **patch["readings"]}
    records[work_order_id] = merged
    store.save_work_orders(records)
    return WorkOrderRecord.model_validate(merged)
