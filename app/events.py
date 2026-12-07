from datetime import UTC, datetime

from app.models import AlertResponse
from app.repositories.contracts import DeviceRepository
import structlog
from app.logging_config import safe_device_id

logger = structlog.get_logger(__name__)


def create_offline_alert(repository: DeviceRepository, device_id: str) -> None:
    repository.save_alert(
        AlertResponse(
            device_id=device_id,
            message=f"Device {device_id} changed from online to offline",
            timestamp=datetime.now(UTC),
        )
    )
    logger.info("offline_alert_created", device_id=safe_device_id(device_id))
