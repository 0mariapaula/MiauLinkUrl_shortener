import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sqlalchemy.exc import IntegrityError

from miaulink import create_app
from miaulink.extensions import db
from miaulink.models import Link
from miaulink.services.legacy_import import LegacyImportError, LegacyImportService
from miaulink.services.url_service import UrlService


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        database_file = Path(self.temp_dir.name) / "test.sqlite3"
        self.app = create_app(
            {
                "TESTING": True,
                "RATELIMIT_ENABLED": False,
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_file.as_posix()}",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()
        self.addCleanup(self.cleanup_database)

    def cleanup_database(self):
        db.session.remove()
        db.drop_all()
        db.session.remove()
        db.engine.dispose()
        self.context.pop()

    def links(self):
        return db.session.scalars(db.select(Link).order_by(Link.id)).all()


class UrlShortenerTestCase(DatabaseTestCase):
    def test_homepage_loads_with_static_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"MiauLink", response.data)

        for asset in ("style.css", "gatoprinci.png"):
            asset_response = self.client.get(f"/static/{asset}")
            self.assertEqual(asset_response.status_code, 200)
            asset_response.close()

    @patch("miaulink.services.url_service.requests.get")
    def test_shorten_preview_redirect_and_access_count(self, requests_get):
        requests_get.return_value.text = "<html><title>Exemplo</title></html>"
        original_url = "https://www.exemplo.com"

        response = self.client.post("/", data={"url": original_url})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.links()), 1)
        link = self.links()[0]
        self.assertEqual(link.click_count, 0)

        repeated = self.client.post("/", data={"url": original_url})
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(len(self.links()), 1)

        preview = self.client.get(f"/{link.short_code}")
        self.assertEqual(preview.status_code, 200)
        self.assertIn("Exemplo", preview.get_data(as_text=True))
        requests_get.assert_called_once_with(original_url, timeout=2)

        qr_code = self.client.get("/qr?url=https://www.exemplo.com")
        self.assertEqual(qr_code.status_code, 200)
        self.assertEqual(qr_code.mimetype, "image/png")

        redirect_response = self.client.post(f"/{link.short_code}/go", follow_redirects=False)
        self.assertEqual(redirect_response.status_code, 302)
        self.assertEqual(redirect_response.headers["Location"], original_url)
        db.session.expire_all()
        self.assertEqual(self.links()[0].click_count, 1)

        stats = self.client.get("/stats")
        self.assertEqual(stats.status_code, 200)
        self.assertIn(b"1", stats.data)

    def test_invalid_url_and_unknown_code(self):
        response = self.client.post("/", data={"url": "not-a-url"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.links(), [])
        self.assertEqual(self.client.get("/missing").status_code, 404)

    def test_persistence_after_new_application_instance(self):
        service = self.app.extensions["url_service"]
        code = service.shorten("https://persist.example")
        database_uri = self.app.config["SQLALCHEMY_DATABASE_URI"]
        db.session.remove()

        second_app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": database_uri,
            }
        )
        with second_app.app_context():
            second_engine = db.engine
            persisted = db.session.scalar(db.select(Link).where(Link.short_code == code))
            self.assertEqual(persisted.original_url, "https://persist.example")
        db.session.remove()
        second_engine.dispose()

    def test_code_collision_is_retried(self):
        service = self.app.extensions["url_service"]
        with patch.object(service, "generate_code", side_effect=["ABC123"]):
            self.assertEqual(service.shorten("https://one.example"), "ABC123")
        with patch.object(service, "generate_code", side_effect=["ABC123", "XYZ789"]):
            self.assertEqual(service.shorten("https://two.example"), "XYZ789")
        self.assertEqual({link.short_code for link in self.links()}, {"ABC123", "XYZ789"})

    def test_negative_click_count_is_rejected(self):
        db.session.add(Link(short_code="NEG001", original_url="https://negative.example", click_count=-1))
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()


class LegacyImportTestCase(DatabaseTestCase):
    def create_legacy_file(self, data):
        path = Path(self.temp_dir.name) / "legacy.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_dry_run_and_idempotent_import(self):
        path = self.create_legacy_file(
            {
                "ABC123": "https://legacy-one.example",
                "DEF456": {"url": "https://legacy-two.example", "acessos": 4},
            }
        )
        importer = LegacyImportService()

        dry_run = importer.import_file(path, dry_run=True)
        self.assertEqual(dry_run.imported, 2)
        self.assertEqual(self.links(), [])

        imported = importer.import_file(path)
        self.assertEqual(imported.imported, 2)
        self.assertEqual(imported.skipped, 0)
        self.assertEqual(len(self.links()), 2)
        self.assertIsNone(self.links()[0].created_at)
        self.assertEqual(self.links()[1].click_count, 4)

        repeated = importer.import_file(path)
        self.assertEqual(repeated.imported, 0)
        self.assertEqual(repeated.skipped, 2)

    def test_conflict_rolls_back_entire_import(self):
        db.session.add(Link(short_code="ABC123", original_url="https://existing.example"))
        db.session.commit()
        path = self.create_legacy_file(
            {
                "NEW001": "https://new.example",
                "ABC123": "https://different.example",
            }
        )
        with self.assertRaises(LegacyImportError):
            LegacyImportService().import_file(path)
        self.assertEqual(len(self.links()), 1)
        self.assertEqual(self.links()[0].original_url, "https://existing.example")
        self.assertIsNone(db.session.scalar(db.select(Link).where(Link.original_url == "https://new.example")))


if __name__ == "__main__":
    unittest.main()
