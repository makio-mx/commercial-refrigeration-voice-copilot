from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from models.schemas import EscalationPackage
from tools.enterprise import (
    ToolError,
    create_or_update_work_order,
    get_asset,
    get_controller_status,
    get_service_history,
)


def escalate_to_expert(
    work_order_id: str | None = None,
    asset_id: str | None = None,
    current_issue: str = "",
    readings: dict | None = None,
    steps_attempted: list[str] | None = None,
    probable_causes: list[str] | None = None,
    uncertainty_reason: str = "",
    safety_related: bool = False,
    scenario: str | None = None,
) -> EscalationPackage:
    asset = get_asset(work_order_id=work_order_id, asset_id=asset_id)
    status = get_controller_status(asset.asset_id, scenario=scenario)
    history = get_service_history(asset.asset_id)
    package = EscalationPackage(
        escalation_id=f"ESC-{uuid4().hex[:8].upper()}",
        asset=asset,
        current_issue=current_issue or "Technician requested expert support",
        alarms=status.active_alarms,
        readings={
            "current_temperature_c": status.current_temperature_c,
            "setpoint_c": status.setpoint_c,
            "compressor_state": status.compressor_state,
            "evaporator_fan_state": status.evaporator_fan_state,
            "condenser_fan_state": status.condenser_fan_state,
            "defrost_state": status.defrost_state,
            "monitoring_alert": status.monitoring_alert,
            "oem_alarm_code": status.oem_alarm_code,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            **(readings or {}),
        },
        history=history,
        steps_attempted=steps_attempted or [],
        probable_causes=probable_causes or [],
        uncertainty_reason=uncertainty_reason or "Insufficient confidence to continue unsupervised",
        safety_related=safety_related,
    )
    if work_order_id:
        try:
            create_or_update_work_order(
                work_order_id,
                status="escalated",
                probable_or_confirmed_cause=(probable_causes or [None])[0],
                follow_up=uncertainty_reason or package.uncertainty_reason,
                summary=package.current_issue,
            )
        except ToolError:
            pass
    return package
