from psycopg import sql

from app.models import CatalogFilters, Product

from .base_repository import BaseRepository


class CatalogRepository(BaseRepository):
    def filters(self):
        values = {}
        columns = {
            "brands": "brand_name",
            "families": "family_name",
            "genders": "gender_name",
            "concentrations": "concent_name",
        }

        with self.conn.cursor() as cur:
            for key, column in columns.items():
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
                values[key] = [row["value"] for row in cur.fetchall()]

        return CatalogFilters(**values)

    def list_products(self, search=None, brand=None, family=None, gender=None, concentration=None, only_available=False):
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
            select c.*
            from vw_catalogo_productos c
            where {" and ".join(conditions)}
            order by c.disponible desc, c.product_name
        """

        with self.conn.cursor() as cur:
            cur.execute(query, params)
            return [Product.from_row(row) for row in cur.fetchall()]
