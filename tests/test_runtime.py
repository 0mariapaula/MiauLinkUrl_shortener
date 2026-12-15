"""Exercise the installed WSGI server over loopback with an isolated database."""

import http.cookiejar
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from flask_migrate import upgrade

from miaulink import create_app
from miaulink.extensions import db


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RuntimeTests(unittest.TestCase):
    def test_waitress_public_and_personal_flows_over_loopback(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            uri = 'sqlite:///' + (Path(directory) / 'runtime.sqlite3').as_posix()
            app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': uri})
            with app.app_context():
                upgrade(directory=str(root / 'migrations'))
                db.session.remove()
                db.engine.dispose()
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            base = f'http://127.0.0.1:{port}'
            env = {**os.environ, 'DATABASE_URL': uri, 'SECRET_KEY': secrets.token_hex(32),
                   'BASE_URL': base, 'SESSION_COOKIE_SECURE': '0', 'RATELIMIT_STORAGE_URI': 'memory://'}
            server = subprocess.Popen(
                [sys.executable, '-m', 'waitress', '--host=127.0.0.1', f'--port={port}', 'app:app'],
                cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({}),
                    urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), NoRedirect(),
                )

                def request(path, data=None):
                    body = None if data is None else urllib.parse.urlencode(data).encode()
                    try:
                        response = opener.open(base + path, body, timeout=3)
                    except urllib.error.HTTPError as error:
                        response = error
                    with response:
                        return response.status, response.headers, response.read()

                deadline = time.monotonic() + 15
                while True:
                    try:
                        self.assertEqual(request('/')[0], 200)
                        break
                    except urllib.error.URLError:
                        if server.poll() is not None or time.monotonic() >= deadline:
                            self.fail('Local Waitress server failed to start')
                        time.sleep(0.05)

                def token(path):
                    return re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', request(path)[2]).group(1).decode()

                for path in ['/static/style.css', '/static/gatoprinci.png', '/static/copy.js', '/robots.txt', '/sitemap.xml']:
                    self.assertEqual(request(path)[0], 200, path)
                self.assertEqual(request('/stats')[0], 403)
                self.assertEqual(request('/', {'url': 'https://example.com'})[0], 400)
                status, _, html = request('/', {'url': 'https://example.com', 'csrf_token': token('/')})
                self.assertEqual(status, 200)
                qr = re.search(rb'src="(/qr\?code=[^"]+)"', html).group(1).decode()
                self.assertEqual(request(qr)[1]['Content-Type'], 'image/png')
                code = urllib.parse.parse_qs(urllib.parse.urlsplit(qr).query)['code'][0]
                status, headers, _ = request(f'/{code}/go', {'csrf_token': token(f'/{code}')})
                self.assertEqual((status, headers['Location']), (302, 'https://example.com'))
                self.assertEqual(request('/register', {'username': 'runtime_user', 'password': 'synthetic-password-123', 'csrf_token': token('/register')})[0], 302)
                self.assertEqual(request('/links/new', {'url': 'https://example.com/personal', 'custom_code': 'runtime-link', 'csrf_token': token('/links/new')})[0], 302)
                html = request('/dashboard')[2]
                self.assertIn(b'data-copy-url=', html)
                action = re.search(rb'action="(/links/\d+/deactivate)"', html).group(1).decode()
                self.assertEqual(request(action, {'csrf_token': token('/dashboard')})[0], 302)
                self.assertEqual(request('/runtime-link')[0], 410)
                self.assertEqual(request('/my-stats')[0], 200)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
