from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    product_id: int
    product_name: str
    product_description: str | None
    group_name: str | None
    brand_name: str | None
    family_name: str | None
    gender_name: str | None
    concent_name: str | None
    volume: Decimal | None
    price: Decimal
    cost: Decimal
    stock: Decimal
    pedido: Decimal
    comprometido: Decimal
    disponible: Decimal
    active: bool
    image_src: str | None = None

    @classmethod
    def from_row(cls, row):
        return cls(
            product_id=row["product_id"],
            product_name=row["product_name"],
            product_description=row.get("product_description"),
            group_name=row.get("group_name"),
            brand_name=row.get("brand_name"),
            family_name=row.get("family_name"),
            gender_name=row.get("gender_name"),
            concent_name=row.get("concent_name"),
            volume=row.get("volume"),
            price=row.get("price") or Decimal("0"),
            cost=row.get("cost") or Decimal("0"),
            stock=row.get("stock") or Decimal("0"),
            pedido=row.get("pedido") or Decimal("0"),
            comprometido=row.get("comprometido") or Decimal("0"),
            disponible=row.get("disponible") or Decimal("0"),
            active=bool(row.get("active", True)),
        )
