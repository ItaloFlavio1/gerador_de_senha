"""Blueprints de rotas da aplicação."""

from app.routes.api_routes import api_bp
from app.routes.catalog_routes import catalog_bp

__all__ = ["api_bp", "catalog_bp"]
