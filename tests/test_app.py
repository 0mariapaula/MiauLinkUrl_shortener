import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from miaulink import create_app


class UrlShortenerTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.urls_file = Path(self.temp_dir.name) / "urls.json"
        self.urls_file.write_text("{}", encoding="utf-8")
        self.app = create_app(
            {
                "TESTING": True,
                "RATELIMIT_ENABLED": False,
                "URLS_FILE": str(self.urls_file),
            }
        )
        self.client = self.app.test_client()

    def read_urls(self):
        return json.loads(self.urls_file.read_text(encoding="utf-8"))

    def test_homepage_loads_with_static_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"MiauLink", response.data)

        asset = self.client.get("/static/style.css")
        self.assertEqual(asset.status_code, 200)
        asset.close()

        mascot = self.client.get("/static/gatoprinci.png")
        self.assertEqual(mascot.status_code, 200)
        mascot.close()

    @patch("miaulink.services.url_service.requests.get")
    def test_shorten_preview_redirect_and_access_count(self, requests_get):
        requests_get.return_value.text = "<html><title>Exemplo</title></html>"
        original_url = "https://www.exemplo.com"

        response = self.client.post("/", data={"url": original_url})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"URL encurtada", response.data)

        urls = self.read_urls()
        self.assertEqual(len(urls), 1)
        code = next(iter(urls))

        repeated = self.client.post("/", data={"url": original_url})
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(len(self.read_urls()), 1)
        self.assertIn(code, repeated.get_data(as_text=True))

        preview = self.client.get(f"/{code}")
        self.assertEqual(preview.status_code, 200)
        self.assertIn("Exemplo", preview.get_data(as_text=True))
        requests_get.assert_called_once_with(original_url, timeout=2)

        qr_code = self.client.get("/qr?url=https://www.exemplo.com")
        self.assertEqual(qr_code.status_code, 200)
        self.assertEqual(qr_code.mimetype, "image/png")

        redirect_response = self.client.post(f"/{code}/go", follow_redirects=False)
        self.assertEqual(redirect_response.status_code, 302)
        self.assertEqual(redirect_response.headers["Location"], original_url)
        self.assertEqual(self.read_urls()[code]["acessos"], 1)

        stats = self.client.get("/stats")
        self.assertEqual(stats.status_code, 200)
        self.assertIn(b"1", stats.data)

    def test_invalid_url_is_rejected_without_persisting(self):
        response = self.client.post("/", data={"url": "not-a-url"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"URL", response.data)
        self.assertEqual(self.read_urls(), {})

    def test_unknown_code_returns_not_found(self):
        response = self.client.get("/missing")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
