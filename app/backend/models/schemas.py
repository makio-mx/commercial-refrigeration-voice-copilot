from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Alarm(BaseModel):
    code: str
    label: str
    severity: Literal["info", "caution", "critical"] = "caution"


class Asset(BaseModel):
    asset_id: str
    customer: str
    site: str
    site_id: str | None = None
    area: str | None = None
    manufacturer: str
    model: str
    equipment_family: str
    equipment_type: str | None = None
    controller: str
    controller_family: str
    firmware: str | None = None
    refrigerant: str
    application: str
    setpoint_c: float
    setpoint_band_c: float | None = None
    capacity_kw: float | None = None
    install_date: str
    serial: str | None = None
    supported: bool = True


class WorkOrderRef(BaseModel):
    work_order_id: str
    asset_id: str
    status: str
    priority: str | None = None
    assigned_technician: str | None = None
    opened_at: str | None = None
    symptom_intake: str | None = None
    customer_impact: str | None = None
    technician_observation: str | None = None
    scenario: str


class ControllerStatus(BaseModel):
    asset_id: str
    controller: str
    updated_at: str | None = None
    scenario: str
    active_alarms: list[Alarm] = Field(default_factory=list)
    monitoring_alert: str | None = None
    oem_alarm_code: str | None = None
    current_temperature_c: float | None = None
    setpoint_c: float | None = None
    return_air_c: float | None = None
    supply_air_c: float | None = None
    coil_sensor_c: float | None = None
    compressor_state: str
    evaporator_fan_state: str
    condenser_fan_state: str
    defrost_state: str
    defrost_last_completed_at: str | None = None
    call_for_cooling: bool | None = None
    door_switch: str | None = None
    notes: str | None = None


class TemperaturePoint(BaseModel):
    ts: str
    temperature_c: float


class TemperatureHistory(BaseModel):
    asset_id: str
    interval_minutes: int
    unit: str
    points: list[TemperaturePoint]


class ServiceVisit(BaseModel):
    visit_id: str
    date: str
    technician: str
    symptom: str
    root_cause: str
    parts_replaced: list[str] = Field(default_factory=list)
    recommendations: str | None = None
    result: str | None = None


class PartStock(BaseModel):
    part_number: str
    description: str
    component: str
    stock: int
    location: str
    eta: str
    applies_to: list[str] = Field(default_factory=list)


class WorkOrderRecord(BaseModel):
    work_order_id: str
    asset_id: str
    status: Literal["in_progress", "diagnosed_pending_action", "resolved", "escalated"] = "in_progress"
    symptoms: list[str] = Field(default_factory=list)
    readings: dict[str, Any] = Field(default_factory=dict)
    attempted_steps: list[str] = Field(default_factory=list)
    probable_root_cause: str | None = None
    probable_or_confirmed_cause: str | None = None
    evidence: str | list[str] | None = None
    recommended_action: str | None = None
    action: str | None = None
    action_completed: bool = False
    restoration_verified: bool = False
    parts_required: list[str] = Field(default_factory=list)
    follow_up: str | None = None
    summary: str | None = None


class EscalationPackage(BaseModel):
    escalation_id: str
    asset: Asset
    current_issue: str
    alarms: list[Alarm] = Field(default_factory=list)
    readings: dict[str, Any] = Field(default_factory=dict)
    history: list[ServiceVisit] = Field(default_factory=list)
    steps_attempted: list[str] = Field(default_factory=list)
    probable_causes: list[str] = Field(default_factory=list)
    uncertainty_reason: str
    safety_related: bool = False
