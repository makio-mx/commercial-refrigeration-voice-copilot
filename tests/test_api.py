import json

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_session_demo():
    data = client.get("/api/session").json()
    assert data["work_order"]["work_order_id"] == "WO-8841"
    assert data["work_order"]["work_order_id_spoken"] == "doble u, o, guion, ocho, ocho, cuatro, uno"
    assert data["work_order"]["technician_observation"] == "Heavy evaporator icing"
    assert data["asset"]["asset_id"] == "NSF-GDL-VRM-01"
    assert data["asset"]["manufacturer"] == "Hussmann"
    assert data["asset"]["model"] == "VRM"
    assert data["controller"]["current_temperature_c"] == 9.1
    assert data["controller"]["compressor_state"] == "running"
    assert data["controller"]["evaporator_fan_state"] == "running"
    assert data["controller"]["monitoring_alert"] == "HIGH_TEMP"
    assert data["controller"]["oem_alarm_code"] is None
    assert data["controller"]["active_alarms"] == []
    blob = str(data).lower()
    for needle in ("cr-400", "cr400", "frostline", "fx-200", "a14", "nsf-gdl-cr400"):
        assert needle not in blob


def test_tool_webhook():
    data = client.post(
        "/api/tools",
        json={"name": "get_asset", "arguments": {"work_order_id": "WO-8841"}},
    ).json()
    assert data["model"] == "VRM"
    assert data["asset_id"] == "NSF-GDL-VRM-01"
    assert data["manufacturer"] == "Hussmann"


def test_empty_telemetry_args_use_live_demo_asset_not_stale_env(monkeypatch):
    import main

    monkeypatch.setattr(main.settings, "demo_asset_id", "NSF-GDL-CR400")
    status = client.post("/api/tools", json={"name": "get_controller_status", "arguments": {}})
    assert status.status_code == 200
    assert status.json()["asset_id"] == "NSF-GDL-VRM-01"
    history = client.post("/api/tools", json={"name": "get_service_history", "arguments": {}})
    assert history.status_code == 200
    assert history.json()[0]["visit_id"].startswith("SV-")


def test_work_order_argument_resolves_asset_without_asset_id():
    status = client.post(
        "/api/tools",
        json={"name": "get_controller_status", "arguments": {"work_order_id": "WO-8841"}},
    )
    assert status.status_code == 200
    assert status.json()["asset_id"] == "NSF-GDL-VRM-01"


def test_session_asset_context_used_when_demo_ids_are_invalid(monkeypatch):
    import main

    monkeypatch.setattr(main.settings, "demo_work_order_id", "WO-MISSING")
    monkeypatch.setattr(main.settings, "demo_asset_id", "NSF-GDL-CR400")
    missing = client.post("/api/tools", json={"name": "get_controller_status", "arguments": {}})
    assert missing.status_code == 400
    assert missing.json()["detail"] == "Unable to determine asset_id for this tool call."

    from_session = client.post(
        "/api/tools",
        json={
            "name": "get_controller_status",
            "arguments": {},
            "asset_id": "NSF-GDL-VRM-01",
        },
    )
    assert from_session.status_code == 200
    assert from_session.json()["asset_id"] == "NSF-GDL-VRM-01"

    from_session_wo = client.post(
        "/api/tools",
        json={
            "name": "get_service_history",
            "arguments": {},
            "work_order_id": "WO-8841",
        },
    )
    assert from_session_wo.status_code == 200
    assert from_session_wo.json()[0]["visit_id"].startswith("SV-")


def test_retired_explicit_asset_is_not_replaced():
    response = client.post(
        "/api/tools",
        json={"name": "get_controller_status", "arguments": {"asset_id": "NSF-GDL-CR400"}},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Unable to determine asset_id for this tool call."


def test_empty_get_asset_and_parts_and_escalate_resolve_vrm(monkeypatch, tmp_path):
    from tools import store

    path = tmp_path / "sample_work_orders.json"
    path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(store, "work_orders_path", lambda: path)

    asset = client.post("/api/tools", json={"name": "get_asset", "arguments": {}})
    assert asset.status_code == 200
    assert asset.json()["asset_id"] == "NSF-GDL-VRM-01"

    parts = client.post(
        "/api/tools",
        json={"name": "check_parts_inventory", "arguments": {"query": "evaporator_fan_motor"}},
    )
    assert parts.status_code == 200
    assert parts.json()[0]["part_number"] == "SIM-EVF-MT"

    pack = client.post(
        "/api/tools",
        json={
            "name": "escalate_to_expert",
            "arguments": {
                "current_issue": "Need senior review",
                "uncertainty_reason": "Test",
            },
        },
    )
    assert pack.status_code == 200
    assert pack.json()["asset"]["asset_id"] == "NSF-GDL-VRM-01"
    saved = client.post(
        "/api/tools",
        json={"name": "create_or_update_work_order", "arguments": {"work_order_id": "WO-8841"}},
    )
    assert saved.status_code == 200
    assert saved.json()["status"] == "escalated"


def test_settings_replaces_retired_demo_asset_id(monkeypatch):
    monkeypatch.setenv("DEMO_ASSET_ID", "NSF-GDL-CR400")
    from config import Settings

    assert Settings().demo_asset_id == "NSF-GDL-VRM-01"


def test_controller_and_history_tools_match_vrm_fixture():
    status = client.post(
        "/api/tools",
        json={"name": "get_controller_status", "arguments": {"asset_id": "NSF-GDL-VRM-01"}},
    ).json()
    assert status["current_temperature_c"] == 9.1
    assert status["setpoint_c"] == 2.0
    assert status["compressor_state"] == "running"
    assert status["evaporator_fan_state"] == "running"
    assert status["monitoring_alert"] == "HIGH_TEMP"
    assert status["oem_alarm_code"] is None

    history = client.post(
        "/api/tools",
        json={"name": "get_temperature_history", "arguments": {"asset_id": "NSF-GDL-VRM-01"}},
    ).json()
    assert history["points"][-1]["temperature_c"] == 9.1

    visits = client.post(
        "/api/tools",
        json={"name": "get_service_history", "arguments": {"asset_id": "NSF-GDL-VRM-01"}},
    ).json()
    assert visits[0]["visit_id"].startswith("SV-")


def test_unknown_tool_is_http_error():
    response = client.post("/api/tools", json={"name": "not_a_tool", "arguments": {}})
    assert response.status_code == 404
    assert "Unknown tool" in response.json()["detail"]


def test_update_work_order_unknown_id_fails():
    response = client.post(
        "/api/tools",
        json={
            "name": "create_or_update_work_order",
            "arguments": {"work_order_id": "WO-NOPE", "status": "resolved"},
        },
    )
    assert response.status_code == 400
    assert "Unknown work_order_id" in response.json()["detail"]


def test_create_work_order_coerces_unverified_resolved(monkeypatch, tmp_path):
    from tools import store

    path = tmp_path / "sample_work_orders.json"
    path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(store, "work_orders_path", lambda: path)
    response = client.post(
        "/api/tools",
        json={
            "name": "create_or_update_work_order",
            "arguments": {
                "work_order_id": "WO-8841",
                "status": "resolved",
                "probable_or_confirmed_cause": "Evaporator ice blockage",
                "recommended_action": "Manual defrost",
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "diagnosed_pending_action"
    assert body["action_completed"] is False
    assert body["restoration_verified"] is False


def test_escalate_unknown_work_order_fails():
    response = client.post(
        "/api/tools",
        json={"name": "escalate_to_expert", "arguments": {"work_order_id": "WO-NOPE"}},
    )
    assert response.status_code == 400
    assert "Unknown work_order_id" in response.json()["detail"]


def test_conversation_log(tmp_path, monkeypatch):
    import conversations

    monkeypatch.setattr(conversations, "_path", lambda: tmp_path / "sessions.jsonl")
    response = client.post(
        "/api/conversations",
        json={
            "event": "started",
            "conversation_id": "conv_test_123",
            "work_order_id": "WO-8841",
            "asset_id": "NSF-GDL-VRM-01",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == "conv_test_123"
    assert body["event"] == "started"
    log = (tmp_path / "sessions.jsonl").read_text(encoding="utf-8")
    assert "conv_test_123" in log


def test_tool_invoke_logs_completed_and_failed_outcomes(tmp_path, monkeypatch):
    import conversations

    path = tmp_path / "sessions.jsonl"
    monkeypatch.setattr(conversations, "_path", lambda: path)
    ok = client.post("/api/tools", json={"name": "get_asset", "arguments": {"work_order_id": "WO-8841"}})
    assert ok.status_code == 200
    bad = client.post(
        "/api/tools",
        json={"name": "get_controller_status", "arguments": {"asset_id": "NSF-GDL-CR400"}},
    )
    assert bad.status_code == 400
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    invokes = [row for row in rows if row.get("event") == "tool_invoke"]
    assert any(row.get("tool") == "get_asset" and row.get("outcome") == "completed" for row in invokes)
    assert any(row.get("tool") == "get_controller_status" and row.get("outcome") == "failed" for row in invokes)


def test_console_client_tools_throw_and_keep_conversation_id():
    from config import settings

    html = (settings.web_dir / "index.html").read_text(encoding="utf-8")
    js = (settings.web_dir / "console.js").read_text(encoding="utf-8")
    css = (settings.web_dir / "styles.css").read_text(encoding="utf-8")
    for state in ("disconnected", "connecting", "listening", "speaking"):
        assert state in html.lower() or state in js.lower()
        assert f'data-state="{state}"' in css or f'[data-state="{state}"]' in css
    assert 'id="btn-start"' in html
    assert 'id="btn-end"' in html
    assert "NotAllowedError" in js
    assert "ElevenLabs no pudo iniciar la sesión" in js
    assert "conversation.getId" in js
    assert "throw err" in js
    assert 'name failed:' in js or "${name} failed:" in js
    assert "sessionContext" in js
    assert "session?.work_order?.work_order_id" in js
    assert "session?.asset?.asset_id" in js
    assert "diagnosed_pending_action" in js or "action_completed" in js
    assert 'outcome = "completed"' in js
    assert 'outcome = "cancelled"' in js
    assert 'outcome = "failed"' in js


def test_client_tool_interruption_mode_preserves_schemas():
    from elevenlabs.client_tools import CLIENT_TOOLS, DISABLE_DURING_TOOL, PROTECTED_INTERRUPTION_TOOLS

    by_name = {tool["name"]: tool for tool in CLIENT_TOOLS}
    for name in PROTECTED_INTERRUPTION_TOOLS:
        assert by_name[name]["interruption_mode"] == DISABLE_DURING_TOOL
    for name in ("retrieve_knowledge", "set_diagnostic_step", "record_reading"):
        assert by_name[name]["interruption_mode"] == "allow"
    assert by_name["get_controller_status"]["parameters"]["required"] == []
    assert set(by_name["get_controller_status"]["parameters"]["properties"]) == {"asset_id", "scenario"}
    assert by_name["get_asset"]["parameters"]["required"] == []
    assert set(by_name["get_asset"]["parameters"]["properties"]) == {"work_order_id", "asset_id"}
    assert by_name["check_parts_inventory"]["parameters"]["required"] == ["query"]
    assert by_name["create_or_update_work_order"]["parameters"]["required"] == ["work_order_id"]
    assert by_name["escalate_to_expert"]["parameters"]["required"] == ["current_issue", "uncertainty_reason"]
