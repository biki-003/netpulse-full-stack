from app.logging_config import redact_sensitive_fields, safe_device_id


def test_redaction_masks_sensitive_keys_case_insensitively() -> None:
    output = redact_sensitive_fields(
        None,
        "info",
        {"Token": "DEMO-DO-NOT-USE", "device_id": "RTR-TEST"},
    )
    assert output == {"Token": "***", "device_id": "RTR-TEST"}
    assert safe_device_id("RTR-TEST") == "RTR-TEST"
    assert safe_device_id("private value") == "[redacted]"
