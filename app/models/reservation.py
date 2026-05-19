from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from .reservation_line import ReservationLine


@dataclass
class Reservation:
    reserv_id: int
    user_id: int
    system_date: datetime | None
    planning_date: date
    status: str
    status_description: str
    user_name: str
    customer_name: str
    lines: int
    total_quantity: Decimal
    total_amount: Decimal
    details: list[ReservationLine] = field(default_factory=list)

    @classmethod
    def from_row(cls, row):
        return cls(
            reserv_id=row["reserv_id"],
            user_id=row["user_id"],
            system_date=row.get("system_date"),
            planning_date=row["planning_date"],
            status=row["status"],
            status_description=row["status_description"],
            user_name=row["user_name"],
            customer_name=row["customer_name"],
            lines=row.get("lines") or 0,
            total_quantity=row.get("total_quantity") or Decimal("0"),
            total_amount=row.get("total_amount") or Decimal("0"),
        )
