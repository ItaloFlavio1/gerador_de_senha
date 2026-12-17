"""Pacote de dados do catálogo."""

from app.data.catalog import (
    CATEGORIES,
    PRODUCTS,
    filter_products,
    get_categories,
    get_product_by_id,
)

__all__ = [
    "CATEGORIES",
    "PRODUCTS",
    "filter_products",
    "get_categories",
    "get_product_by_id",
]
