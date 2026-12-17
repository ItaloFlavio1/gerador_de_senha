"""Painel autenticado para administrar a vitrine."""
from decimal import Decimal, InvalidOperation
from functools import wraps
from io import BytesIO
import secrets
import unicodedata
import re
from uuid import uuid4

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for, send_file
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash

from app.data import filter_products, get_categories, get_product_by_id
from app.data.catalog import build_product_artwork
from app.database import get_db, save_product
from app.services.message_templates import DEFAULT_TEMPLATE, FIELDS, preview_message, validate_template

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


@admin_bp.app_context_processor
def template_helpers():
    return {"csrf_token": csrf_token}


@admin_bp.before_request
def protect_forms():
    if request.method == "POST":
        token = session.get("csrf", "")
        if not token or not secrets.compare_digest(token, request.form.get("csrf_token", "")):
            abort(400, "Formulário expirado. Atualize a página e tente novamente.")


@admin_bp.after_request
def private_pages(response):
    response.headers["Cache-Control"] = "no-store"
    return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)
    return wrapped


def page(template, **kwargs):
    return render_template(template, store=current_app.config["STORE_CONFIG"], **kwargs)


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        row = get_db().execute("SELECT * FROM admins WHERE username=?", (request.form.get("username", "").strip(),)).fetchone()
        if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
            session.clear()
            session["admin"] = row["username"]
            return redirect(url_for("admin.index"))
        flash("Usuário ou senha inválidos.", "error")
    return page("admin/login.html")


@admin_bp.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@admin_bp.get("/")
@login_required
def index():
    return page("admin/index.html", products=filter_products(query=request.args.get("q", ""), include_hidden=True))


@admin_bp.route("/mensagens", methods=["GET", "POST"])
@admin_bp.route("/mensagens/<int:model_id>", methods=["GET", "POST"])
@login_required
def messages(model_id=None):
    db = get_db()
    model = db.execute("SELECT * FROM whatsapp_templates WHERE id=?", (model_id,)).fetchone() if model_id else None
    if model_id and not model:
        abort(404)
    draft = dict(model) if model else dict(name="", body=DEFAULT_TEMPLATE)
    if request.method == "POST":
        action = request.form.get("action", "")
        try:
            if action in ("preview", "save", "save_apply"):
                draft.update(name=request.form.get("name", "").strip(), body=request.form.get("body", "").strip())
                validate_template(draft["body"])
                if action != "preview" and (not draft["name"] or len(draft["name"]) > 80):
                    raise ValueError("Informe um nome para o modelo com até 80 caracteres.")
            elif action not in ("apply", "delete", "restore"):
                abort(400)
            if action in ("apply", "delete") and not model:
                abort(404)
            if action != "preview":
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if action == "restore":
                        db.execute("UPDATE whatsapp_templates SET active=0")
                        flash("Mensagem original aplicada aos próximos pedidos.", "success")
                    elif action == "delete":
                        db.execute("DELETE FROM whatsapp_templates WHERE id=?", (model_id,))
                        flash("Modelo excluído. Se estava em uso, a mensagem original foi restaurada.", "success")
                    else:
                        if action in ("save", "save_apply"):
                            if model:
                                db.execute("UPDATE whatsapp_templates SET name=?, body=? WHERE id=?", (draft["name"], draft["body"], model_id))
                            else:
                                model_id = db.execute("INSERT INTO whatsapp_templates(name,body) VALUES (?,?)", (draft["name"], draft["body"])).lastrowid
                        if action in ("apply", "save_apply"):
                            db.execute("UPDATE whatsapp_templates SET active=0")
                            db.execute("UPDATE whatsapp_templates SET active=1 WHERE id=?", (model_id,))
                            flash("Modelo aplicado. Os próximos pedidos já usarão essa mensagem.", "success")
                        else:
                            flash("Modelo salvo. Os próximos pedidos usarão as alterações." if model and model["active"] else "Modelo salvo. Para usá-lo nos pedidos, clique em Aplicar.", "success")
                return redirect(url_for("admin.messages", model_id=model_id) if action not in ("delete", "restore") else url_for("admin.messages"))
        except ValueError as error:
            flash(str(error), "error")
    models = db.execute("SELECT * FROM whatsapp_templates ORDER BY active DESC, name, id").fetchall()
    active = next((row for row in models if row["active"]), None)
    return page("admin/messages.html", models=models, draft=draft, model_id=model_id,
                active=active, fields=FIELDS,
                preview=preview_message(draft["body"], current_app.config["STORE_CONFIG"]["store_name"]))


def category_slug(name):
    if not name or len(name) > 100:
        raise ValueError("Informe um nome de categoria com até 100 caracteres.")
    slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()).strip("-")
    if not slug or slug == "all":
        raise ValueError("Informe outro nome de categoria.")
    return slug


@admin_bp.route("/categorias", methods=["GET", "POST"])
@login_required
def categories():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        try:
            slug = category_slug(name)
            db = get_db()
            with db:
                if db.execute("SELECT 1 FROM categories WHERE id=?", (slug,)).fetchone():
                    raise ValueError("Já existe uma categoria com esse nome.")
                db.execute("INSERT INTO categories (id, name) VALUES (?, ?)", (slug, name))
            flash("Categoria adicionada. Ela já está disponível na loja.", "success")
            return redirect(url_for("admin.categories"))
        except ValueError as error:
            flash(str(error), "error")
    rows = get_db().execute("SELECT c.id, c.name, COUNT(p.id) AS product_count FROM categories c LEFT JOIN products p ON p.category_id=c.id GROUP BY c.id, c.name ORDER BY c.name").fetchall()
    return page("admin/categories.html", categories=rows)


@admin_bp.route("/categorias/<category_id>/excluir", methods=["GET", "POST"])
@login_required
def delete_category(category_id):
    db = get_db()
    category = db.execute("SELECT * FROM categories WHERE id=?", (category_id,)).fetchone()
    if not category:
        abort(404)
    if request.method == "POST":
        try:
            with db:
                # Lock before counting so a product cannot be added during deletion.
                db.execute("BEGIN IMMEDIATE")
                count = db.execute("SELECT COUNT(*) FROM products WHERE category_id=?", (category_id,)).fetchone()[0]
                if count:
                    target = request.form.get("target_category_id", "")
                    if target == category_id or not db.execute("SELECT 1 FROM categories WHERE id=?", (target,)).fetchone():
                        raise ValueError("Escolha outra categoria para receber os produtos antes de excluir.")
                    db.execute("UPDATE products SET category_id=? WHERE category_id=?", (target, category_id))
                db.execute("DELETE FROM categories WHERE id=?", (category_id,))
            flash("Categoria excluída. Os produtos foram preservados.", "success")
            return redirect(url_for("admin.categories"))
        except ValueError as error:
            flash(str(error), "error")
    count = db.execute("SELECT COUNT(*) FROM products WHERE category_id=?", (category_id,)).fetchone()[0]
    others = [c for c in get_categories()[1:] if c["id"] != category_id]
    return page("admin/delete_category.html", category=category, product_count=count, categories=others)


def money(raw, optional=False):
    raw = raw.strip().replace(",", ".")
    if not raw and optional:
        return None
    try:
        value = Decimal(raw)
        if not value.is_finite() or value < 0 or value > 9999999 or value != value.quantize(Decimal("0.01")):
            raise ValueError()
        return float(value)
    except (InvalidOperation, ValueError):
        raise ValueError("Informe preços válidos, positivos e com até duas casas decimais.")


def read_image(upload):
    data = upload.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("A foto deve ter no máximo 5 MB.")
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format not in ("JPEG", "PNG", "WEBP") or image.width * image.height > 20000000:
                raise ValueError("Use uma foto JPG, PNG ou WebP de até 20 megapixels.")
            mime = Image.MIME[image.format]
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("A foto enviada é inválida.")
    return data, mime


@admin_bp.route("/produtos/novo", methods=["GET", "POST"])
@admin_bp.route("/produtos/<product_id>/editar", methods=["GET", "POST"])
@login_required
def edit_product(product_id=None):
    product = get_product_by_id(product_id, include_hidden=True) if product_id else None
    if product_id and not product:
        abort(404)
    draft = dict(product or dict(active=True, in_stock=True, options=[], option_label="Escolha o sabor", puffs="1 litro"))
    if request.method == "POST":
        fields = ("name", "short_desc", "full_desc", "badge", "puffs", "option_label")
        draft.update({field: request.form.get(field, "").strip() for field in fields})
        draft.update(active="active" in request.form, in_stock="in_stock" in request.form)
        draft["options"] = []
        for line in request.form.get("options", "").splitlines():
            line = line.strip()
            if line:
                available = not line.startswith("!")
                name = line.lstrip("!").strip()
                if name and not any(o["name"] == name for o in draft["options"]):
                    draft["options"].append(dict(name=name, available=available))
        draft["price"] = request.form.get("price", "")
        draft["old_price"] = request.form.get("old_price", "")
        draft["category_id"] = request.form.get("category_id", "")
        try:
            if not draft["name"] or len(draft["name"]) > 160:
                raise ValueError("Informe um nome com até 160 caracteres.")
            draft["price"] = money(draft["price"])
            draft["old_price"] = money(draft["old_price"], optional=True)
            if draft["old_price"] is not None and draft["old_price"] <= draft["price"]:
                raise ValueError("O preço original deve ser maior que o preço de venda para gerar desconto.")
            new_category = request.form.get("new_category", "").strip()
            if not new_category and not get_db().execute("SELECT 1 FROM categories WHERE id=?", (draft["category_id"],)).fetchone():
                raise ValueError("Selecione ou crie uma categoria.")
            upload = request.files.get("photo")
            photo = read_image(upload) if upload and upload.filename else None
            draft["id"] = product_id or "produto-" + uuid4().hex[:12]
            draft["image"] = (product or {}).get("image") or build_product_artwork(draft["name"])
            if "remove_photo" in request.form:
                draft["image"] = build_product_artwork(draft["name"])
            with get_db():
                if new_category:
                    slug = category_slug(new_category)
                    get_db().execute("INSERT INTO categories VALUES (?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name", (slug, new_category))
                    draft["category_id"] = slug
                if photo:
                    image_id = uuid4().hex
                    get_db().execute("INSERT INTO images VALUES (?,?,?)", (image_id, *photo))
                    draft["image"] = url_for("admin.product_image", image_id=image_id)
                save_product(draft)
                if product and product["image"] != draft["image"]:
                    delete_unused_image(product["image"])
            flash("Produto salvo. A vitrine já foi atualizada.", "success")
            return redirect(url_for("admin.index"))
        except ValueError as error:
            flash(str(error), "error")
    return page("admin/product.html", product=draft, editing=bool(product_id), categories=get_categories()[1:])


def delete_unused_image(image_url):
    prefix = "/admin/imagens/"
    if image_url.startswith(prefix) and not get_db().execute("SELECT 1 FROM products WHERE image=?", (image_url,)).fetchone():
        get_db().execute("DELETE FROM images WHERE id=?", (image_url[len(prefix):],))


@admin_bp.get("/produtos/<product_id>/excluir")
@login_required
def confirm_delete(product_id):
    product = get_product_by_id(product_id, include_hidden=True)
    if not product:
        abort(404)
    return page("admin/delete.html", product=product)


@admin_bp.post("/produtos/<product_id>/excluir")
@login_required
def delete_product(product_id):
    product = get_product_by_id(product_id, include_hidden=True)
    if not product:
        abort(404)
    with get_db():
        get_db().execute("DELETE FROM products WHERE id=?", (product_id,))
        delete_unused_image(product["image"])
    flash("Produto excluído da loja.", "success")
    return redirect(url_for("admin.index"))


@admin_bp.get("/imagens/<image_id>")
def product_image(image_id):
    image = get_db().execute("SELECT * FROM images WHERE id=?", (image_id,)).fetchone()
    if not image:
        abort(404)
    response = send_file(BytesIO(image["data"]), mimetype=image["mime"])
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
