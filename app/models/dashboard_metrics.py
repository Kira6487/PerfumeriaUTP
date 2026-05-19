from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class DashboardMetrics:
    stock_total: Decimal
    disponible_total: Decimal
    comprometido_total: Decimal
    valor_inventario: Decimal
    reservas_abiertas: int
    reservas_aprobadas: int
    alertas_stock: int

    @classmethod
    def from_row(cls, row, reservas_abiertas=0, reservas_aprobadas=0, alertas_stock=0):
        return cls(
            stock_total=row.get("stock_total") or Decimal("0"),
            disponible_total=row.get("disponible_total") or Decimal("0"),
            comprometido_total=row.get("comprometido_total") or Decimal("0"),
            valor_inventario=row.get("valor_inventario") or Decimal("0"),
            reservas_abiertas=reservas_abiertas,
            reservas_aprobadas=reservas_aprobadas,
            alertas_stock=alertas_stock,
        )
