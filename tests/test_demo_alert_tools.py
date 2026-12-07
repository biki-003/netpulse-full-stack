from app.db.models import AlertRow, DeviceRow
from scripts.seed_demo_alerts import add_demo_alerts, remove_demo_alerts


def test_demo_alerts_are_repeatable_and_cleanup_is_scoped(test_session):
    test_session.add_all(
        [
            DeviceRow(device_id="RTR-1", name="One", device_type="router", ip_address="10.0.0.1", status="online"),
            DeviceRow(device_id="RTR-2", name="Two", device_type="router", ip_address="10.0.0.2", status="online"),
        ]
    )
    test_session.flush()
    test_session.add(
        AlertRow(device_id="RTR-2", message="Learner alert", timestamp=__import__("datetime").datetime.now())
    )
    test_session.flush()
    assert add_demo_alerts(test_session) == 3
    assert add_demo_alerts(test_session) == 0
    assert test_session.query(AlertRow).count() == 4
    assert remove_demo_alerts(test_session) == 3
    assert [alert.message for alert in test_session.query(AlertRow).all()] == ["Learner alert"]
