"""Entrada de produção: executar somente atrás do proxy Caddy."""
import os

from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.config import Config


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "true").lower() != "false"
    SECRET_KEY = os.environ.get("SECRET_KEY", "")


if len(ProductionConfig.SECRET_KEY) < 32 or ProductionConfig.SECRET_KEY == "dev-secret-change-in-production":
    raise RuntimeError("Configure SECRET_KEY com pelo menos 32 caracteres aleatórios.")

app = create_app(ProductionConfig)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
