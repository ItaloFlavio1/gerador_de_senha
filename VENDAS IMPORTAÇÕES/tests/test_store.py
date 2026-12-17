"""Verifica persistência, proteção do painel e preços de pedidos."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from werkzeug.security import generate_password_hash

from app import create_app
from app.config import Config
from app.database import get_db


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        class TestConfig(Config):
            TESTING = True
            SECRET_KEY = "test-only-secret"
            DATABASE = str(Path(self.directory.name) / "test.sqlite3")
        self.config = TestConfig
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        with self.app.app_context(), get_db() as db:
            db.execute("INSERT INTO admins VALUES (?,?)", ("admin", generate_password_hash("test-password")))

    def tearDown(self):
        self.directory.cleanup()

    def token(self):
        with self.client.session_transaction() as session:
            session["csrf"] = "test-csrf"
        return "test-csrf"

    def login(self):
        result = self.client.post("/admin/login", data=dict(username="admin", password="test-password", csrf_token=self.token()))
        self.assertEqual(result.status_code, 302)

    def form(self, **changes):
        data = dict(csrf_token=self.token(), name="Caneca de teste", category_id="mesa", short_desc="Teste", full_desc="Descrição", price="5,50", old_price="7,00", badge="Oferta", puffs="350 ml", option_label="Cor", options="Areia\n!Verde", active="on", in_stock="on")
        data.update(changes)
        return data

    def order(self, **changes):
        data = dict(items=[dict(product_id="caneca-ceramica", option="Terracota", qty=2, price=0.01)], delivery_method="retirada", payment_method="Pix", customer_name="Cliente", notes="Embalar para presente")
        data.update(changes)
        return self.client.post("/api/pedido/whatsapp", json=data)

    def test_seed_store_and_protected_admin(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/produto/caneca-ceramica").status_code, 200)
        products = self.client.get("/api/produtos").json["products"]
        self.assertEqual(len(products), 6)
        self.assertEqual({p["category_id"] for p in products}, {"cozinha", "mesa", "organizacao"})
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.assertEqual(self.client.post("/admin/login", data=dict(username="admin", password="test-password")).status_code, 400)
        self.login()
        for path in ("/admin/", "/admin/produtos/novo", "/admin/produtos/caneca-ceramica/editar", "/admin/produtos/caneca-ceramica/excluir"):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_photos_edit_persistence_and_delete(self):
        self.login()
        photo = BytesIO()
        Image.new("RGB", (10, 10), "blue").save(photo, "PNG")
        photo.seek(0)
        result = self.client.post("/admin/produtos/novo", data=self.form(photo=(photo, "foto.png"), new_category="Utensílios especiais"))
        self.assertEqual(result.status_code, 302)
        product = self.client.get("/api/produtos?q=teste").json["products"][0]
        self.assertEqual(product["price"], 5.5)
        self.assertEqual(product["category_id"], "utensilios-especiais")
        image_url = product["image"]
        self.assertEqual(self.client.get(image_url).mimetype, "image/png")
        restarted = create_app(self.config).test_client()
        self.assertEqual(restarted.get("/api/produtos/" + product["id"]).json["product"]["price"], 5.5)
        hidden = self.form(price="4,25", remove_photo="on")
        hidden.pop("active")
        result = self.client.post(f"/admin/produtos/{product['id']}/editar", data=hidden)
        self.assertEqual(result.status_code, 302)
        self.assertEqual(self.client.get("/api/produtos/" + product["id"]).status_code, 404)
        self.assertEqual(self.client.get(image_url).status_code, 404)
        self.assertEqual(self.client.post(f"/admin/produtos/{product['id']}/excluir", data=dict(csrf_token=self.token())).status_code, 302)
        self.assertEqual(self.client.get("/api/produtos").json["count"], 6)

    def test_order_current_price_and_validation(self):
        response = self.order()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["total"], 49.8)
        self.assertIn("2x Caneca de cerâmica", response.json["message_text"])
        self.assertIn("Terracota", response.json["message_text"])
        self.assertIn("Embalar para presente", response.json["message_text"])
        self.assertTrue(response.json["whatsapp_url"].startswith("https://wa.me/"))
        with self.app.app_context(), get_db() as db:
            db.execute("UPDATE products SET price=4.25 WHERE id='caneca-ceramica'")
        self.assertEqual(self.order().json["total"], 8.5)
        for quantity in (0, -1, 1.5, True, 1000):
            self.assertEqual(self.order(items=[dict(product_id="caneca-ceramica", option="Terracota", qty=quantity)]).status_code, 400)
        self.assertEqual(self.order(items=[dict(product_id="caneca-ceramica", option="Cor inexistente", qty=1)]).status_code, 400)
        self.assertEqual(self.client.post("/api/pedido/whatsapp", json=[1]).status_code, 400)
        with self.app.app_context(), get_db() as db:
            db.execute("UPDATE products SET in_stock=0 WHERE id='caneca-ceramica'")
        self.assertEqual(self.order().status_code, 400)

    def test_invalid_price_and_photo_do_not_create_product(self):
        self.login()
        for changes in (dict(price="nan"), dict(price="-1"), dict(price="5.123"), dict(old_price="1"), dict(photo=(BytesIO(b"not an image"), "foto.png"))):
            result = self.client.post("/admin/produtos/novo", data=self.form(**changes))
            self.assertEqual(result.status_code, 200)
            self.assertEqual(self.client.get("/api/produtos").json["count"], 6)

    def test_categories_create_validate_delete_and_persist(self):
        self.assertEqual(self.client.get("/admin/categorias").status_code, 302)
        self.assertEqual(self.client.get("/admin/categorias/mesa/excluir").status_code, 302)
        self.assertEqual(self.client.post("/admin/categorias", data={"name": "Teste"}).status_code, 400)
        self.login()
        self.assertEqual(self.client.get("/admin/categorias").status_code, 200)
        for name in ("", "all", "!!!", "x" * 101):
            self.assertEqual(self.client.post("/admin/categorias", data=dict(name=name, csrf_token=self.token())).status_code, 200)
        result = self.client.post("/admin/categorias", data=dict(name="Acessórios", csrf_token=self.token()), follow_redirects=True)
        self.assertIn("Acessórios", result.get_data(as_text=True))
        self.assertEqual(self.client.post("/admin/categorias", data=dict(name="ACESSORIOS", csrf_token=self.token())).status_code, 200)
        with create_app(self.config).app_context():
            self.assertEqual(get_db().execute("SELECT name FROM categories WHERE id='acessorios'").fetchone()[0], "Acessórios")
        self.assertEqual(self.client.get("/admin/categorias/acessorios/excluir").status_code, 200)
        self.assertEqual(self.client.post("/admin/categorias/acessorios/excluir", data=dict(csrf_token=self.token())).status_code, 302)
        self.assertEqual(self.client.get("/admin/categorias/acessorios/excluir").status_code, 404)

    def test_category_deletion_requires_transfer_and_preserves_all_products(self):
        self.login()
        path = "/admin/categorias/mesa/excluir"
        self.assertEqual(self.client.get(path).status_code, 200)
        self.client.post("/admin/categorias", data=dict(name="Importados", csrf_token=self.token()))
        with self.app.app_context(), get_db() as db:
            db.execute("UPDATE products SET active=0 WHERE id='caneca-ceramica'")
            before = [dict(row) for row in db.execute("SELECT * FROM products ORDER BY id")]
        for target in ("", "inexistente", "mesa"):
            self.assertEqual(self.client.post(path, data=dict(target_category_id=target, csrf_token=self.token())).status_code, 200)
        self.assertEqual(self.client.post(path, data=dict(target_category_id="importados", csrf_token=self.token()), follow_redirects=True).status_code, 200)
        with self.app.app_context():
            db = get_db()
            self.assertIsNone(db.execute("SELECT 1 FROM categories WHERE id='mesa'").fetchone())
            after = [dict(row) for row in db.execute("SELECT * FROM products ORDER BY id")]
            for product in before:
                if product["category_id"] == "mesa":
                    product["category_id"] = "importados"
            self.assertEqual(after, before)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_empty_catalog_stays_empty(self):
        with self.app.app_context(), get_db() as db:
            db.execute("DELETE FROM products")
        restarted = create_app(self.config).test_client()
        self.assertEqual(restarted.get("/api/produtos").json["count"], 0)

    def test_message_models_save_preview_apply_and_persist(self):
        self.assertEqual(self.client.get('/admin/mensagens').status_code, 302)
        self.assertEqual(self.client.post('/admin/mensagens', data={'action': 'restore'}).status_code, 400)
        self.login()
        body = 'Oi {cliente}, pedido para {loja}:\n{itens}\nTotal: {total}\nEndereço: {endereco}\n{pagamento}\n{observacoes}'
        data = dict(csrf_token=self.token(), name='Personalizada', body=body, action='preview')
        preview = self.client.post('/admin/mensagens', data=data)
        self.assertEqual(preview.status_code, 200)
        self.assertIn('Oi Maria', preview.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM whatsapp_templates').fetchone()[0], 0)
        data['action'] = 'save'
        result = self.client.post('/admin/mensagens', data=data)
        self.assertEqual(result.status_code, 302)
        path = result.location
        self.assertIn('Novo pedido pelo catálogo', self.order().json['message_text'])
        self.client.post(path, data=dict(csrf_token=self.token(), action='apply'))
        order = self.order(customer_name='{total}<script>')
        self.assertIn('Oi {total}<script>', order.json['message_text'])
        self.assertIn('Total: R$ 49,80', order.json['message_text'])
        self.assertNotIn('Endereço:', order.json['message_text'])
        self.assertIn('2x Caneca de cerâmica', order.json['message_text'])
        self.assertIn('Embalar para presente', order.json['message_text'])
        restarted = create_app(self.config).test_client()
        self.assertIn('Oi Cliente', restarted.post('/api/pedido/whatsapp', json=dict(items=[dict(product_id='caneca-ceramica', option='Terracota')], delivery_method='retirada', payment_method='Pix', customer_name='Cliente')).json['message_text'])
        self.client.post('/admin/mensagens', data=dict(csrf_token=self.token(), name='Outro', body='{itens}\n{total}', action='save_apply'))
        with self.app.app_context():
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM whatsapp_templates WHERE active=1').fetchone()[0], 1)
        self.client.post('/admin/mensagens', data=dict(csrf_token=self.token(), action='restore'))
        self.assertIn('Novo pedido pelo catálogo', self.order().json['message_text'])
        self.client.post(path, data=dict(csrf_token=self.token(), action='apply'))
        self.client.post(path, data=dict(csrf_token=self.token(), action='delete'))
        self.assertIn('Novo pedido pelo catálogo', self.order().json['message_text'])
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_message_models_reject_invalid_fields_and_escape_preview(self):
        self.login()
        for body in ('', '{itens}', '{total}', '{itens} {total} {desconhecido}', '{itens} {total} {cliente.__class__}', '{itens} {total} {', '{itens} {total}' + 'x' * 5000):
            response = self.client.post('/admin/mensagens', data=dict(csrf_token=self.token(), name='Teste', body=body, action='save_apply'))
            self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM whatsapp_templates').fetchone()[0], 0)
        response = self.client.post('/admin/mensagens', data=dict(csrf_token=self.token(), name='Teste', body='<script>alert(1)</script> {itens} {total}', action='preview'))
        self.assertNotIn('<script>alert(1)</script>', response.get_data(as_text=True))
        self.assertIn('&lt;script&gt;', response.get_data(as_text=True))

    def test_unavailable_flavor_hidden_product_and_logout(self):
        self.login()
        self.client.post("/admin/produtos/caneca-ceramica/editar", data=self.form(options="!Terracota\nAreia"))
        self.assertEqual(self.order().status_code, 400)
        hidden = self.form()
        hidden.pop("active")
        self.client.post("/admin/produtos/caneca-ceramica/editar", data=hidden)
        self.assertEqual(self.order().status_code, 400)
        self.assertEqual(self.client.get("/produto/caneca-ceramica").status_code, 404)
        self.assertEqual(self.client.post("/admin/logout", data=dict(csrf_token=self.token())).status_code, 302)
        self.assertEqual(self.client.post("/admin/produtos/novo", data=self.form()).status_code, 302)
        self.assertEqual(self.client.get("/api/produtos").json["count"], 5)


if __name__ == "__main__":
    unittest.main()
