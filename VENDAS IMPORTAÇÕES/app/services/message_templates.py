"""Modelos de texto simples; campos são substituídos sem executar código."""
import re

from app.database import get_db

FIELDS = {
    "loja": "Nome da loja",
    "itens": "Produtos, opções, quantidades, valores e observações dos itens",
    "total": "Total estimado do pedido",
    "recebimento": "Entrega ou retirada",
    "endereco": "Endereço informado para entrega",
    "pagamento": "Forma de pagamento",
    "cliente": "Nome do cliente",
    "observacoes": "Observações gerais do pedido",
}
DEFAULT_TEMPLATE = """Olá, *{loja}*! Novo pedido pelo catálogo:

{itens}

*Total estimado:* {total}
*Recebimento:* {recebimento}
*Endereço:* {endereco}
*Pagamento:* {pagamento}
*Cliente:* {cliente}
*Observações:* {observacoes}"""
TOKEN = re.compile(r"\{([^{}]*)\}")


def validate_template(body):
    if not body.strip() or len(body) > 5000:
        raise ValueError("Escreva uma mensagem com até 5.000 caracteres.")
    unknown = set(TOKEN.findall(body)) - FIELDS.keys()
    if unknown or "{" in TOKEN.sub("", body) or "}" in TOKEN.sub("", body):
        raise ValueError("Use apenas os campos disponíveis entre chaves, como {cliente} e {itens}.")
    if "{itens}" not in body or "{total}" not in body:
        raise ValueError("Mantenha {itens} e {total} para incluir os produtos e o valor do pedido.")


def render_message(body, values):
    lines = []
    for line in body.splitlines():
        tokens = TOKEN.findall(line)
        # Remove linhas de campos opcionais não preenchidos pelo cliente.
        if tokens and all(not values.get(key, "") for key in tokens):
            continue
        lines.append(TOKEN.sub(lambda match: str(values.get(match[1], "")), line))
    return "\n".join(lines).strip()


def active_body():
    row = get_db().execute("SELECT body FROM whatsapp_templates WHERE active=1").fetchone()
    return row["body"] if row else DEFAULT_TEMPLATE


def preview_message(body, store_name):
    return render_message(body, dict(
        loja=store_name, itens="1. *2x Produto de exemplo* (Azul) — R$ 49,80",
        total="R$ 49,80", recebimento="Entrega", endereco="Rua Exemplo, 123",
        pagamento="Pix", cliente="Maria", observacoes="Embalar para presente",
    ))
