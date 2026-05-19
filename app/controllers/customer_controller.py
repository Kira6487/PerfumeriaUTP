from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from psycopg import Error as PsycopgError

from app.libraries.security import SessionIdentity, login_required
from app.services import CatalogService, ReservationService


class CustomerController:
    def __init__(self, catalog_service=None, reservation_service=None):
        self.catalog_service = catalog_service or CatalogService()
        self.reservation_service = reservation_service or ReservationService()
        self.blueprint = Blueprint("customer", __name__)
        self.blueprint.add_url_rule("/dashboard", endpoint="dashboard", view_func=login_required(self.dashboard))
        self.blueprint.add_url_rule(
            "/reservas",
            methods=["POST"],
            endpoint="create_reservation",
            view_func=login_required(self.create_reservation),
        )

    def dashboard(self):
        user = SessionIdentity.current_user()
        if user.admin:
            return redirect(url_for("admin.dashboard"))

        selected = request.args
        return render_template(
            "customer/dashboard.html",
            products=self.catalog_service.products_for_customer(user.user_id, selected),
            filters=self.catalog_service.filters(),
            reservations=self.reservation_service.reservations_for_user(user.user_id),
            tomorrow=date.today() + timedelta(days=1),
            selected=selected,
        )

    def create_reservation(self):
        try:
            reserv_id = self.reservation_service.create_reservation(
                session["user_id"],
                self._to_int(request.form.get("product_id")),
                request.form.get("quantity", "1"),
                self._parse_date(request.form.get("planning_date")) or date.today(),
            )
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
            return redirect(url_for("customer.dashboard") + "#catalogo")

        flash(f"Reserva #{reserv_id} creada en estado Open.", "success")
        return redirect(url_for("customer.dashboard") + "#reservas")

    @staticmethod
    def _parse_date(value):
        if not value:
            return None
        return date.fromisoformat(value)

    @staticmethod
    def _to_int(value):
        if value in (None, ""):
            return None
        return int(value)

    @staticmethod
    def _friendly_error(exc):
        if isinstance(exc, ValueError):
            return str(exc)
        message = str(exc).strip().splitlines()[0]
        return message or "No se pudo completar la operación."


customer_bp = CustomerController().blueprint
