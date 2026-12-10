import io

import qrcode
from flask import (
    Blueprint,
    current_app,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from ..extensions import db, limiter
from ..forms import LoginForm, LogoutForm, UrlForm
from ..models import AdminUser
from ..utils.auth import admin_required
from ..utils.validation import get_hostname, is_valid_url


web_bp = Blueprint("web", __name__)


def get_url_service():
    return current_app.extensions["url_service"]


@web_bp.route("/", methods=["GET", "POST"])
@limiter.limit("10/minute", methods=["POST"])
def index():
    short_url = None
    error = None
    form = UrlForm()
    if form.validate_on_submit():
        url = form.url.data.strip()
        if not is_valid_url(url):
            error = "Por favor, insira uma URL HTTP ou HTTPS válida."
        else:
            code = get_url_service().shorten(url)
            short_url = current_app.config["BASE_URL"] + url_for(
                "web.redirecionar", codigo=code
            )
    elif request.method == "POST":
        error = "Por favor, envie um formulário válido."

    return render_template("index.html", form=form, short_url=short_url, erro=error)


@web_bp.route("/qr")
@limiter.limit("30/minute")
def qr_code():
    url = request.args.get("url", "")
    if not is_valid_url(url):
        return "QR Code inválido.", 400
    image = qrcode.make(url)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return send_file(buffer, mimetype="image/png", max_age=300)


@web_bp.route("/<codigo>")
def redirecionar(codigo):
    url = get_url_service().get_url(codigo)
    if not url:
        return render_template("not_found.html"), 404
    if not is_valid_url(url):
        return render_template("blocked.html"), 403

    return render_template(
        "preview.html",
        codigo=codigo,
        dominio=get_hostname(url),
        url_destino=url,
    )


@web_bp.route("/<codigo>/go", methods=["POST"])
def go_redirect(codigo):
    url = get_url_service().get_url(codigo)
    if not url:
        return render_template("not_found.html"), 404
    if not is_valid_url(url):
        return render_template("blocked.html"), 403
    get_url_service().register_access(codigo)
    return redirect(url)


@web_bp.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("5/minute", methods=["POST"])
def admin_login():
    if session.get("admin_id"):
        return redirect(url_for("web.stats"))
    form = LoginForm()
    error = None
    if form.validate_on_submit():
        db_user = db.session.scalar(
            db.select(AdminUser).where(AdminUser.username == form.username.data.strip())
        )
        if not db_user or not db_user.is_active or not check_password_hash(
            db_user.password_hash, form.password.data
        ):
            error = "Usuário ou senha inválidos."
        else:
            session.clear()
            session["admin_id"] = db_user.id
            return redirect(url_for("web.stats"))
    elif request.method == "POST":
        error = "Por favor, envie um formulário válido."
    return render_template("login.html", form=form, erro=error)


@web_bp.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect(url_for("web.admin_login"))


@web_bp.route("/stats")
@admin_required
def stats():
    return render_template("stats.html", links=get_url_service().all_urls(), logout_form=LogoutForm())


@web_bp.route("/google6af16fcaec3b096b.html")
def google_verify():
    return send_from_directory(current_app.config["STATIC_FOLDER"], "google6af16fcaec3b096b.html")


@web_bp.route("/sitemap.xml")
def sitemap():
    return send_from_directory(current_app.config["STATIC_FOLDER"], "sitemap.xml")


@web_bp.route("/robots.txt")
def robots():
    return send_from_directory(current_app.config["PUBLIC_FOLDER"], "robots.txt")
