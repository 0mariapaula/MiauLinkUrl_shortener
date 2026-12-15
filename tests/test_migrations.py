import tempfile
import unittest
from pathlib import Path

from flask_migrate import upgrade
from sqlalchemy import inspect

from miaulink import create_app
from miaulink.extensions import db


class MigrationTestCase(unittest.TestCase):
    def test_initial_migration_creates_links_table(self):
        with tempfile.TemporaryDirectory() as directory:
            database_uri = f"sqlite:///{Path(directory) / 'migration.sqlite3'}"
            app = create_app(
                {
                    "TESTING": True,
                    "RATELIMIT_ENABLED": False,
                    "SQLALCHEMY_DATABASE_URI": database_uri,
                }
            )
            with app.app_context():
                upgrade(directory=str(Path(__file__).parents[1] / "migrations"))
                self.assertTrue(inspect(db.engine).has_table("links"))
                db.session.remove()
                db.engine.dispose()


if __name__ == "__main__":
    unittest.main()
