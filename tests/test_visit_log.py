import json
from pathlib import Path

from fastapi.testclient import TestClient

from config import settings
from main import app
from tools import store

client = TestClient(app)


def _snapshot():
    paths = [
        settings.data_dir / "work_orders" / "sample_work_orders.json",
        settings.data_dir / "work_orders" / "runtime_work_orders.json",
        settings.data_dir / "work_orders" / "runtime_visit_log.json",
    ]
    return {path: path.read_bytes() if path.exists() else None for path in paths}


def _isolate(monkeypatch, tmp_path: Path):
    seed = tmp_path / "sample_work_orders.json"
    runtime = tmp_path / "runtime_work_orders.json"
    log = tmp_path / "runtime_visit_log.json"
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
    monkeypatch.setattr(store, "visit_log_path", lambda: log)
    return seed, runtime, log


def test_operational_record_is_separate_from_assignment(monkeypatch, tmp_path):
    before = _snapshot()
    _isolate(monkeypatch, tmp_path)
    session = client.get("/api/session").json()["work_order"]
    record = client.get("/api/work-orders/WO-8841").json()
    assert session["symptom_intake"]
    assert session["technician_observation"] == "Heavy evaporator icing"
    assert "symptom_intake" not in record
    assert record["status"] == "in_progress"
    assert record["action_completed"] is False
    assert _snapshot() == before


def test_visit_log_dedupes_and_separates_orders(monkeypatch, tmp_path):
    before = _snapshot()
    seed, runtime, log = _isolate(monkeypatch, tmp_path)
    seed_bytes = seed.read_bytes()
    event = {
        "id": "reporte:WO-8841",
        "source": "cliente",
        "type": "reporte",
        "description": "Reporte inicial",
        "status": "registrado",
    }
    first = client.post("/api/work-orders/WO-8841/log", json={"events": [event, event]})
    assert first.status_code == 200
    assert len(first.json()["events"]) == 1
    again = client.post("/api/work-orders/WO-8841/log", json={"events": [event]})
    assert len(again.json()["events"]) == 1
    other = client.post(
        "/api/work-orders/WO-8842/log",
        json={
            "events": [
                {
                    "id": "reporte:WO-8842",
                    "source": "cliente",
                    "type": "reporte",
                    "description": "Otra orden",
                    "status": "registrado",
                }
            ]
        },
    )
    assert other.status_code == 200
    assert client.get("/api/work-orders/WO-8841/log").json()["events"][0]["description"] == "Reporte inicial"
    assert "Otra orden" not in json.dumps(client.get("/api/work-orders/WO-8841/log").json())
    assert seed.read_bytes() == seed_bytes
    assert not runtime.exists()
    stored = json.loads(log.read_text(encoding="utf-8"))
    assert "sk_" not in json.dumps(stored)
    assert _snapshot() == before


def test_visit_log_rejects_bad_events_and_redacts(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    bad = client.post(
        "/api/work-orders/WO-8841/log",
        json={"events": [{"id": "ok", "source": "nadie", "type": "x", "description": "x", "status": "y"}]},
    )
    assert bad.status_code == 422
    secret = "clave " + "sk_" + ("a" * 8)
    cleaned = store.sanitize_visit_event(
        "WO-8841",
        {
            "id": "secreto",
            "source": "asistente",
            "type": "nota",
            "description": secret,
            "status": "registrado",
        },
    )
    assert "sk_" not in cleaned["description"]


def test_pending_repair_verification_and_resolution(monkeypatch, tmp_path):
    before = _snapshot()
    _isolate(monkeypatch, tmp_path)
    pending = client.post(
        "/api/tools/create_or_update_work_order",
        json={
            "work_order_id": "WO-8841",
            "status": "diagnosed_pending_action",
            "probable_or_confirmed_cause": "Motor del ventilador degradado.",
            "recommended_action": "Reemplazar el motor.",
            "action_completed": False,
            "restoration_verified": False,
        },
    )
    assert pending.status_code == 200
    saved = client.get("/api/work-orders/WO-8841").json()
    assert saved["status"] == "diagnosed_pending_action"
    assert saved["action_completed"] is False
    assert saved["restoration_verified"] is False

    waiting = client.post(
        "/api/tools/create_or_update_work_order",
        json={
            "work_order_id": "WO-8841",
            "status": "diagnosed_pending_action",
            "action_completed": True,
            "restoration_verified": False,
        },
    )
    assert waiting.status_code == 200
    checked = client.get("/api/work-orders/WO-8841").json()
    assert checked["status"] == "diagnosed_pending_action"
    assert checked["action_completed"] is True
    assert checked["restoration_verified"] is False

    resolved = client.post(
        "/api/tools/create_or_update_work_order",
        json={
            "work_order_id": "WO-8841",
            "status": "resolved",
            "action_completed": True,
            "restoration_verified": True,
        },
    )
    assert resolved.status_code == 200
    done = client.get("/api/work-orders/WO-8841").json()
    assert done["status"] == "resolved"
    assert done["action_completed"] is True
    assert done["restoration_verified"] is True
    assert _snapshot() == before


def test_escalation_persists_status(monkeypatch, tmp_path):
    before = _snapshot()
    _isolate(monkeypatch, tmp_path)
    response = client.post(
        "/api/tools/escalate_to_expert",
        json={
            "work_order_id": "WO-8841",
            "current_issue": "La vitrina no mantiene la temperatura.",
            "uncertainty_reason": "Se necesita un especialista.",
            "safety_related": False,
        },
    )
    assert response.status_code == 200
    package = response.json()
    assert package["escalation_id"].startswith("ESC-")
    record = client.get("/api/work-orders/WO-8841").json()
    assert record["status"] == "escalated"
    assert _snapshot() == before
