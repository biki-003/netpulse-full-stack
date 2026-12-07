from datetime import UTC, datetime

from app.db.models import AlertRow, DeviceRow
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def test_analytics_includes_empty_devices_and_latest_repeated_alerts(test_session) -> None:
    test_session.add_all(
        [
            DeviceRow(device_id="RTR-1", name="Router", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="SW-1", name="Switch", device_type="switch", ip_address="10.0.0.2", status="offline"),
        ]
    )
    test_session.flush()
    test_session.add_all(
        [
            AlertRow(device_id="RTR-1", message="old", timestamp=datetime(2025, 1, 1, tzinfo=UTC)),
            AlertRow(device_id="RTR-1", message="new", timestamp=datetime(2025, 1, 2, tzinfo=UTC)),
        ]
    )
    test_session.flush()
    result = SQLAlchemyDeviceRepository(test_session).get_analytics()
    assert result["total_devices"] == 2
    assert result["total_alerts"] == 2
    assert result["alert_counts_per_device"] == [
        {"device_id": "RTR-1", "name": "Router", "alert_count": 2},
        {"device_id": "SW-1", "name": "Switch", "alert_count": 0},
    ]
    assert result["repeated_alert_devices"][0]["device_id"] == "RTR-1"
    assert result["latest_alerts"][0]["message"] == "new"


def test_empty_analytics_is_zeroed(test_session) -> None:
    result = SQLAlchemyDeviceRepository(test_session).get_analytics()
    assert result["total_devices"] == 0
    assert result["total_alerts"] == 0
    assert result["latest_alerts"] == []


def test_query_plan_is_inspectable_without_adding_unjustified_index(test_session):
    plan = SQLAlchemyDeviceRepository(test_session).explain_analytics_plan()
    assert plan
    assert any("alerts" in line.lower() for line in plan)


def test_analytics_endpoint_reflects_device_transition(client) -> None:
    created = client.post(
        "/devices",
        json={
            "device_id": "API-RTR-7",
            "name": "Analytics Router",
            "device_type": "router",
            "ip_address": "10.7.0.1",
        },
    )
    assert created.status_code == 201
    assert client.patch("/devices/API-RTR-7/status", json={"status": "offline"}).status_code == 200
    response = client.get("/analytics/devices")
    assert response.status_code == 200
    analytics = response.json()
    assert analytics["total_devices"] == 1
    assert analytics["offline_count"] == 1
    assert analytics["total_alerts"] == 1
    assert analytics["repeated_alert_devices"] == []
    assert analytics["latest_alerts"][0]["device_id"] == "API-RTR-7"
