"""Rotas de API JSON para filtros dinâmicos e geração de pedido no WhatsApp."""

from flask import Blueprint, current_app, jsonify, request

from app.data import filter_products, get_product_by_id
from app.services import build_whatsapp_order

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.get("/produtos")
def list_products():
    """Retorna produtos filtrados em JSON sem recarregar a página."""
    category_id = request.args.get("categoria", "all")
    query = request.args.get("q", "")
    items = filter_products(category_id=category_id, query=query)
    return jsonify({"ok": True, "count": len(items), "products": items})


@api_bp.get("/produtos/<product_id>")
def get_product(product_id: str):
    """Retorna os detalhes de um produto para abrir na tela flutuante."""
    product = get_product_by_id(product_id)
    if not product:
        return jsonify({"ok": False, "error": "Produto não encontrado."}), 404
    return jsonify({"ok": True, "product": product})


@api_bp.post("/pedido/whatsapp")
def create_whatsapp_order():
    """Valida o pedido no servidor e devolve a URL formatada do WhatsApp."""
    payload = request.get_json(silent=True) or {}
    store_config = current_app.config["STORE_CONFIG"]
    try:
        result = build_whatsapp_order(payload, store_config)
        return jsonify(result)
    except ValueError as err:
        return jsonify({"ok": False, "error": str(err)}), 400
