from pathlib import Path
import secrets

import click
from flask import Flask, render_template
from werkzeug.security import generate_password_hash

from .config import Config
from .extensions import csrf, db, limiter, migrate
from .models import AdminUser, Link
from .repositories.sql_repository import SqlLinkRepository
from .services.url_service import UrlService
from .utils.validation import is_valid_url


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
    if not app.config.get("SECRET_KEY"):
        if app.config.get("TESTING"):
            app.config["SECRET_KEY"] = secrets.token_hex(32)
        else:
            raise RuntimeError("SECRET_KEY deve ser configurada por variável de ambiente.")
    if not is_valid_url(app.config["BASE_URL"], allow_private=True):
        raise RuntimeError("BASE_URL deve ser uma URL HTTP ou HTTPS válida.")

    database_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if database_uri.startswith("sqlite:///"):
        database_path = Path(database_uri.removeprefix("sqlite:///"))
        database_path.parent.mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)
    csrf.init_app(app)

    repository = SqlLinkRepository()
    app.extensions["url_repository"] = repository
    app.extensions["url_service"] = UrlService(repository)

    from .routes.web import web_bp

    app.register_blueprint(web_bp)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'",
        )
        return response

    @app.cli.command("admin-create")
    @click.option("--username", prompt="Usuário administrativo")
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def admin_create(username, password):
        """Cria a conta administrativa local sem exibir a senha."""
        username = username.strip()
        if not 3 <= len(username) <= 128 or not username.isidentifier():
            raise click.ClickException("O usuário deve ter 3-128 caracteres alfanuméricos ou underscore.")
        if len(password) < 12:
            raise click.ClickException("A senha deve ter pelo menos 12 caracteres.")
        if db.session.scalar(db.select(AdminUser).where(AdminUser.username == username)):
            raise click.ClickException("Esse usuário já existe.")
        db.session.add(
            AdminUser(username=username, password_hash=generate_password_hash(password))
        )
        db.session.commit()
        click.echo("Conta administrativa criada.")

    @app.errorhandler(400)
    def bad_request(_error):
        return "Requisição inválida.", 400

    @app.errorhandler(403)
    def forbidden(_error):
        return "Acesso não autorizado.", 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("not_found.html"), 404

    @app.errorhandler(429)
    def too_many_requests(_error):
        return "Muitas tentativas. Aguarde e tente novamente.", 429

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return "Erro interno. Tente novamente mais tarde.", 500

    return app
