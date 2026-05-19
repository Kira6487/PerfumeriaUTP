from app.libraries.media import ProductImageLibrary
from app.repositories import CatalogRepository


class CatalogService:
    def __init__(self, catalog=None, media_library=None):
        self.catalog = catalog or CatalogRepository()
        self.media_library = media_library or ProductImageLibrary

    def filters(self):
        return self.catalog.filters()

    def products_for_customer(self, user_id, selected_filters):
        search = selected_filters.get("q", "").strip()
        products = self.catalog.list_products(
            search=search,
            brand=selected_filters.get("brand") or None,
            family=selected_filters.get("family") or None,
            gender=selected_filters.get("gender") or None,
            concentration=selected_filters.get("concentration") or None,
            only_available=selected_filters.get("available") == "1",
        )
        return self.media_library.decorate_products(products)
