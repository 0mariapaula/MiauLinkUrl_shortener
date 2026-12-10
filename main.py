"""Compatibility CLI for the original MiauLink command-line entry point."""

from miaulink.config import Config
from miaulink.repositories.json_repository import JsonUrlRepository
from miaulink.services.url_service import UrlService


def _service():
    return UrlService(JsonUrlRepository(Config.URLS_FILE))


def gerar_codigo(tamanho=6):
    return UrlService.generate_code(tamanho)


def carregar_urls():
    return _service().repository.load()


def salvar_urls(urls):
    _service().repository.save(urls)


def encurtar_url(url):
    return _service().shorten(url)


def recuperar_url(codigo):
    return _service().get_url(codigo) or "Código não encontrado!"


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
