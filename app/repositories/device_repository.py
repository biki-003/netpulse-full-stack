from app.models import AlertResponse, DeviceCreate, DeviceResponse


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceCreate) -> DeviceResponse:
        saved = DeviceResponse.model_validate(device)
        self._devices[saved.device_id] = saved
        return saved.model_copy(deep=True)

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = sorted(self._devices.values(), key=lambda device: device.device_id)
        if status:
            devices = [device for device in devices if device.status == status]
        if device_type:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            term = search.lower()
            devices = [
                device for device in devices
                if any(term in value.lower() for value in (device.device_id, device.name, device.ip_address))
            ]
        devices = devices[offset : offset + limit if limit is not None else None]
        return [device.model_copy(deep=True) for device in devices]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device else None

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        self._devices[device_id] = self._devices[device_id].model_copy(update={"status": status})
        return self._devices[device_id].model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self._alerts.append(alert.model_copy(deep=True))
        return alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy(deep=True) for alert in self._alerts]

    def get_analytics(self) -> dict[str, object]:
        devices = self.list_devices()
        alerts = self.list_alerts()
        by_type: dict[str, dict[str, object]] = {}
        for device in devices:
            row = by_type.setdefault(
                device.device_type,
                {"device_type": device.device_type, "online_count": 0, "offline_count": 0},
            )
            row[f"{device.status}_count"] = int(row[f"{device.status}_count"]) + 1
        alert_counts = {
            device.device_id: sum(alert.device_id == device.device_id for alert in alerts)
            for device in devices
        }
        counts = [
            {"device_id": device.device_id, "name": device.name, "alert_count": alert_counts[device.device_id]}
            for device in devices
        ]
        latest = {}
        for alert in alerts:
            if alert.device_id not in latest or alert.timestamp > latest[alert.device_id].timestamp:
                latest[alert.device_id] = alert
        device_names = {device.device_id: device.name for device in devices}
        return {
            "total_devices": len(devices),
            "online_count": sum(device.status == "online" for device in devices),
            "offline_count": sum(device.status == "offline" for device in devices),
            "online_network_devices": sum(
                device.status == "online" and device.device_type in {"router", "switch"} for device in devices
            ),
            "by_type": [by_type[key] for key in sorted(by_type)],
            "total_alerts": len(alerts),
            "alert_counts_per_device": counts,
            "repeated_alert_devices": [row for row in counts if row["alert_count"] > 1],
            "latest_alerts": [
                {
                    "device_id": alert.device_id,
                    "device_name": device_names[alert.device_id],
                    "message": alert.message,
                    "timestamp": alert.timestamp,
                }
                for alert in sorted(latest.values(), key=lambda item: item.timestamp, reverse=True)
            ],
        }
