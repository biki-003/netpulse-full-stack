import structlog

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db import models
from app.logging_config import configure_logging
from app.logging_config import safe_device_id
from app.middleware.request_id import RequestIDMiddleware
from app.routes.devices import create_devices_router
from app.routes.analytics import router as analytics_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

from contextlib import asynccontextmanager

configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NetPulse", lifespan=lifespan)
app.add_middleware(RequestIDMiddleware)
app.include_router(create_devices_router())
app.include_router(analytics_router)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_exists_handler(request: Request, error: DeviceAlreadyExistsError) -> JSONResponse:
    structlog.get_logger(__name__).warning(
        "domain_error", error_type=type(error).__name__, device_id=safe_device_id(str(error))
    )
    return JSONResponse(status_code=409, content={"detail": f"Device {error} already exists"})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, error: DeviceNotFoundError) -> JSONResponse:
    structlog.get_logger(__name__).warning(
        "domain_error", error_type=type(error).__name__, device_id=safe_device_id(str(error))
    )
    return JSONResponse(status_code=404, content={"detail": f"Device {error} not found"})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
