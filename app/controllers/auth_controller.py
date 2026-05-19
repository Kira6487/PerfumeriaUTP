from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from psycopg import Error as PsycopgError

from app.libraries.media import ProductImageLibrary
from app.libraries.security import SessionIdentity
from app.services import AuthService


class AuthController:
    def __init__(self, auth_service=None):
        self.auth_service = auth_service or AuthService()
        self.blueprint = Blueprint("auth", __name__)
        self.blueprint.add_url_rule("/login", methods=["GET", "POST"], view_func=self.login)
        self.blueprint.add_url_rule("/logout", view_func=self.logout)
        self.blueprint.add_url_rule("/registro", methods=["GET", "POST"], view_func=self.register)

    def login(self):
        if request.method == "POST":
            user = self.auth_service.authenticate(
                request.form.get("user_name", ""),
                request.form.get("user_password", ""),
            )
            if user:
                SessionIdentity.login(user)
                flash(f"Bienvenido, {user.first_name}.", "success")
                return redirect(url_for("admin.dashboard" if user.admin else "customer.dashboard"))
            flash("Usuario o contraseña inválidos.", "error")

        return render_template("auth/login.html", hero_image=ProductImageLibrary.hero_url())

    def logout(self):
        SessionIdentity.logout()
        flash("Sesión cerrada correctamente.", "info")
        return redirect(url_for("auth.login"))

    def register(self):
        genders = self.auth_service.genders()
        if request.method == "POST":
            try:
                self.auth_service.register_customer(self._registration_form())
            except (ValueError, PsycopgError) as exc:
                flash(self._friendly_error(exc), "error")
            else:
                flash("Cuenta creada. Ya puedes iniciar sesión.", "success")
                return redirect(url_for("auth.login"))

        return render_template("auth/register.html", genders=genders, hero_image=ProductImageLibrary.hero_url())

    @staticmethod
    def _registration_form():
        return {
            "user_name": request.form.get("user_name", "").strip(),
            "user_password": request.form.get("user_password", ""),
            "u_pnombre": request.form.get("u_pnombre", "").strip(),
            "u_snombre": request.form.get("u_snombre", "").strip(),
            "u_papellido": request.form.get("u_papellido", "").strip(),
            "u_sapellido": request.form.get("u_sapellido", "").strip(),
            "u_fechanacimiento": AuthController._parse_date(request.form.get("u_fechanacimiento")),
            "gender_id": AuthController._to_int(request.form.get("gender_id")),
            "u_correo": request.form.get("u_correo", "").strip(),
            "u_telefono": request.form.get("u_telefono", "").strip(),
            "u_estudianteutp": request.form.get("u_estudianteutp") == "on",
        }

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


auth_bp = AuthController().blueprint
