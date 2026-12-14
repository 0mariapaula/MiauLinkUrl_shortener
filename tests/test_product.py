import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from miaulink import create_app
from miaulink.extensions import db
from miaulink.models import DailyStat, Link


class ProductEvolutionTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        database_file = Path(self.temp_dir.name) / "product.sqlite3"
        self.app = create_app(
            {
                "TESTING": True,
                "RATELIMIT_ENABLED": False,
                "WTF_CSRF_ENABLED": False,
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database_file.as_posix()}",
                "BASE_URL": "http://127.0.0.1:5000",
            }
        )
        with self.app.app_context():
            db.create_all()
        self.client = self.app.test_client()
        self.addCleanup(self.cleanup_database)

    def cleanup_database(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.session.remove()
            db.engine.dispose()

    def register(self, username):
        response = self.client.post(
            "/register",
            data={"username": username, "password": "senha-segura-123"},
        )
        self.assertEqual(response.status_code, 302)

    def logout(self):
        response = self.client.post("/logout")
        self.assertEqual(response.status_code, 302)

    def links(self):
        with self.app.app_context():
            return db.session.scalars(db.select(Link).order_by(Link.id)).all()

    def test_users_are_isolated_and_can_create_same_url(self):
        original_url = "https://same.example/path"
        self.register("alice")
        first = self.client.post("/links/new", data={"url": original_url, "custom_code": "alice-link"})
        self.assertEqual(first.status_code, 302)
        first_link = self.links()[0]
        self.logout()

        self.register("bruna")
        second = self.client.post("/links/new", data={"url": original_url})
        self.assertEqual(second.status_code, 302)
        links = self.links()
        self.assertEqual(len(links), 2)
        self.assertNotEqual(links[0].short_code, links[1].short_code)
        self.assertNotEqual(links[0].owner_id, links[1].owner_id)
        self.assertEqual(self.client.get(f"/links/{first_link.id}/stats").status_code, 404)

    def test_custom_code_collision_and_reserved_code(self):
        self.register("alice")
        self.assertEqual(
            self.client.post(
                "/links/new", data={"url": "https://one.example", "custom_code": "custom-1"}
            ).status_code,
            302,
        )
        reserved = self.client.post(
            "/links/new", data={"url": "https://two.example", "custom_code": "login"}
        )
        self.assertEqual(reserved.status_code, 200)
        collision = self.client.post(
            "/links/new", data={"url": "https://three.example", "custom_code": "custom-1"}
        )
        self.assertEqual(collision.status_code, 200)
        self.assertEqual(len(self.links()), 1)

    def test_deactivation_reactivation_and_expiration_block_access(self):
        self.register("alice")
        self.client.post("/links/new", data={"url": "https://active.example"})
        link = self.links()[0]
        self.assertEqual(self.client.post(f"/{link.short_code}/go").status_code, 302)
        self.assertEqual(self.client.post(f"/links/{link.id}/deactivate").status_code, 302)
        self.assertEqual(self.client.get(f"/{link.short_code}").status_code, 410)
        self.assertEqual(self.client.post(f"/links/{link.id}/reactivate").status_code, 302)
        self.assertEqual(self.client.get(f"/{link.short_code}").status_code, 200)

        with self.app.app_context():
            expired = Link(
                short_code="expired1",
                original_url="https://expired.example",
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
            )
            db.session.add(expired)
            db.session.commit()
        self.assertEqual(self.client.get("/expired1").status_code, 410)
        self.assertEqual(self.client.post("/expired1/go").status_code, 410)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(Link).where(Link.short_code == "expired1")).click_count, 0)

    def test_daily_statistics_and_owned_qr_code(self):
        self.register("alice")
        self.client.post("/links/new", data={"url": "https://stats.example"})
        link = self.links()[0]
        self.assertEqual(self.client.post(f"/{link.short_code}/go").status_code, 302)
        self.assertEqual(self.client.post(f"/{link.short_code}/go").status_code, 302)
        self.assertEqual(self.client.get(f"/links/{link.id}/qr").status_code, 200)
        self.assertEqual(self.client.get("/my-stats").status_code, 200)
        with self.app.app_context():
            persisted = db.session.scalar(db.select(Link).where(Link.id == link.id))
            stat = db.session.scalar(db.select(DailyStat).where(DailyStat.link_id == link.id))
            self.assertEqual(persisted.click_count, 2)
            self.assertEqual(stat.access_count, 2)

    def test_expiration_form_rejects_invalid_and_past_and_preserves_future(self):
        self.register('alice')
        for value in ['not-a-date', '2000-01-01T00:00']:
            response = self.client.post('/links/new', data={'url': 'https://example.com', 'expires_at': value})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.links(), [])
        future = (datetime.now(timezone.utc) + timedelta(days=2)).replace(second=0, microsecond=0)
        response = self.client.post('/links/new', data={'url': 'https://example.com', 'expires_at': future.replace(tzinfo=None).isoformat()})
        self.assertEqual(response.status_code, 302)
        link = self.links()[0]
        self.assertEqual(link.expires_at.replace(tzinfo=timezone.utc), future)
        self.assertEqual(self.client.get(f'/{link.short_code}').status_code, 200)
        with self.app.app_context():
            persisted = db.session.get(Link, link.id)
            persisted.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.session.commit()
        self.assertEqual(self.client.post(f'/links/{link.id}/reactivate').status_code, 410)


if __name__ == "__main__":
    unittest.main()
