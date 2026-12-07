import argparse
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.db.database import SessionLocal, engine
from app.db.models import AlertRow, DeviceRow

DEMO_PREFIX = "[DEMO-HANDS-ON-7]"
DATABASE_FILE = Path("netpulse.db")
BACKUP_FILE = Path("netpulse-before-demo-alerts.db")


def add_demo_alerts(session) -> int:
    devices = session.query(DeviceRow).order_by(DeviceRow.device_id).limit(2).all()
    if not devices:
        raise ValueError("No devices are available; register at least one device first.")
    created = 0
    now = datetime.now(UTC)
    for index, device in enumerate(devices):
        repeats = 2 if index == 0 else 1
        for sequence in range(repeats):
            message = f"{DEMO_PREFIX} sample alert {sequence + 1}"
            exists = session.query(AlertRow).filter_by(
                device_id=device.device_id, message=message
            ).first()
            if exists:
                continue
            session.add(
                AlertRow(
                    device_id=device.device_id,
                    message=message,
                    timestamp=now - timedelta(minutes=sequence),
                )
            )
            created += 1
    session.flush()
    return created


def remove_demo_alerts(session) -> int:
    return (
        session.query(AlertRow)
        .filter(AlertRow.message.like(f"{DEMO_PREFIX}%"))
        .delete(synchronize_session=False)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Safely add or remove marked demo alerts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove only marked demo alert rows")
    args = parser.parse_args()
    if not DATABASE_FILE.exists():
        raise SystemExit("netpulse.db does not exist; start the app and add sample devices first.")

    if not args.cleanup and not BACKUP_FILE.exists():
        with sqlite3.connect(DATABASE_FILE) as source, sqlite3.connect(BACKUP_FILE) as backup:
            source.backup(backup)
        print(f"Database backup: {BACKUP_FILE.resolve()}")

    with SessionLocal.begin() as session:
        if args.cleanup:
            deleted = remove_demo_alerts(session)
            print(f"Removed {deleted} marked demo alerts; all other records were left unchanged.")
            return

        try:
            created = add_demo_alerts(session)
        except ValueError as error:
            raise SystemExit(str(error)) from error
        print(f"Created {created} marked alerts; repeated execution creates no duplicates.")


if __name__ == "__main__":
    main()
