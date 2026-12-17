"""Configurações centrais da aplicação e da loja."""

import os


class Config:
    """Configuração base do catálogo Flask."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")

    STORE_CONFIG = {
        "store_name": "IMPORTS CM",
        "store_tagline": "Utilidades para facilitar o seu dia",
        "badge_text": "Aberto para pedidos",
        "city_region": "Campo Mourão - PR",
        # IMPORTANTE: DDI + DDD + Número (somente dígitos). Ex: 5544999999999
        "whatsapp_number": os.environ.get("STORE_WHATSAPP", "5544999999999"),
        "instagram_handle": "",
        "delivery_info": "Entrega na região ou retirada no local",
        "currency": "R$",
        "payment_methods": [
            "Pix",
            "Cartão de Crédito",
            "Cartão de Débito",
            "Dinheiro",
        ],
        "delivery_options": [
            {
                "id": "entrega",
                "label": "Entrega (Delivery)",
                "note": "Taxa a combinar no WhatsApp",
            },
            {
                "id": "retirada",
                "label": "Retirada no local",
                "note": "Sem taxa de entrega",
            },
        ],
    }
