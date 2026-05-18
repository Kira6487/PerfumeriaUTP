from datetime import date
from decimal import Decimal

from psycopg import sql
from werkzeug.security import check_password_hash

from .database import get_db


def _safe_password_match(stored_password, candidate):
    if not stored_password:
        return False
    if stored_password.startswith(("scrypt:", "pbkdf2:", "argon2:")):
        return check_password_hash(stored_password, candidate)
    return stored_password == candidate


def _calculate_age(birthdate):
    if not birthdate:
        return None
    today = date.today()
    return today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))


def get_user_by_id(user_id):
    with get_db().cursor() as cur:
        cur.execute(
            """
            select u.user_id, u.user_name, u.u_pnombre, u.u_snombre, u.u_papellido,
                   u.u_sapellido, u.u_correo, u.u_telefono, u.role_id,
                   r.role_name, r.admin
            from usuarios u
            join roles r on r.role_id = u.role_id
            where u.user_id = %s
            """,
            (user_id,),
        )
        return cur.fetchone()


def authenticate_user(username, password):
    with get_db().cursor() as cur:
        cur.execute(
            """
            select u.*, r.role_name, r.admin
            from usuarios u
            join roles r on r.role_id = u.role_id
            where lower(u.user_name) = lower(%s)
            """,
            (username,),
        )
        user = cur.fetchone()
    if user and _safe_password_match(user["user_password"], password):
        return user
    return None


def list_genders():
    with get_db().cursor() as cur:
        cur.execute("select gender_id, gender_name from gender order by gender_name")
        return cur.fetchall()


def create_user(data):
    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "select 1 from usuarios where lower(user_name) = lower(%s)",
                (data["user_name"],),
            )
            if cur.fetchone():
                raise ValueError("El usuario ya existe.")

            if data.get("u_correo"):
                cur.execute(
                    "select 1 from usuarios where lower(u_correo) = lower(%s)",
                    (data["u_correo"],),
                )
                if cur.fetchone():
                    raise ValueError("El correo ya está registrado.")

            cur.execute("select role_id from roles where admin = false order by role_id limit 1")
            role = cur.fetchone()
            if not role:
                raise ValueError("No existe un rol de usuario en la base de datos.")

            birthdate = data.get("u_fechanacimiento")
            cur.execute(
                """
                insert into usuarios (
                    user_name, user_password, u_pnombre, u_snombre,
                    u_papellido, u_sapellido, u_fechanacimiento, u_edad,
                    gender_id, u_correo, u_telefono, u_estudianteutp, role_id
                )
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                returning user_id
                """,
                (
                    data["user_name"],
                    data["user_password"],
                    data["u_pnombre"],
                    data.get("u_snombre") or None,
                    data["u_papellido"],
                    data.get("u_sapellido") or None,
                    birthdate,
                    _calculate_age(birthdate),
                    data.get("gender_id") or None,
                    data.get("u_correo") or None,
                    data.get("u_telefono") or None,
                    bool(data.get("u_estudianteutp", True)),
                    role["role_id"],
                ),
            )
            return cur.fetchone()["user_id"]


def catalog_filters():
    filters = {}
    with get_db().cursor() as cur:
        for key, column in {
            "brands": "brand_name",
            "families": "family_name",
            "genders": "gender_name",
            "concentrations": "concent_name",
        }.items():
            cur.execute(
                sql.SQL(
                    """
                    select distinct {column} as value
                    from vw_catalogo_productos
                    where {column} is not null and active is true
                    order by {column}
                    """
                ).format(column=sql.Identifier(column))
            )
            filters[key] = [row["value"] for row in cur.fetchall()]
    return filters


def list_catalog(search=None, brand=None, family=None, gender=None, concentration=None, only_available=False):
    conditions = ["c.active is true"]
    params = {}

    if search:
        params["search"] = f"%{search.lower()}%"
        conditions.append(
            """
            (
                lower(c.product_name) like %(search)s
                or lower(coalesce(c.product_description, '')) like %(search)s
                or lower(coalesce(c.brand_name, '')) like %(search)s
                or lower(coalesce(c.family_name, '')) like %(search)s
                or lower(coalesce(c.concent_name, '')) like %(search)s
            )
            """
        )
    if brand:
        conditions.append("c.brand_name = %(brand)s")
        params["brand"] = brand
    if family:
        conditions.append("c.family_name = %(family)s")
        params["family"] = family
    if gender:
        conditions.append("c.gender_name = %(gender)s")
        params["gender"] = gender
    if concentration:
        conditions.append("c.concent_name = %(concentration)s")
        params["concentration"] = concentration
    if only_available:
        conditions.append("c.disponible > 0")

    query = f"""
        select c.*, i.url as image_url
        from vw_catalogo_productos c
        left join imagenes i on i.product_id = c.product_id
        where {" and ".join(conditions)}
        order by c.disponible desc, c.product_name
    """
    with get_db().cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def record_search(user_id, search_text):
    if not search_text or len(search_text.strip()) < 2:
        return
    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "insert into busquedas (user_id, search_text) values (%s, %s)",
                (user_id, search_text.strip()[:300]),
            )


def record_visit(user_id, product_id):
    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "insert into visitas (user_id, product_id) values (%s, %s)",
                (user_id, product_id),
            )


def create_reservation(user_id, product_id, quantity, planning_date):
    conn = get_db()
    quantity = Decimal(str(quantity))
    if quantity <= 0:
        raise ValueError("La cantidad debe ser mayor a cero.")

    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                select p.product_name, s.disponible
                from stock s
                join productos p on p.product_id = s.product_id
                where s.product_id = %s and p.active is true
                for update of s
                """,
                (product_id,),
            )
            item = cur.fetchone()
            if not item:
                raise ValueError("El producto no existe o no está activo.")
            if quantity > item["disponible"]:
                raise ValueError(
                    f"Disponible insuficiente para {item['product_name']}. Disponible: {item['disponible']}."
                )

            cur.execute(
                """
                insert into reservas_c (user_id, planning_date, status)
                values (%s, %s, 'O')
                returning reserv_id
                """,
                (user_id, planning_date),
            )
            reserv_id = cur.fetchone()["reserv_id"]
            cur.execute(
                """
                insert into reservas_d (reserv_id, line_id, product_id, quantity)
                values (%s, %s, %s, %s)
                """,
                (reserv_id, 1, product_id, quantity),
            )
            return reserv_id


def _reservation_rows(status=None, user_id=None):
    conditions = []
    params = {}
    if status:
        conditions.append("rc.status = %(status)s")
        params["status"] = status
    if user_id:
        conditions.append("rc.user_id = %(user_id)s")
        params["user_id"] = user_id
    where_sql = f"where {' and '.join(conditions)}" if conditions else ""

    with get_db().cursor() as cur:
        cur.execute(
            f"""
            select rc.reserv_id, rc.user_id, rc.system_date, rc.planning_date, rc.status,
                   e.description as status_description, u.user_name,
                   concat_ws(' ', u.u_pnombre, u.u_papellido) as customer_name,
                   count(rd.reserve_detail_id) as lines,
                   coalesce(sum(rd.quantity), 0) as total_quantity,
                   coalesce(sum(rd.quantity * c.price), 0) as total_amount
            from reservas_c rc
            join usuarios u on u.user_id = rc.user_id
            join estados e on e.status = rc.status
            left join reservas_d rd on rd.reserv_id = rc.reserv_id
            left join vw_catalogo_productos c on c.product_id = rd.product_id
            {where_sql}
            group by rc.reserv_id, rc.user_id, rc.system_date, rc.planning_date,
                     rc.status, e.description, u.user_name, u.u_pnombre, u.u_papellido
            order by rc.system_date desc, rc.reserv_id desc
            """,
            params,
        )
        reservations = cur.fetchall()
        if not reservations:
            return []

        ids = [row["reserv_id"] for row in reservations]
        cur.execute(
            """
            select rd.reserv_id, rd.line_id, rd.product_id, p.product_name,
                   rd.quantity, c.price, rd.quantity * c.price as subtotal
            from reservas_d rd
            join productos p on p.product_id = rd.product_id
            left join vw_catalogo_productos c on c.product_id = rd.product_id
            where rd.reserv_id = any(%s)
            order by rd.reserv_id desc, rd.line_id
            """,
            (ids,),
        )
        detail_map = {}
        for detail in cur.fetchall():
            detail_map.setdefault(detail["reserv_id"], []).append(detail)

    for reservation in reservations:
        reservation["details"] = detail_map.get(reservation["reserv_id"], [])
    return reservations


def list_user_reservations(user_id):
    return _reservation_rows(user_id=user_id)


def list_admin_reservations(status=None):
    return _reservation_rows(status=status)


def approve_reservation(reserv_id):
    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "update reservas_c set status = 'A' where reserv_id = %s and status = 'O'",
                (reserv_id,),
            )
            if cur.rowcount == 0:
                raise ValueError("Solo se pueden aprobar reservas abiertas.")


def cancel_reservation(reserv_id):
    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "update reservas_c set status = 'D' where reserv_id = %s and status in ('O', 'A')",
                (reserv_id,),
            )
            if cur.rowcount == 0:
                raise ValueError("Solo se pueden cancelar reservas abiertas o aprobadas.")


def list_stock():
    with get_db().cursor() as cur:
        cur.execute(
            """
            select c.*, a.estado_stock
            from vw_catalogo_productos c
            left join vw_alerta_stock a on a.product_id = c.product_id
            order by c.disponible asc, c.product_name
            """
        )
        return cur.fetchall()


def dashboard_metrics():
    with get_db().cursor() as cur:
        cur.execute(
            """
            select coalesce(sum(stock), 0) as stock_total,
                   coalesce(sum(disponible), 0) as disponible_total,
                   coalesce(sum(comprometido), 0) as comprometido_total,
                   coalesce(sum(stock * cost), 0) as valor_inventario
            from stock
            """
        )
        metrics = cur.fetchone()
        cur.execute("select count(*) as total from reservas_c where status = 'O'")
        metrics["reservas_abiertas"] = cur.fetchone()["total"]
        cur.execute("select count(*) as total from reservas_c where status = 'A'")
        metrics["reservas_aprobadas"] = cur.fetchone()["total"]
        cur.execute("select count(*) as total from vw_alerta_stock")
        metrics["alertas_stock"] = cur.fetchone()["total"]
        return metrics


def analytics_views():
    with get_db().cursor() as cur:
        cur.execute("select * from vw_alerta_stock order by disponible asc, product_name limit 10")
        alerts = cur.fetchall()
        cur.execute("select * from vw_productos_mas_visitados order by total_visitas desc, product_name limit 8")
        visited = cur.fetchall()
        cur.execute("select * from vw_productos_mas_reservados order by total_reservado desc, product_name limit 8")
        reserved = cur.fetchall()
    return {"alerts": alerts, "visited": visited, "reserved": reserved}


def list_products_for_forms():
    with get_db().cursor() as cur:
        cur.execute(
            """
            select product_id, product_name, brand_name, price, cost, disponible
            from vw_catalogo_productos
            where active is true
            order by product_name
            """
        )
        return cur.fetchall()


def _pending_reservation_lines(cur, reserv_id):
    cur.execute(
        """
        select rd.line_id, rd.product_id, p.product_name,
               rd.quantity - coalesce(sum(sd.quantity), 0) as quantity,
               coalesce(c.price, s.price, 0) as price
        from reservas_d rd
        join productos p on p.product_id = rd.product_id
        join stock s on s.product_id = rd.product_id
        left join vw_catalogo_productos c on c.product_id = rd.product_id
        left join salida_d sd on sd.reserv_id = rd.reserv_id and sd.product_id = rd.product_id
        where rd.reserv_id = %s
        group by rd.line_id, rd.product_id, p.product_name, rd.quantity, c.price, s.price
        having rd.quantity - coalesce(sum(sd.quantity), 0) > 0
        order by rd.line_id
        """,
        (reserv_id,),
    )
    return cur.fetchall()


def register_delivery_from_reservation(reserv_id, admin_user_id, delivery_date):
    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("select status from reservas_c where reserv_id = %s for update", (reserv_id,))
            reservation = cur.fetchone()
            if not reservation or reservation["status"] != "A":
                raise ValueError("Solo se pueden entregar reservas aprobadas.")

            lines = _pending_reservation_lines(cur, reserv_id)
            if not lines:
                raise ValueError("La reserva no tiene cantidades pendientes de entrega.")

            cur.execute(
                "insert into salida_c (user_id) values (%s) returning exit_id",
                (admin_user_id,),
            )
            exit_id = cur.fetchone()["exit_id"]

            for index, line in enumerate(lines, start=1):
                cur.execute(
                    """
                    insert into salida_d (
                        exit_id, line_id, product_id, quantity, price, reserv_id
                    )
                    values (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        exit_id,
                        index,
                        line["product_id"],
                        line["quantity"],
                        line["price"],
                        reserv_id,
                    ),
                )

            cur.execute(
                """
                insert into entregas_c (user_id, delivery_date)
                values (%s, %s)
                returning delivery_id
                """,
                (admin_user_id, delivery_date),
            )
            delivery_id = cur.fetchone()["delivery_id"]

            for index, line in enumerate(lines, start=1):
                cur.execute(
                    """
                    insert into entregas_d (delivery_id, line_id, product_id, quantity)
                    values (%s, %s, %s, %s)
                    """,
                    (delivery_id, index, line["product_id"], line["quantity"]),
                )

            return delivery_id


def register_inventory_income(admin_user_id, product_id, quantity, cost):
    quantity = Decimal(str(quantity))
    cost = Decimal(str(cost))
    if quantity <= 0:
        raise ValueError("La cantidad ingresada debe ser mayor a cero.")
    if cost < 0:
        raise ValueError("El costo no puede ser negativo.")

    conn = get_db()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                "insert into entrada_c (user_id) values (%s) returning income_id",
                (admin_user_id,),
            )
            income_id = cur.fetchone()["income_id"]
            cur.execute(
                """
                insert into entrada_d (income_id, line_id, product_id, quantity, cost)
                values (%s, %s, %s, %s, %s)
                """,
                (income_id, 1, product_id, quantity, cost),
            )
            return income_id
