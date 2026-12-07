from sqlalchemy import and_, case, func, or_, select, text
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceCreate, DeviceResponse


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    def add_device(self, device: DeviceCreate) -> DeviceResponse:
        row = DeviceRow(**device.model_dump())
        self.session.add(row)
        self.session.flush()
        return self._device(row)

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        statement = select(DeviceRow)
        if status:
            statement = statement.where(DeviceRow.status == status)
        if device_type:
            statement = statement.where(DeviceRow.device_type == device_type)
        if search:
            term = f"%{search}%"
            statement = statement.where(
                or_(
                    DeviceRow.device_id.ilike(term),
                    DeviceRow.name.ilike(term),
                    DeviceRow.ip_address.ilike(term),
                )
            )
        statement = statement.order_by(DeviceRow.device_id)
        if limit is not None:
            statement = statement.limit(limit)
        if offset:
            statement = statement.offset(offset)
        rows = self.session.scalars(statement).all()
        return [self._device(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self.session.get(DeviceRow, device_id)
        return self._device(row) if row else None

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        row = self.session.get(DeviceRow, device_id)
        if row is None:
            raise LookupError(f"Device {device_id} is missing")
        row.status = status
        self.session.flush()
        return self._device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        row = AlertRow(**alert.model_dump())
        self.session.add(row)
        self.session.flush()
        return AlertResponse.model_validate(row, from_attributes=True)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self.session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [AlertResponse.model_validate(row, from_attributes=True) for row in rows]

    def get_analytics(self) -> dict[str, object]:
        totals = self.session.execute(
            select(
                func.count(DeviceRow.device_id),
                func.sum(case((DeviceRow.status == "online", 1), else_=0)),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)),
            )
        ).one()
        by_type = self.session.execute(
            select(
                DeviceRow.device_type,
                func.sum(case((DeviceRow.status == "online", 1), else_=0)),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)),
            ).group_by(DeviceRow.device_type).order_by(DeviceRow.device_type)
        ).all()
        alert_counts = (
            select(
                DeviceRow.device_id.label("device_id"),
                DeviceRow.name.label("name"),
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
        )
        all_alert_counts = [
            {"device_id": row.device_id, "name": row.name, "alert_count": row.alert_count}
            for row in self.session.execute(alert_counts.order_by(DeviceRow.device_id))
        ]
        repeated = [
            {"device_id": row.device_id, "name": row.name, "alert_count": row.alert_count}
            for row in self.session.execute(
                alert_counts.having(func.count(AlertRow.id) > 1).order_by(
                    func.count(AlertRow.id).desc(), DeviceRow.device_id
                )
            )
        ]
        ranked_alerts = (
            select(
                AlertRow.id.label("id"),
                AlertRow.device_id.label("device_id"),
                AlertRow.message.label("message"),
                AlertRow.timestamp.label("timestamp"),
                func.row_number()
                .over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                )
                .label("rank"),
            )
            .subquery()
        )
        latest = self.session.execute(
            select(
                ranked_alerts.c.id,
                ranked_alerts.c.device_id,
                DeviceRow.name.label("device_name"),
                ranked_alerts.c.message,
                ranked_alerts.c.timestamp,
            )
            .join(DeviceRow, DeviceRow.device_id == ranked_alerts.c.device_id)
            .where(ranked_alerts.c.rank == 1)
            .order_by(ranked_alerts.c.timestamp.desc(), ranked_alerts.c.id.desc())
        ).all()
        active_network_devices = self.session.scalar(
            select(func.count()).select_from(DeviceRow).where(
                and_(
                    DeviceRow.status == "online",
                    or_(DeviceRow.device_type == "router", DeviceRow.device_type == "switch"),
                )
            )
        )
        total_alerts = self.session.scalar(select(func.count(AlertRow.id))) or 0
        return {
            "total_devices": totals[0] or 0,
            "online_count": totals[1] or 0,
            "offline_count": totals[2] or 0,
            "online_network_devices": active_network_devices or 0,
            "by_type": [
                {"device_type": row[0], "online_count": row[1] or 0, "offline_count": row[2] or 0}
                for row in by_type
            ],
            "total_alerts": total_alerts or 0,
            "alert_counts_per_device": all_alert_counts,
            "repeated_alert_devices": repeated,
            "latest_alerts": [
                {
                    "id": row.id,
                    "device_id": row.device_id,
                    "device_name": row.device_name,
                    "message": row.message,
                    "timestamp": row.timestamp,
                }
                for row in latest
            ],
        }

    def explain_analytics_plan(self) -> list[str]:
        statement = select(AlertRow.device_id, func.count(AlertRow.id)).group_by(AlertRow.device_id)
        sql = str(statement.compile(self.session.get_bind(), compile_kwargs={"literal_binds": True}))
        rows = self.session.execute(text(f"EXPLAIN QUERY PLAN {sql}")).all()
        return [str(row[-1]) for row in rows]
