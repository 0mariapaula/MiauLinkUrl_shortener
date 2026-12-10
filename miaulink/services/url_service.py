import secrets
import string

from sqlalchemy.exc import IntegrityError

from ..utils.validation import is_valid_url


class UrlService:
    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def generate_code(length=6):
        alphabet = string.ascii_letters + string.digits
        return "".join(secrets.choice(alphabet) for _ in range(length))

    def shorten(self, url):
        if not is_valid_url(url):
            raise ValueError("URL inválida")
        existing = self.repository.find_by_url(url)
        if existing:
            return existing.short_code

        for _ in range(20):
            code = self.generate_code()
            try:
                self.repository.add(code, url)
                self.repository.commit()
                return code
            except IntegrityError:
                self.repository.rollback()
                existing = self.repository.find_by_url(url)
                if existing:
                    return existing.short_code
                if self.repository.find_by_code(code):
                    continue
                raise
        raise RuntimeError("Não foi possível gerar um código curto único")

    def get_url(self, code):
        link = self.repository.find_by_code(code)
        return link.original_url if link else None

    def register_access(self, code):
        if not self.repository.find_by_code(code):
            return None
        self.repository.increment_click_count(code)
        self.repository.commit()
        return self.get_url(code)

    def history(self, limit=5):
        return self.repository.list_recent(limit)

    def all_urls(self):
        return self.repository.list_all()
