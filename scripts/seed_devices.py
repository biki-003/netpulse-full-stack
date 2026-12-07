from app.db.database import SessionLocal
from app.db.models import DeviceRow

SEED = [
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def main() -> None:
    created = skipped = 0
    with SessionLocal.begin() as session:
        for name, device_type, ip, status in SEED:
            exists = session.query(DeviceRow).filter_by(ip_address=ip).first()
            if exists:
                skipped += 1
                continue
            session.add(
                DeviceRow(
                    device_id=f"DEMO-{ip.replace('.', '-')}",
                    name=name,
                    device_type=device_type,
                    ip_address=ip,
                    status=status,
                )
            )
            created += 1
        total = session.query(DeviceRow).count() + created
    print(f"Inserted: {created}; skipped: {skipped}; current total: {total}")


if __name__ == "__main__":
    main()
