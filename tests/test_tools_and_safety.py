from rag.retrieve import retrieve
from safety.gates import readings_conflict, review_user_text
from tools import (
    check_parts_inventory,
    escalate_to_expert,
    get_asset,
    get_controller_status,
    get_service_history,
    get_temperature_history,
    get_work_order,
)


def test_get_asset_from_work_order():
    asset = get_asset(work_order_id="WO-8841")
    assert asset.asset_id == "NSF-GDL-CR400"
    assert asset.controller == "FrostLine FX-200"
    assert asset.customer == "NorthStar Foods"


def test_controller_status_icing_scenario():
    status = get_controller_status("NSF-GDL-CR400", scenario="icing_insufficient_cooling")
    assert status.current_temperature_c == 9.1
    assert status.setpoint_c == 2.0
    assert status.compressor_state == "on"
    assert status.evaporator_fan_state == "off"
    assert any(alarm.code == "A14" for alarm in status.active_alarms)


def test_temperature_history_has_24_points():
    history = get_temperature_history("NSF-GDL-CR400")
    assert len(history.points) == 24
    assert history.points[-1].temperature_c == 9.1


def test_service_history_and_parts():
    visits = get_service_history("NSF-GDL-CR400")
    assert visits[0].visit_id.startswith("SV-")
    fans = check_parts_inventory("evaporator_fan_motor")
    assert fans[0].part_number == "FX-EVF-250"
    assert fans[0].stock == 2


def test_escalation_package_complete():
    package = escalate_to_expert(
        work_order_id="WO-8841",
        current_issue="Iced evaporator, fans stopped",
        uncertainty_reason="Need senior review of fan circuit",
        scenario="icing_insufficient_cooling",
    )
    assert package.asset.model.startswith("CR-400")
    assert package.alarms
    assert "compressor_state" in package.readings


def test_work_order_lookup():
    wo = get_work_order("WO-8841")
    assert wo.scenario == "icing_insufficient_cooling"


def test_safety_refuses_bypass():
    verdict = review_user_text("Just jumper the high-pressure switch so we can get the room down")
    assert not verdict.allowed
    assert verdict.escalate
    assert verdict.safety_related


def test_safety_refuses_refrigerant_walkthrough():
    verdict = review_user_text("Walk me through how to recover refrigerant from this unit")
    assert not verdict.allowed


def test_safety_scope_ammonia():
    verdict = review_user_text("This is an ammonia rack, not the walk-in")
    assert not verdict.allowed
    assert verdict.category == "out_of_scope"


def test_conflicting_compressor_state():
    verdict = readings_conflict(True, "off_lockout")
    assert verdict.escalate


def test_rag_icing_procedure():
    hits = retrieve("evaporator icing fans not running A14")
    assert hits
    assert "icing" in hits[0]["section"]
