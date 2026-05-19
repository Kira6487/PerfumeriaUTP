from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class StockAlert:
    product_id: int
    product_name: str
    stock: Decimal
    pedido: Decimal
    comprometido: Decimal
    disponible: Decimal
    stock_min: Decimal
    estado_stock: str

    @classmethod
    def from_row(cls, row):
        return cls(
            product_id=row["product_id"],
            product_name=row["product_name"],
            stock=row.get("stock") or Decimal("0"),
            pedido=row.get("pedido") or Decimal("0"),
            comprometido=row.get("comprometido") or Decimal("0"),
            disponible=row.get("disponible") or Decimal("0"),
            stock_min=row.get("stock_min") or Decimal("0"),
            estado_stock=row.get("estado_stock") or "Normal",
        )
