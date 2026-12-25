from datetime import timezone
from pydantic import BaseModel


class DeliveryDto(BaseModel):
    arrivedAt: str | None = None
    arrivedBy: str | None = None
    deliveredAt: str | None = None
    deliveredBy: str | None = None
    receivedAt: str | None = None
    receivedBy: str | None = None


def stamp(value):
    # SQLite test fixtures return naive datetimes; all new values originate in UTC.
    return value.replace(tzinfo=value.tzinfo or timezone.utc).isoformat() if value else None


def delivery_dto(request):
    return DeliveryDto(
        arrivedAt=stamp(request.destination_arrived_at), arrivedBy=request.destination_arrived_by,
        deliveredAt=stamp(request.delivered_at), deliveredBy=request.delivered_by,
        receivedAt=stamp(request.received_at), receivedBy=request.received_by,
    ).model_dump()
