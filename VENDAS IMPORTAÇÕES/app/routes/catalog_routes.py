"""Rotas de visualização HTML do catálogo."""

from flask import Blueprint, abort, current_app, render_template, request

from app.data import filter_products, get_categories, get_product_by_id

catalog_bp = Blueprint("catalog", __name__)


def _render_storefront(initial_product: dict | None = None):
    category_id = request.args.get("categoria", "all")
    search_query = request.args.get("q", "")

    store_config = current_app.config["STORE_CONFIG"]
    categories = get_categories()
    products = filter_products(category_id=category_id, query=search_query)

    return render_template(
        "catalog.html",
        store=store_config,
        categories=categories,
        products=products,
        active_category=category_id,
        search_query=search_query,
        initial_product=initial_product,
    )


@catalog_bp.get("/")
def index():
    """Página principal do catálogo simplificado."""
    return _render_storefront(initial_product=None)


@catalog_bp.get("/produto/<product_id>")
def product_modal_view(product_id: str):
    """Abre o catálogo já com a tela flutuante do produto selecionada."""
    product = get_product_by_id(product_id)
    if not product:
        abort(404)
    return _render_storefront(initial_product=product)
