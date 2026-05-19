from collections import defaultdict
from decimal import Decimal

from app.models import Reservation, ReservationLine

from .base_repository import BaseRepository


class ReservationRepository(BaseRepository):
    OPEN = "O"
    APPROVED = "A"
    CLOSED = "C"
    CANCELED = "D"

    def create(self, user_id, lines, planning_date):
        normalized_lines = self._normalize_lines(lines)

        with self.conn.transaction():
            with self.conn.cursor() as cur:
                self._validate_available(cur, normalized_lines)
                cur.execute(
                    """
                    insert into reservas_c (user_id, planning_date, status)
                    values (%s, %s, %s)
                    returning reserv_id
                    """,
                    (user_id, planning_date, self.OPEN),
                )
                reserv_id = cur.fetchone()["reserv_id"]

                for line_id, line in enumerate(normalized_lines, start=1):
                    cur.execute(
                        """
                        insert into reservas_d (reserv_id, line_id, product_id, quantity)
                        values (%s, %s, %s, %s)
                        """,
                        (reserv_id, line_id, line["product_id"], line["quantity"]),
                    )
                return reserv_id

    def list_by_user(self, user_id):
        return self._reservation_rows(user_id=user_id)

    def list_by_status(self, status=None):
        return self._reservation_rows(status=status)

    def approve(self, reserv_id):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                lines_before = self._committed_snapshot(cur, reserv_id, expected_status=self.OPEN)
                cur.execute(
                    "update reservas_c set status = %s where reserv_id = %s and status = %s",
                    (self.APPROVED, reserv_id, self.OPEN),
                )
                if cur.rowcount == 0:
                    raise ValueError("Solo se pueden aprobar reservas abiertas.")
                self._assert_approval_applied(cur, reserv_id, lines_before)

    def cancel(self, reserv_id):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                lines_before = self._committed_snapshot(cur, reserv_id, expected_status=self.APPROVED, required=False)
                cur.execute(
                    "update reservas_c set status = %s where reserv_id = %s and status in (%s, %s)",
                    (self.CANCELED, reserv_id, self.OPEN, self.APPROVED),
                )
                if cur.rowcount == 0:
                    raise ValueError("Solo se pueden cancelar reservas abiertas o aprobadas.")
                if lines_before:
                    self._assert_cancel_applied(cur, reserv_id, lines_before)

    def pending_lines_for_delivery(self, cur, reserv_id):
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
        return [ReservationLine.from_row(row) for row in cur.fetchall()]

    def _reservation_rows(self, status=None, user_id=None):
        conditions = []
        params = {}
        if status:
            conditions.append("rc.status = %(status)s")
            params["status"] = status
        if user_id:
            conditions.append("rc.user_id = %(user_id)s")
            params["user_id"] = user_id
        where_sql = f"where {' and '.join(conditions)}" if conditions else ""

        with self.conn.cursor() as cur:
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
            reservations = [Reservation.from_row(row) for row in cur.fetchall()]
            if not reservations:
                return []

            ids = [reservation.reserv_id for reservation in reservations]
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
            for row in cur.fetchall():
                detail = ReservationLine.from_row(row)
                detail_map.setdefault(row["reserv_id"], []).append(detail)

        for reservation in reservations:
            reservation.details = detail_map.get(reservation.reserv_id, [])
        return reservations

    @staticmethod
    def _normalize_lines(lines):
        totals = defaultdict(Decimal)
        for line in lines:
            product_id = int(line["product_id"])
            quantity = Decimal(str(line["quantity"]))
            if quantity <= 0:
                raise ValueError("La cantidad debe ser mayor a cero.")
            totals[product_id] += quantity

        if not totals:
            raise ValueError("Agrega al menos un producto a la reserva.")

        return [{"product_id": product_id, "quantity": quantity} for product_id, quantity in totals.items()]

    @staticmethod
    def _validate_available(cur, lines):
        product_ids = [line["product_id"] for line in lines]
        cur.execute(
            """
            select p.product_id, p.product_name, s.disponible
            from productos p
            join stock s on s.product_id = p.product_id
            where p.product_id = any(%s) and p.active is true
            for update of s
            """,
            (product_ids,),
        )
        products = {row["product_id"]: row for row in cur.fetchall()}

        for line in lines:
            item = products.get(line["product_id"])
            if not item:
                raise ValueError("El producto no existe o no está activo.")
            if line["quantity"] > item["disponible"]:
                raise ValueError(
                    f"Disponible insuficiente para {item['product_name']}. "
                    f"Disponible: {item['disponible']}, solicitado: {line['quantity']}."
                )

    @staticmethod
    def _committed_snapshot(cur, reserv_id, expected_status, required=True):
        cur.execute("select status from reservas_c where reserv_id = %s for update", (reserv_id,))
        reservation = cur.fetchone()
        if not reservation:
            raise ValueError("La reserva no existe.")
        if reservation["status"] != expected_status:
            if required:
                raise ValueError("La reserva no está en el estado requerido para esta operación.")
            return []

        cur.execute(
            """
            select rd.product_id, sum(rd.quantity) as quantity
            from reservas_d rd
            where rd.reserv_id = %s
            group by rd.product_id
            """,
            (reserv_id,),
        )
        lines = cur.fetchall()
        product_ids = [line["product_id"] for line in lines]
        if not product_ids:
            raise ValueError("La reserva no tiene detalle.")

        cur.execute(
            """
            select product_id, comprometido
            from stock
            where product_id = any(%s)
            for update
            """,
            (product_ids,),
        )
        stock_rows = {row["product_id"]: row["comprometido"] for row in cur.fetchall()}

        return [
            {
                "product_id": line["product_id"],
                "quantity": line["quantity"],
                "committed_before": stock_rows.get(line["product_id"], Decimal("0")),
            }
            for line in lines
        ]

    @staticmethod
    def _assert_approval_applied(cur, reserv_id, lines_before):
        cur.execute("select status from reservas_c where reserv_id = %s", (reserv_id,))
        if cur.fetchone()["status"] != ReservationRepository.APPROVED:
            raise ValueError("La reserva no quedó aprobada.")

        for line in lines_before:
            cur.execute("select comprometido from stock where product_id = %s", (line["product_id"],))
            committed_after = cur.fetchone()["comprometido"]
            expected = line["committed_before"] + line["quantity"]
            if committed_after < expected:
                raise ValueError(
                    "La reserva fue aprobada, pero el stock comprometido no se actualizó. "
                    "Revisa el trigger de aprobación."
                )

    @staticmethod
    def _assert_cancel_applied(cur, reserv_id, lines_before):
        cur.execute("select status from reservas_c where reserv_id = %s", (reserv_id,))
        if cur.fetchone()["status"] != ReservationRepository.CANCELED:
            raise ValueError("La reserva no quedó cancelada.")

        for line in lines_before:
            cur.execute("select comprometido from stock where product_id = %s", (line["product_id"],))
            committed_after = cur.fetchone()["comprometido"]
            expected = line["committed_before"] - line["quantity"]
            if committed_after > expected:
                raise ValueError(
                    "La reserva fue cancelada, pero el stock comprometido no se liberó. "
                    "Revisa el trigger de cancelación."
                )
