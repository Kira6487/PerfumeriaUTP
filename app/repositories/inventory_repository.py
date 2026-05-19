from decimal import Decimal

from app.models import DashboardMetrics, InventoryProduct, Product, StockAlert

from .base_repository import BaseRepository
from .reservation_repository import ReservationRepository


class InventoryRepository(BaseRepository):
    def __init__(self):
        self.reservations = ReservationRepository()

    def list_stock(self):
        with self.conn.cursor() as cur:
            cur.execute(
                """
                select c.*, a.estado_stock
                from vw_catalogo_productos c
                left join vw_alerta_stock a on a.product_id = c.product_id
                order by c.disponible asc, c.product_name
                """
            )
            return [InventoryProduct.from_row(row) for row in cur.fetchall()]

    def products_for_forms(self):
        with self.conn.cursor() as cur:
            cur.execute(
                """
                select product_id, product_name, product_description, group_name, brand_name,
                       family_name, gender_name, concent_name, volume, price, cost, stock,
                       pedido, comprometido, disponible, active
                from vw_catalogo_productos
                where active is true
                order by product_name
                """
            )
            return [Product.from_row(row) for row in cur.fetchall()]

    def stock_alerts(self):
        with self.conn.cursor() as cur:
            cur.execute("select * from vw_alerta_stock order by disponible asc, product_name")
            return [StockAlert.from_row(row) for row in cur.fetchall()]

    def dashboard_metrics(self):
        with self.conn.cursor() as cur:
            cur.execute(
                """
                select coalesce(sum(stock), 0) as stock_total,
                       coalesce(sum(disponible), 0) as disponible_total,
                       coalesce(sum(comprometido), 0) as comprometido_total,
                       coalesce(sum(stock * cost), 0) as valor_inventario
                from stock
                """
            )
            stock_row = cur.fetchone()
            cur.execute("select count(*) as total from reservas_c where status = 'O'")
            open_count = cur.fetchone()["total"]
            cur.execute("select count(*) as total from reservas_c where status = 'A'")
            approved_count = cur.fetchone()["total"]
            cur.execute("select count(*) as total from vw_alerta_stock")
            alert_count = cur.fetchone()["total"]

        return DashboardMetrics.from_row(stock_row, open_count, approved_count, alert_count)

    def register_delivery_from_reservation(self, reserv_id, admin_user_id, delivery_date):
        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute("select status from reservas_c where reserv_id = %s for update", (reserv_id,))
                reservation = cur.fetchone()
                if not reservation or reservation["status"] != ReservationRepository.APPROVED:
                    raise ValueError("Solo se pueden entregar reservas aprobadas.")

                lines = self.reservations.pending_lines_for_delivery(cur, reserv_id)
                if not lines:
                    raise ValueError("La reserva no tiene cantidades pendientes de entrega.")

                cur.execute("insert into salida_c (user_id) values (%s) returning exit_id", (admin_user_id,))
                exit_id = cur.fetchone()["exit_id"]

                for index, line in enumerate(lines, start=1):
                    cur.execute(
                        """
                        insert into salida_d (
                            exit_id, line_id, product_id, quantity, price, reserv_id
                        )
                        values (%s, %s, %s, %s, %s, %s)
                        """,
                        (exit_id, index, line.product_id, line.quantity, line.price, reserv_id),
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
                        (delivery_id, index, line.product_id, line.quantity),
                    )

                return delivery_id

    def register_income(self, admin_user_id, product_id, quantity, cost):
        quantity = Decimal(str(quantity))
        cost = Decimal(str(cost))
        if quantity <= 0:
            raise ValueError("La cantidad ingresada debe ser mayor a cero.")
        if cost < 0:
            raise ValueError("El costo no puede ser negativo.")

        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute("insert into entrada_c (user_id) values (%s) returning income_id", (admin_user_id,))
                income_id = cur.fetchone()["income_id"]
                cur.execute(
                    """
                    insert into entrada_d (income_id, line_id, product_id, quantity, cost)
                    values (%s, %s, %s, %s, %s)
                    """,
                    (income_id, 1, product_id, quantity, cost),
                )
                return income_id

    def register_purchase_order(self, product_id, quantity):
        quantity = Decimal(str(quantity))
        if quantity <= 0:
            raise ValueError("La cantidad pedida debe ser mayor a cero.")

        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    update stock
                    set pedido = pedido + %s
                    where product_id = %s
                    returning pedido, disponible
                    """,
                    (quantity, product_id),
                )
                row = cur.fetchone()
                if not row:
                    raise ValueError("El producto no tiene registro de stock.")
                return row

    def receive_purchase_order(self, admin_user_id, product_id, quantity, cost):
        quantity = Decimal(str(quantity))
        cost = Decimal(str(cost))
        if quantity <= 0:
            raise ValueError("La cantidad recibida debe ser mayor a cero.")
        if cost < 0:
            raise ValueError("El costo no puede ser negativo.")

        with self.conn.transaction():
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    select pedido
                    from stock
                    where product_id = %s
                    for update
                    """,
                    (product_id,),
                )
                stock_row = cur.fetchone()
                if not stock_row:
                    raise ValueError("El producto no tiene registro de stock.")
                if quantity > stock_row["pedido"]:
                    raise ValueError(
                        f"No puedes recibir más de lo pedido. Pedido actual: {stock_row['pedido']}."
                    )

                cur.execute("insert into entrada_c (user_id) values (%s) returning income_id", (admin_user_id,))
                income_id = cur.fetchone()["income_id"]
                cur.execute(
                    """
                    insert into entrada_d (income_id, line_id, product_id, quantity, cost)
                    values (%s, %s, %s, %s, %s)
                    """,
                    (income_id, 1, product_id, quantity, cost),
                )
                cur.execute(
                    "update stock set pedido = pedido - %s where product_id = %s",
                    (quantity, product_id),
                )
                return income_id
