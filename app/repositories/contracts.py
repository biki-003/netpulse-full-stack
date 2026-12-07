from typing import Protocol

from app.models import AlertResponse, DeviceCreate, DeviceResponse


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceCreate) -> DeviceResponse: ...

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def update_status(self, device_id: str, status: str) -> DeviceResponse: ...

    def save_alert(self, alert: AlertResponse) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...

    def get_analytics(self) -> dict[str, object]: ...
