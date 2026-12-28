"""Böngészős füsttesztek: az oldalak betöltődnek, nincs JavaScript-hiba, a fő gombok működnek.
Kell hozzá: pip install playwright && python -m playwright install chromium"""
import os
import pathlib

import pytest

pw = pytest.importorskip("playwright.sync_api")
SITE = pathlib.Path(__file__).resolve().parents[2] / "site"


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def open_page(browser, rel, **kw):
    ctx = browser.new_context(**kw)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((SITE / rel).as_uri())
    page.wait_for_timeout(500)
    return ctx, page, errors


def test_fooldal(browser):
    ctx, page, errors = open_page(browser, "index.html")
    assert page.locator("a.tile").count() >= 2
    assert not errors
    ctx.close()


@pytest.mark.parametrize("mode", ["telefon", "asztali"])
def test_kartyalabor_betolt_es_fordit(browser, mode):
    kw = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True} if mode == "telefon" else {"viewport": {"width": 1320, "height": 900}}
    ctx, page, errors = open_page(browser, "labor/index.html", **kw)
    page.click("#fl")
    page.wait_for_timeout(200)
    assert page.locator(".rate button").count() == 4
    assert not errors, errors
    ctx.close()


def test_kartyalabor_rajzstilusok(browser):
    ctx, page, errors = open_page(browser, "labor/index.html", viewport={"width": 1320, "height": 900})
    for s in ("s1", "s2", "s3", "s4"):
        page.click(f"#stys .chip[data-k={s}]")
        page.wait_for_timeout(150)
    page.click("#stys .chip[data-k=s4]")
    page.click("#fl")
    page.wait_for_timeout(400)
    ok = page.evaluate("(() => { const i = document.getElementById('pfi'); return !!i && i.complete && i.naturalWidth > 0 })()")
    assert ok, "a 3D-s képkocka nem töltődött be"
    assert not errors, errors
    ctx.close()


@pytest.mark.skipif(not (SITE / "status" / "index.html").exists(), reason="az állapotoldal még nincs legenerálva")
def test_allapotoldal(browser):
    ctx, page, errors = open_page(browser, "status/index.html")
    assert "Tesztek" in page.inner_text("main")
    assert not errors
    ctx.close()
