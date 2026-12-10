import ipaddress
from urllib.parse import urlsplit


ALLOWED_SCHEMES = {"http", "https"}
MAX_URL_LENGTH = 2048


def _is_forbidden_hostname(hostname):
    normalized = hostname.rstrip(".").lower()
    if normalized in {"localhost", "localhost.localdomain"} or normalized.endswith(".local"):
        return True
    try:
        address = ipaddress.ip_address(normalized)
    except ValueError:
        return False
    return (
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_multicast
        or address.is_unspecified
    )


def is_valid_url(url, *, allow_private=False):
    if not isinstance(url, str) or not url or len(url) > MAX_URL_LENGTH:
        return False
    if any(ord(character) < 32 or ord(character) == 127 for character in url):
        return False
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return False
    if parsed.scheme.lower() not in ALLOWED_SCHEMES or not hostname:
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    if port is not None and not 1 <= port <= 65535:
        return False
    if not allow_private and _is_forbidden_hostname(hostname):
        return False
    return True


def get_hostname(url):
    try:
        return urlsplit(url).hostname or ""
    except ValueError:
        return ""
