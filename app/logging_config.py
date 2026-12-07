import logging
import re

import structlog
from structlog.stdlib import BoundLogger, LoggerFactory, ProcessorFormatter


_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}
_SAFE_DEVICE_ID = re.compile(r"^[A-Za-z0-9_-]{1,50}$")


def safe_device_id(value: str) -> str:
    return value if _SAFE_DEVICE_ID.fullmatch(value) else "[redacted]"


def redact_sensitive_fields(
    logger: object, method_name: str, event_dict: dict[str, object]
) -> dict[str, object]:
    del logger, method_name
    for key in tuple(event_dict):
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def configure_logging() -> None:
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", key="timestamp", utc=True),
        structlog.processors.format_exc_info,
        redact_sensitive_fields,
    ]
    formatter = ProcessorFormatter(
        processor=structlog.processors.JSONRenderer(),
        foreign_pre_chain=shared_processors,
    )
    root = logging.getLogger()
    if not any(getattr(handler, "_netpulse_json", False) for handler in root.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        handler._netpulse_json = True  # type: ignore[attr-defined]
        root.addHandler(handler)
    root.setLevel(logging.INFO)
    structlog.configure(
        processors=[*shared_processors, ProcessorFormatter.wrap_for_formatter],
        logger_factory=LoggerFactory(),
        wrapper_class=BoundLogger,
        cache_logger_on_first_use=True,
    )
