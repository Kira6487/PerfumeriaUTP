from dataclasses import dataclass

from .product import Product


@dataclass(frozen=True)
class InventoryProduct(Product):
    estado_stock: str | None = None

    @classmethod
    def from_row(cls, row):
        product = Product.from_row(row)
        return cls(**product.__dict__, estado_stock=row.get("estado_stock"))
