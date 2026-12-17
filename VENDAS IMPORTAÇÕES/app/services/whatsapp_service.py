"""Serviço responsável por validar pedidos e gerar links do WhatsApp."""

import re
from decimal import Decimal
from urllib.parse import quote

from app.data import get_product_by_id
from app.services.message_templates import active_body, render_message


def format_brl(value: float, currency: str = "R$") -> str:
    """Formata um valor numérico no padrão brasileiro (ex: R$ 80,00)."""
    return f"{currency} {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _clean_phone(raw_phone: str) -> str:
    return re.sub(r"\D", "", str(raw_phone or ""))


def _resolve_delivery_label(delivery_id: str, store_config: dict) -> str:
    for option in store_config.get("delivery_options", []):
        if option["id"] == delivery_id:
            return option["label"]
    return delivery_id or "A combinar"


def build_whatsapp_order(payload: dict, store_config: dict) -> dict:
    """Valida os itens no catálogo do servidor e monta a URL oficial do WhatsApp."""
    if not isinstance(payload, dict):
        raise ValueError("Pedido inválido.")
    raw_items = payload.get("items") or []
    if not isinstance(raw_items, list) or len(raw_items) == 0:
        raise ValueError("Adicione pelo menos um produto ao pedido.")

    clean_phone = _clean_phone(store_config.get("whatsapp_number", ""))
    if len(clean_phone) < 10:
        raise ValueError("Número de WhatsApp da loja não configurado corretamente.")

    currency = store_config.get("currency", "R$")
    store_name = store_config.get("store_name", "Loja")

    validated_lines = []
    if len(raw_items) > 100:
        raise ValueError("O pedido deve ter no máximo 100 itens.")
    total_amount = Decimal("0")

    for idx, entry in enumerate(raw_items, start=1):
        if not isinstance(entry, dict):
            raise ValueError("Item de pedido inválido.")
        product_id = str(entry.get("product_id", "")).strip()
        product = get_product_by_id(product_id)
        if not product:
            raise ValueError(f"Produto não encontrado no catálogo: {product_id}")
        if not product["in_stock"]:
            raise ValueError(f"Produto indisponível: {product['name']}")

        try:
            raw_qty = entry.get("qty", 1)
            if isinstance(raw_qty, bool) or not re.fullmatch(r"[0-9]+", str(raw_qty)):
                raise ValueError("Quantidade inválida.")
            qty = int(raw_qty)
        except (TypeError, ValueError) as exc:
            raise ValueError("Quantidade inválida.") from exc
        if qty < 1:
            raise ValueError("A quantidade mínima por item é 1.")
        if qty > 999:
            raise ValueError("A quantidade máxima por item é 999.")

        selected_option = str(entry.get("option", "")).strip()
        note = str(entry.get("note", "")).strip()
        options = product.get("options", [])
        if options and not any(o["name"] == selected_option and o.get("available", True) for o in options):
            raise ValueError(f"Selecione uma opção disponível para {product['name']}.")
        if not options and selected_option:
            raise ValueError(f"O produto {product['name']} não possui opções.")

        line_total = Decimal(str(product["price"])) * qty
        total_amount += line_total

        option_part = f" ({selected_option})" if selected_option else ""
        note_part = f" — Obs: {note}" if note else ""
        validated_lines.append(
            f"{idx}. *{qty}x {product['name']}*{option_part} — "
            f"{format_brl(line_total, currency)}{note_part}"
        )

    delivery_id = str(payload.get("delivery_method", "entrega")).strip()
    if delivery_id not in [o["id"] for o in store_config.get("delivery_options", [])]:
        raise ValueError("Selecione uma forma de recebimento válida.")
    delivery_label = _resolve_delivery_label(delivery_id, store_config)
    payment_method = str(payload.get("payment_method", "Pix")).strip()
    if payment_method not in store_config.get("payment_methods", []):
        raise ValueError("Selecione uma forma de pagamento válida.")
    customer_name = str(payload.get("customer_name", "")).strip()
    customer_address = str(payload.get("customer_address", "")).strip()
    general_notes = str(payload.get("notes", "")).strip()

    message_text = render_message(active_body(), dict(
        loja=store_name, itens="\n".join(validated_lines),
        total=format_brl(total_amount, currency), recebimento=delivery_label,
        endereco=customer_address if delivery_id == "entrega" else "",
        pagamento=payment_method, cliente=customer_name, observacoes=general_notes,
    ))
    whatsapp_url = f"https://wa.me/{clean_phone}?text={quote(message_text)}"

    return {
        "ok": True,
        "total": float(round(total_amount, 2)),
        "total_formatted": format_brl(total_amount, currency),
        "message_text": message_text,
        "whatsapp_url": whatsapp_url,
    }
