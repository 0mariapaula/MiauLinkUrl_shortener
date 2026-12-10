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
    url_for,
)

from ..extensions import limiter
from ..utils.network import points_to_private_network
from ..utils.validation import is_valid_url


web_bp = Blueprint("web", __name__)


def get_url_service():
    return current_app.extensions["url_service"]


@web_bp.route("/", methods=["GET", "POST"])
@limiter.limit("10/minute")
def index():
    short_url = None
    error = None
    if request.method == "POST":
        url = request.form.get("url", "").strip()
        if not is_valid_url(url):
            error = "Por favor, insira uma URL válida começando com http:// ou https://"
        else:
            code = get_url_service().shorten(url)
            short_url = url_for("web.redirecionar", codigo=code, _external=True)

    return render_template(
        "index.html",
        short_url=short_url,
        historico=get_url_service().history(),
        erro=error,
    )


@web_bp.route("/qr")
def qr_code():
    url = request.args.get("url")
    if not url:
        return "", 404
    image = qrcode.make(url)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return send_file(buffer, mimetype="image/png")


@web_bp.route("/<codigo>")
def redirecionar(codigo):
    url = get_url_service().get_url(codigo)
    if not url:
        return render_template("not_found.html"), 404
    if points_to_private_network(url):
        return render_template("blocked.html"), 403

    return render_template(
        "preview.html",
        codigo=codigo,
        titulo=get_url_service().fetch_title(url),
        url_destino=url,
    )


@web_bp.route("/<codigo>/go", methods=["POST"])
def go_redirect(codigo):
    url = get_url_service().register_access(codigo)
    if not url:
        return "<h2>Código não encontrado!</h2>", 404
    return redirect(url)


@web_bp.route("/stats")
def stats():
    return render_template("stats.html", links=get_url_service().all_urls())


@web_bp.route("/google6af16fcaec3b096b.html")
def google_verify():
    return send_from_directory(current_app.config["STATIC_FOLDER"], "google6af16fcaec3b096b.html")


@web_bp.route("/sitemap.xml")
def sitemap():
    return send_from_directory(current_app.config["STATIC_FOLDER"], "sitemap.xml")


@web_bp.route("/robots.txt")
def robots():
    return send_from_directory(current_app.config["PUBLIC_FOLDER"], "robots.txt")
