from app.libraries.media import ProductImageLibrary
from app.repositories import InventoryRepository

from .reservation_service import ReservationService


class AdminService:
    def __init__(self, inventory=None, reservations=None, media_library=None):
        self.inventory = inventory or InventoryRepository()
        self.reservations = reservations or ReservationService()
        self.media_library = media_library or ProductImageLibrary

    def dashboard_context(self):
        return {
            "metrics": self.inventory.dashboard_metrics(),
            "stock_rows": self.media_library.decorate_products(self.inventory.list_stock()),
            "open_reservations": self.reservations.open_reservations(),
            "approved_reservations": self.reservations.approved_reservations(),
            "all_reservations": self.reservations.all_reservations(),
            "products": self.inventory.products_for_forms(),
            "stock_alerts": self.inventory.stock_alerts(),
        }

    def approve_reservation(self, reserv_id):
        self.reservations.approve(reserv_id)

    def cancel_reservation(self, reserv_id):
        self.reservations.cancel(reserv_id)

    def register_delivery(self, reserv_id, admin_user_id, delivery_date):
        return self.inventory.register_delivery_from_reservation(reserv_id, admin_user_id, delivery_date)

    def register_income(self, admin_user_id, product_id, quantity, cost):
        if product_id is None:
            raise ValueError("Selecciona un producto válido.")
        return self.inventory.register_income(admin_user_id, product_id, quantity, cost)

    def register_purchase_order(self, product_id, quantity):
        if product_id is None:
            raise ValueError("Selecciona un producto válido.")
        return self.inventory.register_purchase_order(product_id, quantity)

    def receive_purchase_order(self, admin_user_id, product_id, quantity, cost):
        if product_id is None:
            raise ValueError("Selecciona un producto válido.")
        return self.inventory.receive_purchase_order(admin_user_id, product_id, quantity, cost)
