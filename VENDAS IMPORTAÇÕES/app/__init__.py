"""Fábrica principal da aplicação Flask (Application Factory)."""

import os
import secrets
from pathlib import Path

from flask import Flask

from app.config import Config
from app.routes import api_bp, catalog_bp
from app.services import format_brl


def create_app(config_class: type[Config] = Config) -> Flask:
    """Cria e configura a instância da aplicação Flask."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    if app.config["SECRET_KEY"] == "dev-secret-change-in-production":
        secret_file = Path(app.instance_path) / "secret.key"
        try:
            with secret_file.open("x", encoding="ascii") as stream:
                stream.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        app.config["SECRET_KEY"] = secret_file.read_text(encoding="ascii")
    app.config.setdefault("DATABASE", os.path.join(app.instance_path, "loja.sqlite3"))
    app.config.update(MAX_CONTENT_LENGTH=6 * 1024 * 1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
    from app.database import init_app
    from app.routes.admin_routes import admin_bp
    init_app(app)
    app.register_blueprint(admin_bp)

    # Filtro Jinja2 para formatar preços em reais nos templates
    @app.template_filter("brl")
    def brl_filter(value: float) -> str:
        currency = app.config["STORE_CONFIG"].get("currency", "R$")
        return format_brl(float(value or 0), currency)

    app.register_blueprint(catalog_bp)
    app.register_blueprint(api_bp)

    return app
