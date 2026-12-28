import http.server
import threading
import unittest
from scripts.probe_http import health

class Fixture(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            code, content = 200, b'{"status":"ok"}'
        elif self.path == "/wrong":
            code, content = 200, b'{"status":"unhealthy"}'
        elif self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "https://example.com/")
            self.end_headers()
            return
        else:
            code, content = 401, b'{"error":"unauthorized"}'
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *_):
        pass

class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fixture)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_health(self):
        self.assertTrue(health(self.base + "/health"))

    def test_auth_failure(self):
        self.assertFalse(health(self.base + "/protected"))

    def test_wrong_payload(self):
        self.assertFalse(health(self.base + "/wrong"))

    def test_external_redirect_blocked(self):
        self.assertFalse(health(self.base + "/redirect"))

    def test_external_url_rejected(self):
        with self.assertRaises(ValueError):
            health("https://example.com/health")
