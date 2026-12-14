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


WORK_ORDER_OUTCOMES = frozenset(
    {"in_progress", "diagnosed_pending_action", "resolved", "escalated"}
)
_WO_PATCH_KEYS = frozenset(
    {
        "status",
        "symptoms",
        "readings",
        "attempted_steps",
        "probable_root_cause",
        "probable_or_confirmed_cause",
        "evidence",
        "recommended_action",
        "action",
        "action_completed",
        "restoration_verified",
        "parts_required",
        "follow_up",
        "summary",
    }
)


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


def _as_string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, list):
        return [str(item) for item in value if item not in (None, "")]
    return [str(value)]


def create_or_update_work_order(
    work_order_id: str,
    **patch: Any,
) -> WorkOrderRecord:
    patch = {key: value for key, value in patch.items() if key in _WO_PATCH_KEYS}
    if "probable_or_confirmed_cause" in patch and "probable_root_cause" not in patch:
        patch["probable_root_cause"] = patch["probable_or_confirmed_cause"]
    if "probable_root_cause" in patch and "probable_or_confirmed_cause" not in patch:
        patch["probable_or_confirmed_cause"] = patch["probable_root_cause"]
    if "recommended_action" in patch and "action" not in patch:
        patch["action"] = patch["recommended_action"]
    if "action" in patch and "recommended_action" not in patch:
        patch["recommended_action"] = patch["action"]
    if "parts_required" in patch:
        patch["parts_required"] = _as_string_list(patch["parts_required"])

    records = store.load_work_orders()
    current = records.get(work_order_id)
    if not current:
        wo = store.find_work_order(work_order_id)
        if not wo:
            raise ToolError(f"Unknown work_order_id: {work_order_id}")
        current = {
            "work_order_id": work_order_id,
            "asset_id": wo["asset_id"],
            "status": "in_progress",
            "symptoms": [],
            "readings": {},
            "attempted_steps": [],
            "probable_root_cause": None,
            "probable_or_confirmed_cause": None,
            "evidence": None,
            "recommended_action": None,
            "action": None,
            "action_completed": False,
            "restoration_verified": False,
            "parts_required": [],
            "follow_up": None,
            "summary": None,
        }
    previous_status = current.get("status")
    merged = {**current, **{key: value for key, value in patch.items() if value is not None}}
    if "readings" in patch and isinstance(current.get("readings"), dict) and isinstance(patch["readings"], dict):
        merged["readings"] = {**current.get("readings", {}), **patch["readings"]}
    if "follow_up" not in patch and patch.get("status") and patch["status"] != previous_status:
        merged["follow_up"] = None

    status = merged.get("status") or "in_progress"
    if status not in WORK_ORDER_OUTCOMES:
        raise ToolError(
            "Unknown work order status: "
            f"{status}. Use diagnosed_pending_action, resolved, or escalated."
        )
    action_completed = _as_bool(merged.get("action_completed"), False)
    restoration_verified = _as_bool(merged.get("restoration_verified"), False)
    merged["action_completed"] = action_completed
    merged["restoration_verified"] = restoration_verified
    has_cause = bool(merged.get("probable_or_confirmed_cause") or merged.get("probable_root_cause"))
    has_action = bool(merged.get("recommended_action") or merged.get("action"))
    if status == "resolved" and not (action_completed and restoration_verified):
        status = "diagnosed_pending_action"
    elif (
        status == "in_progress"
        and has_cause
        and has_action
        and not (action_completed and restoration_verified)
    ):
        status = "diagnosed_pending_action"
    merged["status"] = status

    records[work_order_id] = merged
    store.save_work_orders(records)
    return WorkOrderRecord.model_validate(merged)
