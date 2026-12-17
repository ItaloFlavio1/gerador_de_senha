"""Verifica a entrada de producao sem tocar no banco local."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

from app.config import Config


class ProductionTests(unittest.TestCase):
    def test_missing_secret_prevents_startup(self):
        for secret in ("", "curta", "dev-secret-change-in-production"):
            with self.subTest(secret=secret), patch.dict(os.environ, {"SECRET_KEY": secret}):
                with self.assertRaises(RuntimeError):
                    runpy.run_path("wsgi.py")

    def test_https_proxy_and_secure_session(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(Config, "DATABASE", str(Path(directory) / "test.sqlite3"), create=True):
                with patch.dict(os.environ, {"SECRET_KEY": "a" * 64, "SESSION_COOKIE_SECURE": "true"}):
                    app = runpy.run_path("wsgi.py")["app"]
            self.assertFalse(app.debug)
            client = app.test_client()
            login = client.get("/admin/login", base_url="https://loja.example")
            self.assertEqual(login.status_code, 200)
            cookie = login.headers["Set-Cookie"]
            self.assertIn("Secure", cookie)
            self.assertIn("HttpOnly", cookie)
            response = client.get("/admin", headers={"X-Forwarded-Proto": "https"})
            self.assertTrue(response.headers["Location"].startswith("https://"))
            self.assertEqual(client.get("/").status_code, 200)

    def test_http_session_for_ip_access(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(Config, "DATABASE", str(Path(directory) / "test.sqlite3"), create=True):
                with patch.dict(os.environ, {"SECRET_KEY": "a" * 64, "SESSION_COOKIE_SECURE": "false"}):
                    app = runpy.run_path("wsgi.py")["app"]
            self.assertFalse(app.debug)
            client = app.test_client()
            response = client.get("/admin/login", base_url="http://203.0.113.10")
            self.assertEqual(response.status_code, 200)
            cookie = response.headers["Set-Cookie"]
            self.assertNotIn("Secure", cookie)
            self.assertIn("HttpOnly", cookie)
            self.assertIn("SameSite=Lax", cookie)
            self.assertEqual(client.get("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()
