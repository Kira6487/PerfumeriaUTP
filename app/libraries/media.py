from dataclasses import replace
from pathlib import Path
from unicodedata import normalize

from flask import current_app, url_for


class ProductImageLibrary:
    IMAGE_ALIASES = {
        "set regalo floral": "Set Floral.jpeg",
        "set regalo hombre": "Set Hombre.jpeg",
        "mithyka": "Mithyka.jpeg",
    }

    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

    @staticmethod
    def hero_url():
        return ProductImageLibrary.static_image_url("Fondo1.png")

    @staticmethod
    def decorate_products(products):
        return [replace(product, image_src=ProductImageLibrary.product_url(product.product_name)) for product in products]

    @staticmethod
    def product_url(product_name):
        filename = ProductImageLibrary.find_product_image(product_name)
        return ProductImageLibrary.static_image_url(filename) if filename else None

    @staticmethod
    def static_image_url(filename):
        if not filename:
            return None
        image_dir = current_app.config["PRODUCT_IMAGE_DIR"]
        if (image_dir / filename).exists():
            prefix = current_app.config["PRODUCT_IMAGE_STATIC_PREFIX"]
            return url_for("static", filename=f"{prefix}/{filename}")
        return None

    @staticmethod
    def find_product_image(product_name):
        normalized = ProductImageLibrary.normalize(product_name)
        alias = ProductImageLibrary.IMAGE_ALIASES.get(normalized)
        image_dir = Path(current_app.config["PRODUCT_IMAGE_DIR"])

        if alias and (image_dir / alias).exists():
            return alias

        if not image_dir.exists():
            return None

        for candidate in image_dir.iterdir():
            if candidate.suffix.lower() not in ProductImageLibrary.IMAGE_EXTENSIONS:
                continue
            stem = ProductImageLibrary.normalize(candidate.stem)
            if stem == normalized or stem in normalized or normalized in stem:
                return candidate.name
        return None

    @staticmethod
    def normalize(value):
        ascii_text = normalize("NFKD", value or "").encode("ascii", "ignore").decode("ascii")
        return ascii_text.lower().strip()
