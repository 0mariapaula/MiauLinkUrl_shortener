"""Compatibility CLI that uses the same SQL persistence as the Flask app."""

from miaulink import create_app
from miaulink.extensions import db
from miaulink.models import Link
from miaulink.services.url_service import UrlService


def _application():
    application = create_app()
    return application, application.extensions["url_service"]


def gerar_codigo(tamanho=6):
    return UrlService.generate_code(tamanho)


def carregar_urls():
    application, service = _application()
    with application.app_context():
        return {
            link.short_code: {"url": link.original_url, "acessos": link.click_count}
            for link in service.all_urls()
        }


def salvar_urls(urls):
    application, _ = _application()
    with application.app_context():
        for code, info in urls.items():
            link = db.session.scalar(db.select(Link).where(Link.short_code == code))
            if link is None:
                db.session.add(
                    Link(
                        short_code=code,
                        original_url=info["url"],
                        click_count=info.get("acessos", 0),
                    )
                )
            else:
                link.original_url = info["url"]
                link.click_count = info.get("acessos", 0)
        db.session.commit()


def encurtar_url(url):
    application, service = _application()
    with application.app_context():
        return service.shorten(url)


def recuperar_url(codigo):
    application, service = _application()
    with application.app_context():
        return service.get_url(codigo) or "Código não encontrado!"


if __name__ == "__main__":
    print("===== ENCURTADOR DE URL =====")
    escolha = input("Digite '1' para encurtar ou '2' para recuperar URL: ")

    if escolha == "1":
        url_longa = input("Digite a URL: ")
        codigo = encurtar_url(url_longa)
        print(f"URL encurtada: http://meusite.com/{codigo}")
    elif escolha == "2":
        codigo_input = input("Digite o código para recuperar a URL: ")
        print(f"URL original: {recuperar_url(codigo_input)}")
    else:
        print("Opção inválida!!")
