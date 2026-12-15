import json
import pathlib
import tempfile
import unittest

import test_app
from flask_migrate import check, upgrade
from sqlalchemy import inspect, text

from miaulink import create_app
from miaulink.extensions import db
from miaulink.models import AdminUser
from miaulink.repositories.json_repository import JsonUrlRepository
from miaulink.services.legacy_import import LegacyImportError, LegacyImportService


class OperationsTests(test_app.DatabaseTestCase):
    def test_admin_cli_validates_and_hashes(self):
        runner = self.app.test_cli_runner()
        self.assertNotEqual(runner.invoke(args=['admin-create', '--username', 'a', '--password', 'short']).exit_code, 0)
        self.assertNotEqual(runner.invoke(args=['admin-create', '--username', 'admin', '--password', 'short']).exit_code, 0)
        result = runner.invoke(args=['admin-create', '--username', 'operator', '--password', 'synthetic-password-123'])
        self.assertEqual(result.exit_code, 0, result.output)
        admin = db.session.scalar(db.select(AdminUser))
        self.assertNotEqual(admin.password_hash, 'synthetic-password-123')
        self.assertNotEqual(runner.invoke(args=['admin-create', '--username', 'operator', '--password', 'synthetic-password-123']).exit_code, 0)

    def test_factory_refuses_missing_secret_or_invalid_base_url(self):
        with self.assertRaises(RuntimeError):
            create_app({'TESTING': False, 'SECRET_KEY': None})
        with self.assertRaises(RuntimeError):
            create_app({'TESTING': True, 'BASE_URL': 'ftp://example.com'})

    def test_static_routes_and_security_headers(self):
        for path in ['/robots.txt', '/sitemap.xml', '/google6af16fcaec3b096b.html', '/static/copy.js']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
            self.assertIn('default-src', response.headers['Content-Security-Policy'])
            response.close()

    def test_residual_json_repository_roundtrip_and_import_validation(self):
        path = pathlib.Path(self.temp_dir.name) / 'legacy.json'
        repo = JsonUrlRepository(path)
        self.assertEqual(repo.load(), {})
        path.write_text('', encoding='utf-8')
        self.assertEqual(repo.load(), {})
        repo.save({'old': 'https://example.com'})
        self.assertEqual(repo.load()['old']['acessos'], 0)
        importer = LegacyImportService()
        for invalid in [[], {'bad': None}, {'': 'https://example.com'}, {'x': {'url': ''}}, {'x': {'url': 'https://example.com', 'acessos': -1}}, {'a': 'https://example.com', 'b': 'https://example.com'}]:
            path.write_text(json.dumps(invalid), encoding='utf-8')
            with self.assertRaises(LegacyImportError):
                importer.parse(path)
        path.write_text('{', encoding='utf-8')
        with self.assertRaises(LegacyImportError):
            importer.parse(path)

    def test_legacy_import_does_not_conflict_with_another_owners_url(self):
        from miaulink.models import User
        db.session.add(User(username='alice', password_hash='synthetic'))
        db.session.commit()
        owner = db.session.scalar(db.select(User.id))
        self.app.extensions['url_service'].shorten('https://example.com', owner_id=owner)
        path = pathlib.Path(self.temp_dir.name) / 'legacy.json'
        path.write_text(json.dumps({'LEGACY': {'url': 'https://example.com', 'acessos': 3}}), encoding='utf-8')
        self.assertEqual(LegacyImportService().import_file(path).imported, 1)


class UpgradeTests(unittest.TestCase):
    def test_upgrade_preserves_previous_revision_data_and_matches_models(self):
        with tempfile.TemporaryDirectory() as directory:
            app = create_app({'TESTING': True, 'RATELIMIT_ENABLED': False, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + (pathlib.Path(directory) / 'upgrade.sqlite3').as_posix()})
            migrations = str(pathlib.Path(__file__).resolve().parents[1] / 'migrations')
            with app.app_context():
                try:
                    upgrade(directory=migrations, revision='98af1df77db8')
                    db.session.execute(text("INSERT INTO links (short_code, original_url, click_count) VALUES ('LEGACY', 'https://example.com', 7)"))
                    db.session.commit()
                    upgrade(directory=migrations)
                    row = db.session.execute(text('SELECT short_code, click_count, created_at, owner_id, is_active FROM links')).one()
                    self.assertEqual(tuple(row), ('LEGACY', 7, None, None, 1))
                    self.assertEqual(db.session.execute(text('SELECT count(*) FROM daily_stats')).scalar(), 0)
                    self.assertEqual(db.session.execute(text('PRAGMA integrity_check')).scalar(), 'ok')
                    self.assertEqual(db.session.execute(text('PRAGMA foreign_key_check')).all(), [])
                    indexes = {item['name']: item for item in inspect(db.engine).get_indexes('links')}
                    self.assertFalse(indexes['ix_links_original_url']['unique'])
                    self.assertTrue(indexes['ix_links_short_code']['unique'])
                    db.session.remove()
                    check(directory=migrations)
                finally:
                    db.session.remove()
                    db.engine.dispose()
