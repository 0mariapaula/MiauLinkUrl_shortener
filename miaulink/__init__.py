from pathlib import Path

from flask import Flask

from .config import Config
from .extensions import db, limiter, migrate
from .models import Link
from .repositories.sql_repository import SqlLinkRepository
from .services.url_service import UrlService


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder=str(Config.STATIC_FOLDER),
        static_url_path="/static",
    )
    app.config.from_object(Config)
    if config:
        app.config.update(config)

    database_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if database_uri.startswith("sqlite:///"):
        database_path = Path(database_uri.removeprefix("sqlite:///"))
        database_path.parent.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    repository = SqlLinkRepository()
    app.extensions["url_repository"] = repository
    app.extensions["url_service"] = UrlService(repository)

    from .routes.web import web_bp

    app.register_blueprint(web_bp)
    return app
