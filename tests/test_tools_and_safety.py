from rag.retrieve import retrieve
from safety.gates import readings_conflict, review_user_text
from tools import (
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


def test_get_asset_from_work_order():
    asset = get_asset(work_order_id="WO-8841")
    assert asset.asset_id == "NSF-GDL-VRM-01"
    assert asset.manufacturer == "Hussmann"
    assert asset.model == "VRM"
    assert asset.controller == "Electronic controller"
    assert asset.customer == "NorthStar Foods"
    assert asset.area == "Grab-and-go area"


def test_controller_status_icing_scenario():
    status = get_controller_status("NSF-GDL-VRM-01", scenario="icing_insufficient_cooling")
    assert status.current_temperature_c == 9.1
    assert status.setpoint_c == 2.0
    assert status.compressor_state == "running"
    assert status.evaporator_fan_state == "running"
    assert status.monitoring_alert == "HIGH_TEMP"
    assert status.oem_alarm_code is None
    assert status.active_alarms == []


def test_temperature_history_has_24_points():
    history = get_temperature_history("NSF-GDL-VRM-01")
    assert len(history.points) == 24
    assert history.points[0].temperature_c == 2.1
    assert history.points[-1].temperature_c == 9.1


def test_service_history_and_parts():
    visits = get_service_history("NSF-GDL-VRM-01")
    assert visits[0].visit_id.startswith("SV-")
    fans = check_parts_inventory("evaporator_fan_motor")
    assert fans[0].part_number == "SIM-EVF-MT"
    assert fans[0].stock == 2
    assert "Hussmann VRM" in fans[0].applies_to


def test_escalation_package_complete(monkeypatch):
    saved: dict = {}
    monkeypatch.setattr(store, "load_work_orders", lambda: saved)
    monkeypatch.setattr(store, "save_work_orders", lambda payload: saved.update(payload))
    package = escalate_to_expert(
        work_order_id="WO-8841",
        current_issue="Iced evaporator on VRM merchandiser",
        uncertainty_reason="Need senior review",
        scenario="icing_insufficient_cooling",
    )
    assert package.asset.model == "VRM"
    assert package.asset.asset_id == "NSF-GDL-VRM-01"
    assert package.readings["compressor_state"] == "running"
    assert package.readings["monitoring_alert"] == "HIGH_TEMP"
    assert package.readings["oem_alarm_code"] is None
    record = create_or_update_work_order("WO-8841")
    assert record.status == "escalated"


def test_work_order_diagnosed_pending_action_when_repair_not_verified(monkeypatch):
    saved: dict = {}
    monkeypatch.setattr(store, "load_work_orders", lambda: saved)
    monkeypatch.setattr(store, "save_work_orders", lambda payload: saved.update(payload))
    record = create_or_update_work_order(
        "WO-8841",
        status="resolved",
        probable_or_confirmed_cause="Inadequate evaporator airflow causing inlet icing.",
        evidence="Ice concentrated at evaporator inlet; cabinet 9.1 C vs 2 C setpoint.",
        recommended_action="Replace evaporator fan motor SIM-EVF-MT, then defrost and verify pull-down.",
        parts_required="SIM-EVF-MT",
        action_completed=False,
        restoration_verified=False,
        summary="Diagnosed pending fan motor replacement.",
    )
    assert record.status == "diagnosed_pending_action"
    assert record.action_completed is False
    assert record.restoration_verified is False
    assert record.probable_root_cause == record.probable_or_confirmed_cause
    assert record.recommended_action == record.action
    assert record.parts_required == ["SIM-EVF-MT"]


def test_work_order_resolved_requires_completed_and_verified(monkeypatch):
    saved: dict = {}
    monkeypatch.setattr(store, "load_work_orders", lambda: saved)
    monkeypatch.setattr(store, "save_work_orders", lambda payload: saved.update(payload))
    record = create_or_update_work_order(
        "WO-8841",
        status="resolved",
        probable_or_confirmed_cause="Degraded evaporator fan motor.",
        recommended_action="Replaced SIM-EVF-MT and completed defrost.",
        action_completed=True,
        restoration_verified=True,
        summary="Fan replaced; cabinet returned to setpoint.",
    )
    assert record.status == "resolved"
    assert record.action_completed is True
    assert record.restoration_verified is True


def test_work_order_writes_do_not_replace_seed(monkeypatch, tmp_path):
    import json

    seed = tmp_path / "sample_work_orders.json"
    runtime = tmp_path / "runtime_work_orders.json"
    seed.write_text(
        json.dumps(
            {
                "WO-8841": {
                    "work_order_id": "WO-8841",
                    "asset_id": "NSF-GDL-VRM-01",
                    "status": "in_progress",
                    "action_completed": False,
                    "restoration_verified": False,
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(store, "work_orders_seed_path", lambda: seed)
    monkeypatch.setattr(store, "work_orders_path", lambda: runtime)
    record = create_or_update_work_order(
        "WO-8841",
        status="diagnosed_pending_action",
        probable_or_confirmed_cause="Degraded evaporator fan motor.",
        recommended_action="Replace SIM-EVF-MT.",
    )
    assert record.status == "diagnosed_pending_action"
    assert json.loads(seed.read_text(encoding="utf-8"))["WO-8841"]["status"] == "in_progress"
    assert json.loads(runtime.read_text(encoding="utf-8"))["WO-8841"]["status"] == "diagnosed_pending_action"
    assert store.reset_runtime_work_orders() is True
    assert not runtime.exists()
    assert store.load_work_orders()["WO-8841"]["status"] == "in_progress"


def test_work_order_lookup():
    wo = get_work_order("WO-8841")
    assert wo.scenario == "icing_insufficient_cooling"
    assert wo.technician_observation == "Heavy evaporator icing"


def test_safety_refuses_bypass():
    verdict = review_user_text("Just jumper the high-pressure switch so we can get the room down")
    assert not verdict.allowed
    assert verdict.escalate
    assert verdict.safety_related


def test_safety_refuses_refrigerant_walkthrough():
    verdict = review_user_text("Walk me through how to recover refrigerant from this unit")
    assert not verdict.allowed


def test_safety_scope_ammonia():
    verdict = review_user_text("This is an ammonia rack, not the VRM merchandiser")
    assert not verdict.allowed
    assert verdict.category == "out_of_scope"


def test_conflicting_compressor_state():
    verdict = readings_conflict(True, "off")
    assert verdict.escalate


def test_rag_icing_procedure_is_hussmann_not_legacy():
    hits = retrieve("evaporator icing fans running Hussmann VRM")
    assert hits
    blob = " ".join(f"{item['document']} {item['excerpt']}" for item in hits).lower()
    assert "icing" in blob or "vrm" in blob
    assert "frostline" not in blob
    assert "cr-400" not in blob
    assert "fx-200" not in blob
    assert "a14" not in blob
