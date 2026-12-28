"""A deck fő folyamatai böngészőben, telefonos és asztali méretben. Az oldal úgy áll össze, mint a Pagesen: site/ + data/cards.json."""
import datetime as dt
import functools
import http.server
import json
import pathlib
import shutil
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")
ROOT = pathlib.Path(__file__).resolve().parents[2]
SIZES = {
    "telefon": {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True},
    "asztali": {"viewport": {"width": 1320, "height": 900}},
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128        # az átnéző lap egyszerre közel száz képet kér


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    d = tmp_path_factory.mktemp("oldal") / "deck"
    shutil.copytree(ROOT / "site", d)
    (d / "data").mkdir()
    shutil.copy(ROOT / "data" / "cards.json", d / "data" / "cards.json")
    srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(d)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture(params=list(SIZES))
def page(request, browser, url):
    yield from open_deck(browser, url, SIZES[request.param])


def open_deck(browser, url, size, day=(2026, 12, 28), states=None):
    ctx = browser.new_context(timezone_id="Europe/Budapest", **size)
    p = ctx.new_page()
    p.errors = []
    p.on("pageerror", lambda e: p.errors.append(str(e)))
    p.clock.set_fixed_time(dt.datetime(*day, 12, 0))
    if states:
        p.add_init_script(f"localStorage.getItem('anatomia-deck-v1') || localStorage.setItem('anatomia-deck-v1', {json.dumps(json.dumps({'states': states, 'settings': {}}))})")
    p.goto(url)
    p.wait_for_selector("h1:has-text('Ma')")
    yield p
    assert not p.errors, p.errors
    ctx.close()


def saved(p):
    return p.evaluate("JSON.parse(localStorage.getItem('anatomia-deck-v1'))")


def test_uj_kartya_ertekeles_utan_a_sor_frissul(page):
    assert page.inner_text("#nNew") == "20"
    assert "15 nap a vizsgáig" in page.inner_text(".count")
    page.click("#start")
    cid = page.get_attribute(".card", "data-id")
    assert page.locator("#fig").count() == 0, "az eredés-kérdésnél az ábra elárulná a választ"
    page.click("#flip")
    assert page.locator(".rate button").count() == 4
    page.click(".rate .r3")
    assert "Még 19" in page.inner_text("#left")
    st = saved(page)["states"][cid]
    assert st["due"] == "2026-12-29" and st["first"] == "2026-12-28"
    page.reload()
    page.wait_for_selector("#start")
    assert page.inner_text("#nNew") == "19"


def test_ujra_ertekeles_visszahozza(page):
    page.click("#start")
    cid = page.get_attribute(".card", "data-id")
    page.click("#flip")
    page.click(".rate .r1")
    assert "Még 20" in page.inner_text("#left")
    page.click("#quit")
    assert page.inner_text("#nDue") == "1"
    assert saved(page)["states"][cid]["lapses"] == 1


def test_nezet_atkapcsolhato(page):
    before = page.get_attribute("#screen", "class")
    page.click("#mode")
    page.wait_for_timeout(200)
    assert page.get_attribute("#screen", "class") != before
    page.click("#start")
    assert page.locator("#flip").is_visible()


def test_nincs_vizszintes_gorgetes(page):
    for v in ("ma", "bong", "hal"):
        page.click(f"#nav [data-v={v}]")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_bongeszes_szuro_es_3d_abra(page):
    page.click("#nav [data-v=bong]")
    page.select_option("[data-f=joint]", "könyök")
    assert page.inner_text("#nMus") == "3"
    page.click("[data-m=biceps-brachii]")
    page.wait_for_function("(() => { const i = document.querySelector('.pf .cur'); return i && i.complete && i.naturalWidth > 0 })()")
    text = page.inner_text(".card")
    assert "Eredés" in text and "Tapadás" in text and "Funkció" in text and "Ellenőrizendő" in text
    assert "A tankönyv szerint" in text
    assert "BodyParts3D" in page.inner_text("#figsrc")
    assert page.locator(".leg").count() == 1
    page.eval_on_selector(".sl", "e => { e.value = 100; e.dispatchEvent(new Event('input')) }")
    assert page.get_attribute(".pf .cur", "src").endswith("f16.webp")
    assert page.inner_text(".pp") == "Lejátszás"


def test_haladas_atvitele_oda_vissza(browser, url):
    for a in open_deck(browser, url, SIZES["telefon"]):
        a.click("#start")
        cid = a.get_attribute(".card", "data-id")
        a.click("#flip")
        a.click(".rate .r4")
        a.click("#quit")
        a.click("#nav [data-v=hal]")
        a.click("#exp")
        a.wait_for_function("document.querySelector('#code').value.startsWith('AD1.')")
        code, want = a.input_value("#code"), saved(a)["states"]
    for b in open_deck(browser, url, SIZES["asztali"]):
        b.click("#nav [data-v=hal]")
        b.fill("#code", "rossz kód")
        b.click("#imp")
        b.wait_for_selector("#xmsg:has-text('nem haladáskód')")
        b.fill("#code", code)
        b.click("#imp")
        b.wait_for_selector("#xmsg:has-text('1 kártya')")
        assert saved(b)["states"] == want and cid in want


def state(**kw):
    return {"reps": 3, "ease": 2.5, "ivl": 8, "lapses": 0, "due": "2027-01-20", "last": "2027-01-05", "first": "2026-12-28", "hash": None, "t": 1, **kw}


@pytest.mark.parametrize("day,exam", [((2027, 1, 8), False), ((2027, 1, 10), True)])
def test_vizsga_mod_datumhamisitassal(browser, url, day, exam):
    for p in open_deck(browser, url, SIZES["telefon"], day, {"biceps-brachii:origin": state()}):
        assert (p.locator(".exam").count() == 1) == exam
        assert p.inner_text("#nDue") == ("1" if exam else "0")


def test_bokd_meg_es_valtozott_jeloles(browser, url):
    for p in open_deck(browser, url, SIZES["telefon"], states={"biceps-brachii:tap": state(hash="régi", due="2026-12-20", last="2026-12-19")}):
        p.click("#start")
        assert "Változott" in p.inner_text(".top")
        assert "bare.webp" in p.get_attribute(".pf .cur", "src")
        box = p.locator(".pf").bounding_box()
        # a hosszú fej eredése a figure.json szerint: 297,6 / 106,1 a 720-as képen
        p.mouse.click(box["x"] + box["width"] * 297.6 / 720, box["y"] + box["height"] * 106.1 / 720)
        assert "Talált: hosszú fej" in p.inner_text(".res")


def test_billentyuk_asztalon(browser, url):
    for p in open_deck(browser, url, SIZES["asztali"]):
        p.click("#start")
        p.keyboard.press("Space")
        assert p.locator(".rate").count() == 1
        p.keyboard.press("3")
        assert "Még 19" in p.inner_text("#left")


def test_tetel_kartya_antagonistaval(browser, url):
    for p in open_deck(browser, url, SIZES["asztali"]):
        p.click("#nav [data-v=bong]")
        p.click("[data-t='tetel:06']")
        text = p.inner_text(".card")
        assert "Agonista" in text and "Szinergisták" in text and "Antagonisták" in text
        assert p.locator("path.mA").get_attribute("d")


OVERLAP = """() => {
  const b = [...document.querySelectorAll('#fig .lb text, #fig .tx text, #fig .pl')].filter(e => e.getClientRects().length && e.closest('[style*="none"]') === null)
    .map(e => [e.textContent, e.getBoundingClientRect()]);
  const out = [];
  for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) {
    const [p, q] = [b[i][1], b[j][1]];
    if (Math.min(p.right, q.right) - Math.max(p.left, q.left) > 3 && Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > 3) out.push(b[i][0] + ' × ' + b[j][0]);
  }
  return out;
}"""


def test_a_feliratok_a_mozgas_kozben_sem_fedik_egymast(page):
    page.click("#nav [data-v=bong]")
    page.click("[data-m=biceps-brachii]")
    page.wait_for_selector(".sl")
    for v in (0, 25, 50, 75, 100):
        page.eval_on_selector(".sl", f"e => {{ e.value = {v}; e.dispatchEvent(new Event('input')) }}")
        assert page.evaluate(OVERLAP) == [], v


def test_ertekelo_gombok_gorgetes_nelkul_latszanak(browser, url):
    due = {"biceps-brachii:function": state(due="2026-12-20", last="2026-12-19")}
    for size in SIZES.values():
        for p in open_deck(browser, url, size, states=due):
            p.click("#start")
            p.click("#flip")
            box = p.locator(".rate").bounding_box()
            assert box["y"] + box["height"] <= size["viewport"]["height"] + 1


def test_minden_3d_abra_feliratai_elfernek(browser, url):
    """Az átnéző lapon minden izom látszik; a szövegek nem fedik egymást, és nem lógnak ki. Telefonon is."""
    for size in SIZES.values():
        ctx = browser.new_context(**size)
        p = ctx.new_page()
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        # szélesebb betűvel is férjen el (a gépek alapbetűje eltér)
        p.route("**/deck.css", lambda r: r.fulfill(content_type="text/css", body=(ROOT / "site/css/deck.css").read_text() + ".ov text{letter-spacing:.14em}"))
        p.goto(url + "labor/abrak.html")
        p.wait_for_selector("[data-ready]")
        assert p.locator(".row").count() == len(json.loads((ROOT / "site/frames/index.json").read_text()))
        bad = p.evaluate("""() => [...document.querySelectorAll('.row')].flatMap(r => [...r.querySelectorAll('.fg')].flatMap(f => {
          const v = f.querySelector('svg').getBoundingClientRect(), out = [];
          const b = [...f.querySelectorAll('.tx text')].filter(e => e.getClientRects().length).map(e => [e.textContent, e.getBoundingClientRect()]);
          b.forEach(([t, x], i) => {
            if (x.left < v.left - 2 || x.right > v.right + 2 || x.top < v.top - 2 || x.bottom > v.bottom + 2) out.push(r.id + ': kilóg: ' + t);
            b.slice(i + 1).forEach(([u, y]) => { if (Math.min(x.right, y.right) - Math.max(x.left, y.left) > 3 && Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top) > 3) out.push(r.id + ': ' + t + ' × ' + u); });
          });
          return out; }))""")
        assert bad == [] and errors == []
        ctx.close()
