import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import app as app_module


class UrlShortenerTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.urls_file = Path(self.temp_dir.name) / "urls.json"
        self.urls_file.write_text("{}", encoding="utf-8")
        self.urls_file_patch = patch.object(app_module, "URLS_FILE", str(self.urls_file))
        self.urls_file_patch.start()
        self.addCleanup(self.urls_file_patch.stop)
        self.client = app_module.app.test_client()
        self.client.application.testing = True

    def test_homepage_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"MiauLink", response.data)

    @patch("app.requests.get")
    def test_url_shorten_preview_and_redirect(self, requests_get):
        requests_get.return_value.text = "<html><title>Exemplo</title></html>"

        response = self.client.post("/", data={"url": "https://www.exemplo.com"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"URL encurtada", response.data)

        match = re.search(rb":5000/([a-zA-Z0-9]{6})", response.data)
        self.assertIsNotNone(match)
        code = match.group(1).decode()

        preview_response = self.client.get(f"/{code}")
        self.assertEqual(preview_response.status_code, 200)
        self.assertIn(b"Exemplo", preview_response.data)
        requests_get.assert_called_once_with("https://www.exemplo.com", timeout=2)

        redirect_response = self.client.post(f"/{code}/go", follow_redirects=False)
        self.assertEqual(redirect_response.status_code, 302)
        self.assertIn("https://www.exemplo.com", redirect_response.headers["Location"])

    def test_invalid_url_is_rejected_without_persisting(self):
        response = self.client.post("/", data={"url": "not-a-url"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"URL", response.data)
        self.assertEqual(self.urls_file.read_text(encoding="utf-8"), "{}")


if __name__ == "__main__":
    unittest.main()
