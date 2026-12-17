"""Persistência do catálogo, fotografias e credenciais em SQLite."""
import json
import sqlite3
from pathlib import Path

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=15)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def product_from_row(row):
    product = dict(row)
    product["options"] = json.loads(product["options"])
    for key in ("active", "in_stock"):
        product[key] = bool(product[key])
    return product


def init_app(app):
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    @app.teardown_appcontext
    def close_db(error=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with app.app_context():
        db = get_db()
        db.executescript('''
        CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS categories (id TEXT PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS images (id TEXT PRIMARY KEY, data BLOB NOT NULL, mime TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS admins (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS whatsapp_templates (
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, body TEXT NOT NULL,
          active INTEGER NOT NULL DEFAULT 0 CHECK(active IN (0,1)));
        CREATE UNIQUE INDEX IF NOT EXISTS whatsapp_one_active
          ON whatsapp_templates(active) WHERE active=1;
        CREATE TABLE IF NOT EXISTS products (
          id TEXT PRIMARY KEY, category_id TEXT NOT NULL REFERENCES categories(id),
          name TEXT NOT NULL, short_desc TEXT NOT NULL, full_desc TEXT NOT NULL,
          price REAL NOT NULL CHECK(price>=0), old_price REAL,
          badge TEXT NOT NULL, puffs TEXT NOT NULL, in_stock INTEGER NOT NULL DEFAULT 1,
          active INTEGER NOT NULL DEFAULT 1, option_label TEXT NOT NULL,
          options TEXT NOT NULL, image TEXT NOT NULL);
        ''')
        if not db.execute("SELECT 1 FROM metadata WHERE key='seeded'").fetchone():
            from app.data.catalog import CATEGORIES, PRODUCTS
            with db:
                db.executemany("INSERT INTO categories VALUES (:id, :name)", CATEGORIES[1:])
                for product in PRODUCTS:
                    save_product(product)
                db.execute("INSERT INTO metadata VALUES ('seeded','1')")

    @app.cli.command("create-admin")
    @click.option("--username", prompt="Usuário", default="admin")
    @click.password_option(prompt="Senha (mínimo 8 caracteres)")
    def create_admin(username, password):
        """Cria ou atualiza o acesso ao painel pelo terminal local."""
        if len(password) < 8 or not username.strip():
            raise click.ClickException("Informe usuário e senha com pelo menos 8 caracteres.")
        db = get_db()
        with db:
            db.execute("INSERT INTO admins VALUES (?,?) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash",
                       (username.strip(), generate_password_hash(password)))
        click.echo("Acesso criado. Entre em /admin/login.")


def save_product(product):
    data = dict(product)
    data["options"] = json.dumps(data["options"], ensure_ascii=False)
    columns = ("id", "category_id", "name", "short_desc", "full_desc", "price", "old_price", "badge", "puffs", "in_stock", "active", "option_label", "options", "image")
    get_db().execute(f"INSERT INTO products ({','.join(columns)}) VALUES ({','.join(':'+c for c in columns)}) ON CONFLICT(id) DO UPDATE SET " +
                     ','.join(f"{c}=excluded.{c}" for c in columns if c != "id"), data)
