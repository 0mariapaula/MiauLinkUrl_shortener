import io
import math
from datetime import datetime, timezone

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
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db, limiter
from ..forms import LinkForm, LoginForm, LogoutForm, RegisterForm, UrlForm
from ..models import AdminUser, DailyStat, User
from ..utils.auth import admin_required, current_user_id, user_required
from ..utils.validation import get_hostname, is_valid_url

web_bp = Blueprint("web", __name__)


def get_url_service():
    return current_app.extensions["url_service"]


def _is_expired(link):
    if link.expires_at is None:
        return False
    expiration = link.expires_at
    if expiration.tzinfo is None:
        expiration = expiration.replace(tzinfo=timezone.utc)
    return expiration <= datetime.now(timezone.utc)


def _parse_expiration(value):
    if not value:
        return None
    try:
        expiration = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Data de expiração inválida.") from error
    if expiration.tzinfo is None:
        expiration = expiration.replace(tzinfo=timezone.utc)
    expiration = expiration.astimezone(timezone.utc)
    if expiration <= datetime.now(timezone.utc):
        raise ValueError("A data de expiração deve estar no futuro.")
    return expiration


def _short_url(code):
    return current_app.config["BASE_URL"] + url_for("web.redirecionar", codigo=code)


def _render_unavailable(link):
    reason = "expirado" if _is_expired(link) else "desativado"
    return render_template("unavailable.html", reason=reason), 410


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
            code = get_url_service().shorten(url, owner_id=None)
            short_url = _short_url(code)
    elif request.method == "POST":
        error = "Por favor, envie um formulário válido."
    return render_template("index.html", form=form, short_url=short_url, erro=error)


@web_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("5/minute", methods=["POST"])
def register():
    form = RegisterForm()
    error = None
    if form.validate_on_submit():
        username = form.username.data.strip().lower()
        if db.session.scalar(db.select(User).where(User.username == username)):
            error = "Esse nome de usuário já está em uso."
        else:
            db.session.add(
                User(username=username, password_hash=generate_password_hash(form.password.data))
            )
            db.session.commit()
            session.clear()
            user = db.session.scalar(db.select(User).where(User.username == username))
            session["user_id"] = user.id
            return redirect(url_for("web.dashboard"))
    elif request.method == "POST":
        error = "Verifique os dados informados."
    return render_template("register.html", form=form, erro=error)


@web_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5/minute", methods=["POST"])
def user_login():
    if current_user_id():
        return redirect(url_for("web.dashboard"))
    form = LoginForm()
    error = None
    if form.validate_on_submit():
        user = db.session.scalar(
            db.select(User).where(User.username == form.username.data.strip().lower())
        )
        if not user or not check_password_hash(user.password_hash, form.password.data):
            error = "Usuário ou senha inválidos."
        else:
            session.clear()
            session["user_id"] = user.id
            return redirect(url_for("web.dashboard"))
    elif request.method == "POST":
        error = "Por favor, envie um formulário válido."
    return render_template("login.html", form=form, erro=error, admin=False)


@web_bp.route("/logout", methods=["POST"])
@user_required
def user_logout():
    session.clear()
    return redirect(url_for("web.user_login"))


@web_bp.route("/dashboard")
@user_required
def dashboard():
    page = max(1, request.args.get("page", 1, type=int))
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "")
    links, total = current_app.extensions["url_repository"].list_for_owner(
        current_user_id(), search, status, page, current_app.config["LINKS_PER_PAGE"]
    )
    total_pages = max(1, math.ceil(total / current_app.config["LINKS_PER_PAGE"]))
    return render_template(
        "dashboard.html",
        links=links,
        search=search,
        status=status,
        page=page,
        total_pages=total_pages,
        expired_ids={link.id for link in links if _is_expired(link)},
        logout_form=LogoutForm(),
    )


@web_bp.route("/links/new", methods=["GET", "POST"])
@user_required
def create_link():
    form = LinkForm()
    error = None
    if form.validate_on_submit():
        try:
            expiration = _parse_expiration((form.expires_at.data or "").strip())
            get_url_service().shorten(
                form.url.data.strip(),
                owner_id=current_user_id(),
                custom_code=(form.custom_code.data or "").strip() or None,
                expires_at=expiration,
            )
        except (ValueError, RuntimeError) as creation_error:
            error = str(creation_error)
        else:
            return redirect(url_for("web.dashboard"))
    elif request.method == "POST":
        error = "Verifique os dados informados."
    return render_template("link_form.html", form=form, erro=error)


@web_bp.route("/links/<int:link_id>/deactivate", methods=["POST"])
@user_required
def deactivate_link(link_id):
    link = current_app.extensions["url_repository"].find_owned(link_id, current_user_id())
    if link is None:
        return "Link não encontrado.", 404
    link.is_active = False
    db.session.commit()
    return redirect(url_for("web.dashboard"))


@web_bp.route("/links/<int:link_id>/reactivate", methods=["POST"])
@user_required
def reactivate_link(link_id):
    link = current_app.extensions["url_repository"].find_owned(link_id, current_user_id())
    if link is None:
        return "Link não encontrado.", 404
    if _is_expired(link):
        return render_template("unavailable.html", reason="expirado"), 410
    link.is_active = True
    db.session.commit()
    return redirect(url_for("web.dashboard"))


@web_bp.route("/links/<int:link_id>/qr")
@user_required
def owned_qr_code(link_id):
    link = current_app.extensions["url_repository"].find_owned(link_id, current_user_id())
    if link is None:
        return "Link não encontrado.", 404
    image = qrcode.make(_short_url(link.short_code))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return send_file(buffer, mimetype="image/png", as_attachment=True, download_name="miaulink-qr.png")


@web_bp.route("/links/<int:link_id>/stats")
@user_required
def link_stats(link_id):
    repository = current_app.extensions["url_repository"]
    link = repository.find_owned(link_id, current_user_id())
    if link is None:
        return "Link não encontrado.", 404
    daily = db.session.scalars(
        db.select(DailyStat)
        .where(DailyStat.link_id == link.id)
        .order_by(DailyStat.stat_date)
    ).all()
    return render_template("link_stats.html", link=link, daily=daily)


@web_bp.route("/my-stats")
@user_required
def user_stats():
    links, daily = current_app.extensions["url_repository"].stats_for_owner(current_user_id())
    active = [link for link in links if link.is_active and not _is_expired(link)]
    expired = [link for link in links if _is_expired(link)]
    disabled = [link for link in links if not link.is_active]
    top_links = sorted(links, key=lambda link: link.click_count, reverse=True)[:5]
    return render_template(
        "user_stats.html",
        link_count=len(links),
        active_count=len(active),
        expired_count=len(expired),
        disabled_count=len(disabled),
        total_clicks=sum(link.click_count for link in links),
        top_links=top_links,
        daily=daily,
    )


@web_bp.route("/stats")
@admin_required
def stats():
    return render_template("stats.html", links=get_url_service().all_urls(), logout_form=LogoutForm())


@web_bp.route("/qr")
@limiter.limit("30/minute")
def qr_code():
    code = request.args.get("code")
    if code is not None:
        if get_url_service().get_link(code) is None:
            return "Link não encontrado.", 404
        url = _short_url(code)
    else:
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
    link = get_url_service().get_link(codigo)
    if link is None:
        return render_template("not_found.html"), 404
    if not link.is_active or _is_expired(link):
        return _render_unavailable(link)
    if not is_valid_url(link.original_url):
        return render_template("blocked.html"), 403
    return render_template(
        "preview.html",
        codigo=codigo,
        dominio=get_hostname(link.original_url),
        url_destino=link.original_url,
    )


@web_bp.route("/<codigo>/go", methods=["POST"])
def go_redirect(codigo):
    link = get_url_service().get_link(codigo)
    if link is None:
        return render_template("not_found.html"), 404
    if not link.is_active or _is_expired(link):
        return _render_unavailable(link)
    if not is_valid_url(link.original_url):
        return render_template("blocked.html"), 403
    url = get_url_service().register_access(codigo)
    if not url:
        return _render_unavailable(link)
    return redirect(url)


@web_bp.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("5/minute", methods=["POST"])
def admin_login():
    if session.get("admin_id"):
        return redirect(url_for("web.stats"))
    form = LoginForm()
    error = None
    if form.validate_on_submit():
        admin = db.session.scalar(
            db.select(AdminUser).where(AdminUser.username == form.username.data.strip())
        )
        if not admin or not admin.is_active or not check_password_hash(admin.password_hash, form.password.data):
            error = "Usuário ou senha inválidos."
        else:
            session.clear()
            session["admin_id"] = admin.id
            return redirect(url_for("web.stats"))
    elif request.method == "POST":
        error = "Por favor, envie um formulário válido."
    return render_template("login.html", form=form, erro=error, admin=True)


@web_bp.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return redirect(url_for("web.admin_login"))


@web_bp.route("/google6af16fcaec3b096b.html")
def google_verify():
    return send_from_directory(current_app.config["STATIC_FOLDER"], "google6af16fcaec3b096b.html")


@web_bp.route("/sitemap.xml")
def sitemap():
    return send_from_directory(current_app.config["STATIC_FOLDER"], "sitemap.xml")


@web_bp.route("/robots.txt")
def robots():
    return send_from_directory(current_app.config["PUBLIC_FOLDER"], "robots.txt")
