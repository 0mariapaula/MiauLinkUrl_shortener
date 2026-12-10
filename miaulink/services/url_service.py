import random
import string

import requests
from bs4 import BeautifulSoup


class UrlService:
    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def generate_code(length=6):
        alphabet = string.ascii_letters + string.digits
        return "".join(random.choices(alphabet, k=length))

    def shorten(self, url):
        urls = self.repository.load()
        for code, info in urls.items():
            if info["url"] == url:
                return code

        code = self.generate_code()
        while code in urls:
            code = self.generate_code()
        urls[code] = {"url": url, "acessos": 0}
        self.repository.save(urls)
        return code

    def get_url(self, code):
        info = self.repository.load().get(code)
        return info["url"] if info else None

    def register_access(self, code):
        urls = self.repository.load()
        info = urls.get(code)
        if not info:
            return None
        info["acessos"] += 1
        self.repository.save(urls)
        return info["url"]

    def history(self, limit=5):
        return list(self.repository.load().items())[-limit:][::-1]

    def all_urls(self):
        return self.repository.load()

    @staticmethod
    def fetch_title(url):
        try:
            response = requests.get(url, timeout=2)
            soup = BeautifulSoup(response.text, "html.parser")
            if soup.title and soup.title.string:
                return soup.title.string.strip()
        except Exception:
            pass
        return url
