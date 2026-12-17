"""Utensílios de demonstração e consultas do catálogo persistido."""
from html import escape
from urllib.parse import quote


ARTWORK = {
    "caneca": '<path d="M160 140h160v125q0 35-35 35h-90q-35 0-35-35z" fill="#c28567"/><path d="M320 165h25q45 0 45 45t-45 45h-25" fill="none" stroke="#c28567" stroke-width="22"/><ellipse cx="240" cy="140" rx="80" ry="14" fill="#e6bd9f"/>',
    "garrafa": '<rect x="209" y="60" width="62" height="37" rx="10" fill="#455341"/><path d="M210 94h60v32q35 20 35 55v133q0 22-22 22h-86q-22 0-22-22V181q0-35 35-55z" fill="#879d87"/><rect x="175" y="197" width="130" height="53" rx="5" fill="#dce3d6"/>',
    "pote": '<rect x="125" y="140" width="230" height="160" rx="22" fill="#dce5db" stroke="#92a28d" stroke-width="3"/><rect x="113" y="124" width="254" height="29" rx="10" fill="#879d87"/><path d="M147 171v100" stroke="#fff" stroke-width="8" stroke-linecap="round"/>',
    "talheres": '<g fill="none" stroke="#8c9b88" stroke-width="13" stroke-linecap="round"><path d="M175 80v85q0 25 25 25t25-25V80M200 80v245M150 80v85q0 25 25 25M285 182v143"/></g><ellipse cx="285" cy="128" rx="34" ry="60" fill="#8c9b88"/>',
    "espatula": '<g transform="rotate(28 240 200)"><rect x="226" y="178" width="28" height="160" rx="12" fill="#bc8b62"/><rect x="185" y="70" width="110" height="145" rx="22" fill="#788c74"/><path d="M215 100v65M240 100v65M265 100v65" stroke="#e5ebdf" stroke-width="8" stroke-linecap="round"/></g>',
    "organizador": '<path d="M115 150h250l-20 150H135z" fill="#c8b49b"/><path d="M115 150h250" stroke="#ac9578" stroke-width="16" stroke-linecap="round"/><g stroke="#eee3d3" stroke-width="9"><path d="M160 180v90M200 180v90M240 180v90M280 180v90M320 180v90"/></g><rect x="205" y="163" width="70" height="26" rx="12" fill="#eee3d3"/>',
}


def build_product_artwork(title, subtitle="Utensílios para o dia a dia", kind="caneca"):
    """Ilustração vetorial local; fotos podem ser substituídas no painel."""
    drawing = ARTWORK.get(kind, ARTWORK["caneca"])
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 400">
    <rect width="480" height="400" fill="#f2f1eb"/>
    <ellipse cx="240" cy="339" rx="130" ry="12" fill="#e4e4da"/>
    {drawing}<title>{escape(title)}</title><desc>{escape(subtitle)}</desc></svg>'''
    return "data:image/svg+xml;charset=UTF-8," + quote(svg)


CATEGORIES = [
    {"id": "all", "name": "Todos os produtos"},
    {"id": "cozinha", "name": "Cozinha"},
    {"id": "mesa", "name": "Mesa e dia a dia"},
    {"id": "organizacao", "name": "Organização"},
]


def demo_product(id, category, name, description, price, presentation, kind, options=()):
    return dict(id=id, category_id=category, name=name, short_desc=description,
                full_desc=description + " Produto e valor de demonstração; ajuste as informações no painel antes de vender.",
                price=price, old_price=None, badge="Exemplo", puffs=presentation,
                in_stock=True, active=True, option_label="Escolha a cor",
                options=[{"name": name, "available": True} for name in options],
                image=build_product_artwork(name, kind=kind))


PRODUCTS = [
    demo_product("caneca-ceramica", "mesa", "Caneca de cerâmica", "Uma pausa para o café, com mais charme.", 24.90, "350 ml", "caneca", ("Terracota", "Areia", "Verde")),
    demo_product("garrafa-reutilizavel", "mesa", "Garrafa reutilizável", "Leve água com você ao longo do dia.", 29.90, "600 ml", "garrafa", ("Verde", "Areia")),
    demo_product("pote-hermetico", "cozinha", "Pote com tampa", "Praticidade para guardar seus alimentos.", 18.90, "1 litro", "pote"),
    demo_product("kit-talheres", "cozinha", "Kit de talheres", "Garfo e colher para acompanhar sua rotina.", 14.90, "2 peças", "talheres"),
    demo_product("espatula-silicone", "cozinha", "Espátula de silicone", "Seu preparo do dia a dia, mais simples.", 16.90, "1 unidade", "espatula"),
    demo_product("cesto-organizador", "organizacao", "Cesto organizador", "Um lugar para cada pequeno essencial.", 22.90, "Tamanho P", "organizador"),
]


def get_categories():
    from app.database import get_db
    return [{"id": "all", "name": "Todos os produtos"}] + [dict(row) for row in get_db().execute("SELECT id, name FROM categories ORDER BY name")]


def get_product_by_id(product_id, include_hidden=False):
    from app.database import get_db, product_from_row
    row = get_db().execute("SELECT * FROM products WHERE id=?" + ("" if include_hidden else " AND active=1"), (product_id,)).fetchone()
    return product_from_row(row) if row else None


def filter_products(category_id="all", query="", include_hidden=False):
    from app.database import get_db, product_from_row
    rows = get_db().execute("SELECT * FROM products" + ("" if include_hidden else " WHERE active=1") + " ORDER BY rowid")
    products = [product_from_row(row) for row in rows]
    term = (query or "").strip().casefold()
    return [p for p in products if (category_id == "all" or p["category_id"] == category_id) and
            (not term or term in (p["name"] + " " + p["short_desc"] + " " + " ".join(o["name"] for o in p["options"])).casefold())]
