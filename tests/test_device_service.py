import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


def device(status: str = "online", device_id: str = "RTR-101") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status=status,
    )


def test_registration_and_duplicate() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    service.register(device())
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device())


def test_missing_device_raises_domain_error() -> None:
    with pytest.raises(DeviceNotFoundError):
        DeviceService(InMemoryDeviceRepository()).get_device("missing")


def test_only_online_to_offline_transition_creates_alert() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    service.register(device(status="offline"))
    assert service.list_alerts() == []
    service.register(device(device_id="RTR-102"))
    service.update_status("RTR-102", "offline")
    service.update_status("RTR-102", "offline")
    assert len(service.list_alerts()) == 1


def test_in_memory_repository_supports_service_filters() -> None:
    service = DeviceService(InMemoryDeviceRepository())
    service.register(device(device_id="RTR-102"))
    service.register(device(device_id="RTR-101"))
    service.update_status("RTR-102", "offline")
    assert [item.device_id for item in service.list_devices()] == ["RTR-101", "RTR-102"]
    assert [item.device_id for item in service.list_devices(status="offline", search="branch")] == ["RTR-102"]
    assert [item.device_id for item in service.list_devices(limit=1, offset=1)] == ["RTR-102"]
