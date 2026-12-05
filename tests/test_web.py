"""Eski Safari uyumluluğu ve güvenlik için arayüz dosyalarının denetimi."""
import json
import re

import pytest

from tapnest.server import WEB

PANEL = WEB / "panel"


def read(path):
    return path.read_text(encoding="utf-8")


def test_js_runs_on_ios12():
    js = read(PANEL / "panel.js")
    assert not re.search(r"\?\.[A-Za-z_\[(]", js)
    for banned in ("??", "import ", "replaceChildren", "pointerdown", "innerHTML"):
        assert banned not in js, banned


def test_css_runs_on_ios12():
    css = read(PANEL / "panel.css")
    assert "aspect-ratio" not in css and "inset:" not in css
    assert "display: grid" in css
    for block in re.findall(r"\{[^{}]*\}", css):
        if "display: flex" in block:
            assert "gap" not in block, block


def test_page_has_home_screen_meta():
    html = read(PANEL / "index.html")
    for needed in ("apple-mobile-web-app-capable", "viewport-fit=cover",
                   "manifest.webmanifest", "apple-touch-icon"):
        assert needed in html
    assert json.loads(read(PANEL / "manifest.webmanifest"))["display"] == "standalone"
    assert (PANEL / "icon.png").read_bytes().startswith(b"\x89PNG")


def test_no_external_urls():
    for path in WEB.rglob("*"):
        if path.suffix in (".html", ".css", ".js", ".webmanifest"):
            assert not re.search(r"""(src|href|url\()=?\s*["']?https?://""", read(path)), path


async def test_files_are_served(client):
    for url in ("/", "/static/panel/panel.js", "/static/panel/panel.css", "/static/panel/icon.png"):
        assert (await client.get(url)).status == 200, url


def test_editor_references_all_endpoints():
    text = read(WEB / "editor" / "index.html") + read(WEB / "editor" / "editor.js")
    for needed in ("/editor/api/state", "/editor/api/layout", "/editor/api/code",
                   "/editor/api/devices", "/editor/api/qr.svg"):
        assert needed in text, needed


def test_editor_no_inner_html():
    assert "innerHTML" not in read(WEB / "editor" / "editor.js")
