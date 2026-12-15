import secrets
import string
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from ..utils.validation import is_valid_url


class UrlService:
    RESERVED_CODES = {
        "admin", "dashboard", "login", "logout", "register", "links", "qr", "my-stats",
        "robots.txt", "sitemap.xml", "stats", "static", "google6af16fcaec3b096b.html",
    }

    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def generate_code(length=6):
        alphabet = string.ascii_letters + string.digits
        return "".join(secrets.choice(alphabet) for _ in range(length))

    @classmethod
    def validate_custom_code(cls, code):
        return (
            code is None
            or (
                3 <= len(code) <= 32
                and code.isascii()
                and all(character.isalnum() or character in "-_" for character in code)
                and code.lower() not in cls.RESERVED_CODES
            )
        )

    def shorten(self, url, owner_id=None, custom_code=None, expires_at=None):
        if not is_valid_url(url):
            raise ValueError("URL inválida")
        if not self.validate_custom_code(custom_code):
            raise ValueError("Código personalizado inválido")
        if custom_code and self.repository.find_by_code(custom_code):
            raise ValueError("Código personalizado indisponível")

        # Deduplication is scoped to the owner. Legacy anonymous links are also
        # scoped to owner_id=None and are never reused across authenticated users.
        existing = self.repository.find_by_url(url, owner_id=owner_id)
        if self._can_reuse(existing, custom_code, expires_at):
            return existing.short_code

        for _ in range(20):
            code = custom_code or self.generate_code()
            try:
                self.repository.add(code, url, owner_id=owner_id, expires_at=expires_at)
                self.repository.commit()
                return code
            except IntegrityError:
                self.repository.rollback()
                existing = self.repository.find_by_url(url, owner_id=owner_id)
                if self._can_reuse(existing, custom_code, expires_at):
                    return existing.short_code
                if custom_code:
                    raise ValueError("Código personalizado indisponível")
                if self.repository.find_by_code(code):
                    continue
                raise
        raise RuntimeError("Não foi possível gerar um código curto único")

    def get_url(self, code):
        link = self.repository.find_by_code(code)
        return link.original_url if link else None

    def get_link(self, code):
        return self.repository.find_by_code(code)

    def register_access(self, code):
        return self.repository.record_access(code, datetime.now(timezone.utc).date())

    @staticmethod
    def _can_reuse(link, custom_code, expires_at):
        # Do not silently discard a requested expiration or reuse unavailable links.
        return (
            link is not None and custom_code is None and expires_at is None
            and link.is_active and link.expires_at is None
        )

    def history(self, limit=5):
        return self.repository.list_recent(limit)

    def all_urls(self):
        return self.repository.list_all()
