from typing import Annotated

from fastapi import APIRouter, Depends

from app.dependencies import get_device_service
from app.services.device_service import DeviceService

router = APIRouter()
Service = Annotated[DeviceService, Depends(get_device_service)]


@router.get("/analytics/devices")
def device_analytics(service: Service) -> dict[str, object]:
    return service.get_analytics()
