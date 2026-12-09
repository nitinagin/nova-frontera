"""Read-only production smoke check. Run: python tests/check-homepage.py
Requires Python 3 and network access; no third-party packages.
This checks HTTP and markup, not visual rendering.
"""
import base64
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

URL = "https://novafrontera.org/"

class Home(HTMLParser):
    def __init__(self):
        super().__init__()
        self.logo = None
        self.languages = set()
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img" and "brand-original" in a.get("class", "").split():
            self.logo = a
        if tag == "option":
            self.languages.add(a.get("value"))

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "NovaFrontera-Smoke/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}: {url}")
        return response.read(), response.geturl()

def logo_bytes(src, base_url):
    if src.startswith("data:"):
        header, payload = src.split(",", 1)
        assert header.lower() == "data:image/jpeg;base64", "Unexpected embedded logo format"
        return base64.b64decode(payload, validate=True)
    return get(urljoin(base_url, src))[0]

def main():
    raw, final_url = get(URL)
    page = Home()
    page.feed(raw.decode("utf-8"))
    assert page.logo, "Official logo element missing"
    embedded = logo_bytes(page.logo["src"], final_url)
    backup = logo_bytes(page.logo["data-backup"], final_url)
    assert embedded.startswith(b"\xff\xd8"), "Logo is not JPEG"
    assert embedded == backup, "Primary and backup logo differ"
    assert {"en", "zh", "es", "ar", "ja"} <= page.languages, "Language missing"
    print("PASS: HTTPS, logo bytes, fallback and five language options")
    print("Visual rendering and language interaction still require browser tests.")

if __name__ == "__main__":
    main()
