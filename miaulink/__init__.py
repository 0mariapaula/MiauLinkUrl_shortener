from flask import Flask

from .config import Config
from .extensions import limiter
from .repositories.json_repository import JsonUrlRepository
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

    limiter.init_app(app)

    repository = JsonUrlRepository(app.config["URLS_FILE"])
    app.extensions["url_repository"] = repository
    app.extensions["url_service"] = UrlService(repository)

    from .routes.web import web_bp

    app.register_blueprint(web_bp)
    return app
