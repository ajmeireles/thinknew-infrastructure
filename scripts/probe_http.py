"""Bounded HTTP health probe for explicitly selected loopback test fixtures."""
import json
import urllib.error
import urllib.parse
import urllib.request

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def health(url, timeout=3):
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1"}
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise ValueError("Only explicit HTTP loopback fixtures are allowed")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(url, timeout=timeout) as response:
            if response.status != 200:
                return False
            return json.loads(response.read(4096)) == {"status": "ok"}
    except (OSError, ValueError, urllib.error.URLError):
        return False
