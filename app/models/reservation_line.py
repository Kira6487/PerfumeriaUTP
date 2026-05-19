from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ReservationLine:
    line_id: int
    product_id: int
    product_name: str
    quantity: Decimal
    price: Decimal
    subtotal: Decimal

    @classmethod
    def from_row(cls, row):
        quantity = row.get("quantity") or Decimal("0")
        price = row.get("price") or Decimal("0")
        return cls(
            line_id=row["line_id"],
            product_id=row["product_id"],
            product_name=row["product_name"],
            quantity=quantity,
            price=price,
            subtotal=row.get("subtotal") or quantity * price,
        )
