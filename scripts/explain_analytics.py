from app.db.database import SessionLocal
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def main() -> None:
    with SessionLocal() as session:
        for finding in SQLAlchemyDeviceRepository(session).explain_analytics_plan():
            print(finding)


if __name__ == "__main__":
    main()
