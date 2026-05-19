from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogFilters:
    brands: list[str]
    families: list[str]
    genders: list[str]
    concentrations: list[str]
