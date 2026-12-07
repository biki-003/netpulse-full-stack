import asyncio

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


def test_empty_and_populated_summaries() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    assert service.get_device_summary() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }
    service.register(DeviceCreate(device_id="B", name="B", device_type="switch", ip_address="10.0.0.2"))
    service.register(DeviceCreate(device_id="A", name="A", device_type="router", ip_address="10.0.0.1"))
    service.update_status("A", "offline")
    assert service.get_device_summary() == {
        "total_devices": 2,
        "online_count": 1,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_probe_is_simulated_and_deterministic() -> None:
    assert asyncio.run(simulate_device_probe("RTR-101")) == {
        "device_id": "RTR-101",
        "reachable": True,
        "simulated": True,
    }
