from app.events import create_offline_alert
from app.models import AlertResponse, DeviceCreate, DeviceResponse
from app.repositories.contracts import DeviceRepository
import structlog
from app.logging_config import safe_device_id

logger = structlog.get_logger(__name__)


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        logger.info("device_registration_requested", device_id=safe_device_id(device.device_id))
        if self.repository.get_device(device.device_id):
            raise DeviceAlreadyExistsError(device.device_id)
        saved = self.repository.add_device(device)
        logger.info("device_registered", device_id=safe_device_id(device.device_id))
        return saved

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        return self.repository.list_devices(status, device_type, search, limit, offset)

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if not device:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        current = self.get_device(device_id)
        updated = self.repository.update_status(device_id, status)
        if current.status != status:
            logger.info("device_status_changed", device_id=safe_device_id(device_id), status=status)
        if current.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()

    def get_device_summary(self) -> dict[str, object]:
        devices = self.repository.list_devices()
        counts = {"online": 0, "offline": 0}
        device_types: set[str] = set()
        for device in devices:
            counts[device.status] += 1
            device_types.add(device.device_type)
        return {
            "total_devices": len(devices),
            "online_count": counts["online"],
            "offline_count": counts["offline"],
            "device_types": sorted(device_types),
        }

    def get_analytics(self) -> dict[str, object]:
        return self.repository.get_analytics()
