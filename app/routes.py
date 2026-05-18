from datetime import date, timedelta
from functools import wraps
from pathlib import Path
from unicodedata import normalize

from flask import (
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from psycopg import Error as PsycopgError

from . import repositories as repo


IMAGE_ALIASES = {
    "bombshell": "Bombshell.jpg",
    "love spell": "Love Spell.jpg",
    "kaiak clasico": "Kaiak Clásico.jpg",
    "humor proprio": "Humor Próprio.jpg",
    "far away": "Far Away.jpg",
    "black suede": "Black Suede.jpeg",
    "dorsay": "Dorsay.jpg",
    "set regalo floral": "Set Floral.jpeg",
    "set regalo hombre": "Set Hombre.jpeg",
}


def register_routes(app):
    app.add_template_filter(_money, "money")
    app.add_template_filter(_quantity, "quantity")
    app.add_template_filter(_short_date, "short_date")

    @app.context_processor
    def inject_user():
        return {"current_user": _current_user()}

    @app.route("/")
    def index():
        user = _current_user()
        if not user:
            return redirect(url_for("login"))
        return redirect(url_for("admin_dashboard" if user["admin"] else "user_dashboard"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = repo.authenticate_user(
                request.form.get("user_name", "").strip(),
                request.form.get("user_password", ""),
            )
            if user:
                session.clear()
                session["user_id"] = user["user_id"]
                session["is_admin"] = bool(user["admin"])
                flash(f"Bienvenido, {user['u_pnombre']}.", "success")
                return redirect(url_for("admin_dashboard" if user["admin"] else "user_dashboard"))
            flash("Usuario o contraseña inválidos.", "error")

        return render_template("login.html", hero_image=_media_url("Fondo1.png"))

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Sesión cerrada correctamente.", "info")
        return redirect(url_for("login"))

    @app.route("/registro", methods=["GET", "POST"])
    def register():
        genders = repo.list_genders()
        if request.method == "POST":
            try:
                repo.create_user(
                    {
                        "user_name": request.form.get("user_name", "").strip(),
                        "user_password": request.form.get("user_password", ""),
                        "u_pnombre": request.form.get("u_pnombre", "").strip(),
                        "u_snombre": request.form.get("u_snombre", "").strip(),
                        "u_papellido": request.form.get("u_papellido", "").strip(),
                        "u_sapellido": request.form.get("u_sapellido", "").strip(),
                        "u_fechanacimiento": _parse_date(request.form.get("u_fechanacimiento")),
                        "gender_id": _to_int(request.form.get("gender_id")),
                        "u_correo": request.form.get("u_correo", "").strip(),
                        "u_telefono": request.form.get("u_telefono", "").strip(),
                        "u_estudianteutp": request.form.get("u_estudianteutp") == "on",
                    }
                )
            except (ValueError, PsycopgError) as exc:
                flash(_friendly_error(exc), "error")
            else:
                flash("Cuenta creada. Ya puedes iniciar sesión.", "success")
                return redirect(url_for("login"))

        return render_template("register.html", genders=genders, hero_image=_media_url("Fondo1.png"))

    @app.route("/dashboard")
    @_login_required
    def user_dashboard():
        if _current_user()["admin"]:
            return redirect(url_for("admin_dashboard"))

        search = request.args.get("q", "").strip()
        if search:
            repo.record_search(session["user_id"], search)

        products = repo.list_catalog(
            search=search,
            brand=request.args.get("brand") or None,
            family=request.args.get("family") or None,
            gender=request.args.get("gender") or None,
            concentration=request.args.get("concentration") or None,
            only_available=request.args.get("available") == "1",
        )
        return render_template(
            "dashboard_user.html",
            products=_decorate_products(products),
            filters=repo.catalog_filters(),
            reservations=repo.list_user_reservations(session["user_id"]),
            tomorrow=date.today() + timedelta(days=1),
            selected=request.args,
        )

    @app.route("/reservas", methods=["POST"])
    @_login_required
    def create_reservation():
        try:
            reserv_id = repo.create_reservation(
                session["user_id"],
                _to_int(request.form.get("product_id")),
                request.form.get("quantity", "1"),
                _parse_date(request.form.get("planning_date")) or date.today(),
            )
        except (ValueError, PsycopgError) as exc:
            flash(_friendly_error(exc), "error")
            return redirect(url_for("user_dashboard") + "#catalogo")

        flash(f"Reserva #{reserv_id} creada en estado Open.", "success")
        return redirect(url_for("user_dashboard") + "#reservas")

    @app.route("/admin")
    @_admin_required
    def admin_dashboard():
        return render_template(
            "dashboard_admin.html",
            metrics=repo.dashboard_metrics(),
            stock_rows=_decorate_products(repo.list_stock()),
            open_reservations=repo.list_admin_reservations("O"),
            approved_reservations=repo.list_admin_reservations("A"),
            products=repo.list_products_for_forms(),
            analytics=repo.analytics_views(),
            today=date.today(),
        )

    @app.route("/admin/reservas/<int:reserv_id>/aprobar", methods=["POST"])
    @_admin_required
    def admin_approve_reservation(reserv_id):
        try:
            repo.approve_reservation(reserv_id)
        except (ValueError, PsycopgError) as exc:
            flash(_friendly_error(exc), "error")
        else:
            flash(f"Reserva #{reserv_id} aprobada y comprometida.", "success")
        return redirect(url_for("admin_dashboard") + "#reservas")

    @app.route("/admin/reservas/<int:reserv_id>/cancelar", methods=["POST"])
    @_admin_required
    def admin_cancel_reservation(reserv_id):
        try:
            repo.cancel_reservation(reserv_id)
        except (ValueError, PsycopgError) as exc:
            flash(_friendly_error(exc), "error")
        else:
            flash(f"Reserva #{reserv_id} cancelada.", "info")
        return redirect(url_for("admin_dashboard") + "#reservas")

    @app.route("/admin/entregas/<int:reserv_id>", methods=["POST"])
    @_admin_required
    def admin_register_delivery(reserv_id):
        try:
            delivery_id = repo.register_delivery_from_reservation(
                reserv_id,
                session["user_id"],
                _parse_date(request.form.get("delivery_date")) or date.today(),
            )
        except (ValueError, PsycopgError) as exc:
            flash(_friendly_error(exc), "error")
        else:
            flash(f"Entrega #{delivery_id} registrada; la reserva fue cerrada si quedó completa.", "success")
        return redirect(url_for("admin_dashboard") + "#entregas")

    @app.route("/admin/ingresos", methods=["POST"])
    @_admin_required
    def admin_register_income():
        try:
            income_id = repo.register_inventory_income(
                session["user_id"],
                _to_int(request.form.get("product_id")),
                request.form.get("quantity", "0"),
                request.form.get("cost", "0"),
            )
        except (ValueError, PsycopgError) as exc:
            flash(_friendly_error(exc), "error")
        else:
            flash(f"Ingreso de inventario #{income_id} registrado.", "success")
        return redirect(url_for("admin_dashboard") + "#ingresos")

    @app.route("/api/productos/<int:product_id>/visita", methods=["POST"])
    @_login_required
    def api_product_visit(product_id):
        if _current_user()["admin"]:
            return jsonify({"ok": True, "skipped": True})
        try:
            repo.record_visit(session["user_id"], product_id)
        except PsycopgError:
            return jsonify({"ok": False}), 400
        return jsonify({"ok": True})

    @app.route("/media/<path:filename>")
    def media_file(filename):
        image_dir = current_app.config["PRODUCT_IMAGE_DIR"]
        if not image_dir.exists():
            abort(404)
        return send_from_directory(image_dir, filename)


def _login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Inicia sesión para continuar.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def _admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = _current_user()
        if not user:
            flash("Inicia sesión para continuar.", "info")
            return redirect(url_for("login"))
        if not user["admin"]:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def _current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return repo.get_user_by_id(user_id)


def _parse_date(value):
    if not value:
        return None
    return date.fromisoformat(value)


def _to_int(value):
    if value in (None, ""):
        return None
    return int(value)


def _normalize_text(value):
    ascii_text = normalize("NFKD", value or "").encode("ascii", "ignore").decode("ascii")
    return ascii_text.lower().strip()


def _media_url(filename):
    image_dir = current_app.config["PRODUCT_IMAGE_DIR"]
    if filename and (image_dir / filename).exists():
        return url_for("media_file", filename=filename)
    return None


def _product_image_filename(product_name):
    normalized = _normalize_text(product_name)
    alias = IMAGE_ALIASES.get(normalized)
    if alias and (current_app.config["PRODUCT_IMAGE_DIR"] / alias).exists():
        return alias

    image_dir = Path(current_app.config["PRODUCT_IMAGE_DIR"])
    if not image_dir.exists():
        return None
    for candidate in image_dir.iterdir():
        if candidate.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            continue
        stem = _normalize_text(candidate.stem)
        if stem == normalized or stem in normalized or normalized in stem:
            return candidate.name
    return None


def _decorate_products(products):
    decorated = []
    for product in products:
        item = dict(product)
        filename = _product_image_filename(item.get("product_name", ""))
        item["image_src"] = _media_url(filename) if filename else None
        decorated.append(item)
    return decorated


def _friendly_error(exc):
    if isinstance(exc, ValueError):
        return str(exc)
    message = str(exc).strip().splitlines()[0]
    return message or "No se pudo completar la operación."


def _money(value):
    if value is None:
        value = 0
    return f"S/ {float(value):,.2f}"


def _quantity(value):
    if value is None:
        value = 0
    number = float(value)
    if number.is_integer():
        return f"{int(number)}"
    return f"{number:,.2f}"


def _short_date(value):
    if not value:
        return "-"
    return value.strftime("%d/%m/%Y")
