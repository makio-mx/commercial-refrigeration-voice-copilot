from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_session_demo():
    data = client.get("/api/session").json()
    assert data["work_order"]["work_order_id"] == "WO-8841"
    assert data["asset"]["asset_id"] == "NSF-GDL-CR400"
    assert data["controller"]["current_temperature_c"] == 9.1


def test_tool_webhook():
    data = client.post(
        "/api/tools",
        json={"name": "get_asset", "arguments": {"work_order_id": "WO-8841"}},
    ).json()
    assert data["model"] == "CR-400 Walk-In Cooler"
