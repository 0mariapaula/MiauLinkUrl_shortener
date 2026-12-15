import re
import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from miaulink import create_app
from miaulink.extensions import db
from miaulink.models import AdminUser
from miaulink.utils.validation import is_valid_url


class SecurityTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        database_file = Path(self.temp_dir.name) / "security.sqlite3"
        self.app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_file.as_posix()}",
                "RATELIMIT_ENABLED": True,
                "SECRET_KEY": "test-only-secret",
            }
        )
        with self.app.app_context():
            db.create_all()
            db.session.add(
                AdminUser(
                    username="admin",
                    password_hash=generate_password_hash("senha-segura-123"),
                )
            )
            db.session.commit()
        self.client = self.app.test_client()
        self.addCleanup(self.cleanup_database)

    def cleanup_database(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.session.remove()
            db.engine.dispose()

    def csrf(self, path="/"):
        response = self.client.get(path)
        match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match)
        return match.group(1)

    def test_url_policy_rejects_unsafe_inputs(self):
        invalid_urls = (
            "ftp://example.com/file",
            "https://user:password@example.com",
            "http://127.0.0.1/admin",
            "http://localhost:5000",
            "https://example.local",
            "https://example.com\nX-Header: value",
        )
        for url in invalid_urls:
            self.assertFalse(is_valid_url(url), url)
        self.assertTrue(is_valid_url("https://example.com/path"))

    def test_personal_forms_csrf_and_ownership(self):
        from miaulink.models import Link

        def post(path, form_path, **data):
            return self.client.post(path, data={**data, "csrf_token": self.csrf(form_path)})

        self.assertEqual(post('/register', '/register', username='alice', password='test-password-123').status_code, 302)
        self.assertEqual(post('/links/new', '/links/new', url='https://example.com').status_code, 302)
        with self.app.app_context():
            link = db.session.scalar(db.select(Link))
            link_id, code = link.id, link.short_code
        dashboard = self.client.get('/dashboard').get_data(as_text=True)
        form = re.search(r'<form[^>]*action="/links/\d+/deactivate".*?</form>', dashboard, re.S).group(0)
        self.assertIn('name="csrf_token"', form)
        self.assertIn('data-copy-url=', dashboard)
        self.assertEqual(self.client.post(f'/links/{link_id}/deactivate').status_code, 400)
        self.assertEqual(post(f'/links/{link_id}/deactivate', '/dashboard').status_code, 302)
        self.assertEqual(self.client.get(f'/{code}').status_code, 410)
        self.assertEqual(post(f'/links/{link_id}/reactivate', '/dashboard').status_code, 302)
        self.assertEqual(self.client.post(f'/{code}/go').status_code, 400)
        self.assertEqual(post(f'/{code}/go', f'/{code}').status_code, 302)
        # GET falls through to the generic code route; it must not log out.
        self.assertEqual(self.client.get('/logout').status_code, 404)
        self.assertEqual(self.client.get('/dashboard').status_code, 200)
        self.assertEqual(post('/logout', '/dashboard').status_code, 302)
        self.assertEqual(self.client.get('/dashboard').status_code, 403)
        self.assertEqual(post('/login', '/login', username='alice', password='wrong').status_code, 200)
        self.assertEqual(post('/login', '/login', username='alice', password='test-password-123').status_code, 302)
        post('/logout', '/dashboard')
        post('/register', '/register', username='bruna', password='test-password-123')
        for suffix in ['qr', 'stats']:
            self.assertEqual(self.client.get(f'/links/{link_id}/{suffix}').status_code, 404)
        for suffix in ['deactivate', 'reactivate']:
            self.assertEqual(post(f'/links/{link_id}/{suffix}', '/dashboard').status_code, 404)
        self.assertEqual(self.client.get('/stats').status_code, 403)

    def test_home_qr_is_scoped_to_existing_short_code(self):
        from miaulink.models import Link
        response = self.client.post('/', data={'url': 'https://example.com', 'csrf_token': self.csrf()})
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            code = db.session.scalar(db.select(Link.short_code))
        self.assertIn('/qr?code=', response.get_data(as_text=True))
        self.assertEqual(self.client.get('/qr', query_string={'code': code}).mimetype, 'image/png')
        self.assertEqual(self.client.get('/qr?code=missing').status_code, 404)
        self.assertEqual(self.client.get('/qr?url=http://127.0.0.1/admin').status_code, 400)

    def test_revoked_admin_and_missing_user_sessions_are_denied(self):
        with self.app.app_context():
            admin = db.session.scalar(db.select(AdminUser))
            admin_id = admin.id
            admin.is_active = False
            db.session.commit()
        with self.client.session_transaction() as state:
            state['admin_id'] = admin_id
            state['user_id'] = 999999
        self.assertEqual(self.client.get('/stats').status_code, 403)
        self.assertEqual(self.client.get('/dashboard').status_code, 403)

    def test_login_rate_limit_and_blocked_destinations(self):
        from miaulink.models import Link
        token = self.csrf('/login')
        responses = [self.client.post('/login', data={'username': 'missing', 'password': 'wrong', 'csrf_token': token}) for _ in range(6)]
        self.assertEqual(responses[-1].status_code, 429)
        with self.app.app_context():
            db.session.add(Link(short_code='unsafe', original_url='http://127.0.0.1/private'))
            db.session.commit()
        token = self.csrf()
        self.assertEqual(self.client.get('/unsafe').status_code, 403)
        self.assertEqual(self.client.post('/unsafe/go', data={'csrf_token': token}).status_code, 403)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(Link.click_count)), 0)

    def test_csrf_is_required_for_post_forms(self):
        without_token = self.client.post("/", data={"url": "https://example.com"})
        self.assertEqual(without_token.status_code, 400)
        token = self.csrf()
        with_token = self.client.post(
            "/", data={"url": "https://example.com", "csrf_token": token}
        )
        self.assertEqual(with_token.status_code, 200)

    def test_admin_login_logout_and_stats_authorization(self):
        self.assertEqual(self.client.get("/stats").status_code, 403)
        token = self.csrf("/admin/login")
        invalid = self.client.post(
            "/admin/login",
            data={"username": "admin", "password": "errada", "csrf_token": token},
        )
        self.assertEqual(invalid.status_code, 200)
        self.assertIn("inválidos", invalid.get_data(as_text=True))

        token = self.csrf("/admin/login")
        valid = self.client.post(
            "/admin/login",
            data={"username": "admin", "password": "senha-segura-123", "csrf_token": token},
        )
        self.assertEqual(valid.status_code, 302)
        self.assertEqual(self.client.get("/stats").status_code, 200)

        token = self.csrf("/stats")
        with self.client.session_transaction() as session_state:
            self.assertIn("csrf_token", session_state)
        logout = self.client.post("/admin/logout", data={"csrf_token": token})
        self.assertEqual(logout.status_code, 302, logout.get_data(as_text=True))
        self.assertEqual(self.client.get("/stats").status_code, 403)

    def test_password_is_stored_as_hash_and_templates_escape(self):
        with self.app.app_context():
            admin = db.session.scalar(db.select(AdminUser).where(AdminUser.username == "admin"))
        self.assertNotEqual(admin.password_hash, "senha-segura-123")
        self.assertNotIn("senha-segura-123", admin.password_hash)

        token = self.csrf()
        response = self.client.post(
            "/",
            data={"url": "https://example.com/<script>alert(1)</script>", "csrf_token": token},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("<script>alert(1)</script>", response.get_data(as_text=True))

    def test_qr_validation_and_rate_limit(self):
        self.assertEqual(self.client.get("/qr?url=ftp://example.com").status_code, 400)
        self.assertEqual(self.client.get("/qr?url=https://example.com").status_code, 200)
        responses = [
            self.client.get("/qr?url=https://example.com")
            for _ in range(30)
        ]
        self.assertIn(429, [response.status_code for response in responses])


if __name__ == "__main__":
    unittest.main()
