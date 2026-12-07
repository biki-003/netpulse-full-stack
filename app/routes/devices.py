from typing import Annotated

from fastapi import APIRouter, Depends, Query
from app.models_summary import DeviceSummary

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.services.device_service import (
    DeviceService,
)
from app.services.probe import simulate_device_probe
from app.dependencies import get_device_service

Service = Annotated[DeviceService, Depends(get_device_service)]


def create_devices_router() -> APIRouter:
    router = APIRouter()

    @router.post("/devices", response_model=DeviceResponse, status_code=201, responses={409: {"description": "Device ID already exists"}})
    def register(device: DeviceCreate, service: Service) -> DeviceResponse:
        return service.register(device)

    @router.get("/devices/summary", response_model=DeviceSummary)
    def summary(service: Service) -> dict[str, object]:
        return service.get_device_summary()

    @router.get("/devices/{device_id}/probe", responses={404: {"description": "Device not found"}})
    async def probe(device_id: str, service: Service) -> dict[str, str | bool]:
        service.get_device(device_id)
        return await simulate_device_probe(device_id)

    @router.get("/devices", response_model=list[DeviceResponse])
    def list_devices(
        service: Service,
        status: str | None = Query(default=None, pattern="^(online|offline)$"),
        device_type: str | None = Query(default=None, pattern="^(router|switch|server)$"),
        search: str | None = None,
        limit: int | None = Query(default=None, ge=1, le=100),
        offset: int | None = Query(default=None, ge=0),
    ) -> list[DeviceResponse]:
        page_size = 20 if offset is not None and limit is None else limit
        return service.list_devices(status, device_type, search, page_size, offset or 0)

    @router.get("/devices/{device_id}", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
    def get_device(device_id: str, service: Service) -> DeviceResponse:
        return service.get_device(device_id)

    @router.patch("/devices/{device_id}/status", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
    def update_status(device_id: str, update: StatusUpdate, service: Service) -> DeviceResponse:
        return service.update_status(device_id, update.status)

    @router.get("/alerts", response_model=list[AlertResponse])
    def alerts(service: Service) -> list[AlertResponse]:
        return service.list_alerts()

    return router
