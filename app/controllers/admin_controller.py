from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from psycopg import Error as PsycopgError

from app.libraries.security import admin_required
from app.services import AdminService


class AdminController:
    def __init__(self, admin_service=None):
        self.admin_service = admin_service or AdminService()
        self.blueprint = Blueprint("admin", __name__, url_prefix="/admin")
        self.blueprint.add_url_rule("/", endpoint="dashboard", view_func=admin_required(self.dashboard))
        self.blueprint.add_url_rule(
            "/reservas/<int:reserv_id>/aprobar",
            methods=["POST"],
            endpoint="approve_reservation",
            view_func=admin_required(self.approve_reservation),
        )
        self.blueprint.add_url_rule(
            "/reservas/<int:reserv_id>/cancelar",
            methods=["POST"],
            endpoint="cancel_reservation",
            view_func=admin_required(self.cancel_reservation),
        )
        self.blueprint.add_url_rule(
            "/entregas/<int:reserv_id>",
            methods=["POST"],
            endpoint="register_delivery",
            view_func=admin_required(self.register_delivery),
        )
        self.blueprint.add_url_rule(
            "/ingresos",
            methods=["POST"],
            endpoint="register_income",
            view_func=admin_required(self.register_income),
        )
        self.blueprint.add_url_rule(
            "/pedidos",
            methods=["POST"],
            endpoint="register_purchase_order",
            view_func=admin_required(self.register_purchase_order),
        )
        self.blueprint.add_url_rule(
            "/pedidos/recibir",
            methods=["POST"],
            endpoint="receive_purchase_order",
            view_func=admin_required(self.receive_purchase_order),
        )

    def dashboard(self):
        context = self.admin_service.dashboard_context()
        context["today"] = date.today()
        return render_template("admin/dashboard.html", **context)

    def approve_reservation(self, reserv_id):
        try:
            self.admin_service.approve_reservation(reserv_id)
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
        else:
            flash(f"Reserva #{reserv_id} aprobada y comprometida.", "success")
        return redirect(url_for("admin.dashboard") + "#reservas")

    def cancel_reservation(self, reserv_id):
        try:
            self.admin_service.cancel_reservation(reserv_id)
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
        else:
            flash(f"Reserva #{reserv_id} cancelada.", "info")
        return redirect(url_for("admin.dashboard") + "#reservas")

    def register_delivery(self, reserv_id):
        try:
            delivery_id = self.admin_service.register_delivery(
                reserv_id,
                session["user_id"],
                self._parse_date(request.form.get("delivery_date")) or date.today(),
            )
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
        else:
            flash(f"Entrega #{delivery_id} registrada; la reserva fue cerrada si quedó completa.", "success")
        return redirect(url_for("admin.dashboard") + "#entregas")

    def register_income(self):
        try:
            income_id = self.admin_service.register_income(
                session["user_id"],
                self._to_int(request.form.get("product_id")),
                request.form.get("quantity", "0"),
                request.form.get("cost", "0"),
            )
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
        else:
            flash(f"Ingreso de inventario #{income_id} registrado.", "success")
        return redirect(url_for("admin.dashboard") + "#ingresos")

    def register_purchase_order(self):
        try:
            self.admin_service.register_purchase_order(
                self._to_int(request.form.get("product_id")),
                request.form.get("quantity", "0"),
            )
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
        else:
            flash("Pedido pendiente registrado y disponible actualizado.", "success")
        return redirect(url_for("admin.dashboard") + "#pedidos")

    def receive_purchase_order(self):
        try:
            income_id = self.admin_service.receive_purchase_order(
                session["user_id"],
                self._to_int(request.form.get("product_id")),
                request.form.get("quantity", "0"),
                request.form.get("cost", "0"),
            )
        except (ValueError, PsycopgError) as exc:
            flash(self._friendly_error(exc), "error")
        else:
            flash(f"Pedido recibido como ingreso #{income_id}.", "success")
        return redirect(url_for("admin.dashboard") + "#pedidos")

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


admin_bp = AdminController().blueprint
