# Anatómia deck – útmutató Claude Code-nak

Tanulókártya-pakli Csaba IWI Fitness Instruktor vizsgájához (gyakorlati vizsga: 2027.01.12.). A felület és minden szöveg **magyarul** van. A teljes terv és a döntések: `PLAN.md`. A döntéseket ne változtasd meg kérdés nélkül.

## Felépítés

- `pipeline/` – a doksi feldolgozása: `fetch_doc.py` (Drive-letöltés szolgáltatásfiókkal) → `parse_tables.py` (a három tábla) → `validate.py` (hibák) → `build_cards.py` (`data/cards.json`, `data/validation.json`). Egységes nevek: `names.py`.
- `site/` – a statikus oldal (GitHub Pages). `index.html` = deck, `labor/` = kártyalabor (rajzstílusok és új funkciók kipróbálása), `status/` = generált állapotoldal, `js/srs.js` = ismétlési algoritmus, `js/deck.js` = napi sor és szűrők, `js/store.js` = mentés és átvitel, `js/figure.js` = ábramotor, `js/layout.js` = feliratok ütközésmentes helye, `js/mini.js` = kis figura, `labor/abrak.html` = az ábrák átnézése, `js/app.js` = képernyők.
- `site/frames/<izom>/` – kész 3D-s ábra: `f00…f16.webp`, `bare.webp`, `figure.json` (jelölők, feliratok); a kész izmok listája a `site/frames/index.json`. A deck innen magától átveszi az új izmot.
- `data/elteresek.json` – tankönyvi eltérések forrással; a kártyán „Ellenőrizendő” címkével jelennek meg.
- `render/` – 3D-s ábrák (leírás: `render/README.md`): `scene.py` (Blender/bpy, BodyParts3D-modellek), `skeleton.py` (csontok, ízületek), `deform.py` (izom alakváltása), `muscles/<izom>.json` beállítások, `stale.py` (mit kell újrarenderelni).
- `status/` – az állapotoldal (`build_status.py`), a futás-összefoglaló és a doksihiba-jegy.
- `tests/` – `test_pipeline.py` (mintadoksin: `fixtures/mini_doc.md`), `test_real_doc.py` (csak ha `.cache/doc.md` megvan), `js/` (node:test), `e2e/` (Playwright).

## Parancsok

```bash
pip install -r requirements.txt && python -m playwright install chromium
python -m pytest tests --ignore=tests/e2e     # Python-tesztek
node --test "tests/js/*.test.mjs"                          # ismétlési algoritmus
python -m pytest tests/e2e                     # böngészős tesztek (telefon + asztali)
python status/build_status.py                  # site/status/index.html
python pipeline/build_cards.py --doc .cache/doc.md --out data/cards.json --report data/validation.json
```

Helyi megnyitás: a decknek webszerver és `data/cards.json` kell az oldal mellé (a Pages-telepítés és a `tests/e2e/test_deck.py` így állítja össze):

```bash
rm -rf _site && cp -r site _site && mkdir -p _site/data && cp data/cards.json _site/data/ && python -m http.server -d _site 8000
```

## Szabályok

- **Minden változás után futtasd a teszteket**, és frissítsd a `PLAN.md` pipáit. Új funkcióhoz új teszt kell; új ellenőrző szabályhoz eset a `tests/fixtures/mini_doc.md`-be.
- **A doksi (`.cache/doc.md`) személyes jegyzet: soha ne kerüljön a tárolóba.** A tároló és az oldal nyilvános.
- **Anatómiát nem rajzolsz.** Ábra csak BodyParts3D-modellből renderelve készülhet; kézzel vagy MI-vel rajzolt csont- vagy izomforma nem kerülhet a deckbe. A jelölőket (eredés, tapadás) a modellből kell számolni, és össze kell vetni a kártya szövegével.
- **Forrássorrend:** IWI-diasor → tankönyv → Kenhub/TeachMeAnatomy. Ha a kártya szövege eltér a tankönyvtől, az IWI-alak marad, „Ellenőrizendő” címkével. A doksi tartalmát ne „javítsd ki” a kártyán: hibát a validátornak kell jeleznie.
- **Kártyaazonosító:** `<latin-slug>:<típus>` (pl. `biceps-brachii:origin`). Ne változtasd meg, mert a haladás ehhez kötődik.
- **Feliratok:** minden ábrán minden látható csont és izom feliratot kap „magyar / latin” alakban (felül magyar, alatta dőlten latin), bekötővonallal; a mozgó csontok felirata a csonttal mozog (3D-nél a jelölt pontot a modellből a `render/scene.py` számolja, a szöveg helyét a `js/layout.js`). Minden kártya alatt „Mit látsz az ábrán?” jelmagyarázat: jelek, színek és az ábra összes része magyarul és latinul.
- **Színek:** csak kék–narancs (eredés #0072B2 „E” kör, tapadás #E69F00 „T” négyzet); agonista piros, antagonista lila. Felismerés kártya nincs.
- **Ágak:** új funkció a `lab` ágon készül (`/teszt/`), a `main` az élő deck. A rajzstílusok kísérletei a `site/labor/`-ba mennek.
- **Licenc:** a BodyParts3D-ből készült képek CC BY-SA 2.1 JP alatt vannak; a forrásmegjelölés minden oldalon maradjon meg.
- **Titkok:** a `GOOGLE_SA_KEY` csak GitHub-titokként létezik; kódba, naplóba, kimenetbe soha nem kerülhet.

## Hasznos tudnivalók

- A Drive Markdown-exportjában a táblacellák escape-eltek (`\*`, `\\.`), a sortörés `&#10;`, a felsorolás `•` vagy `- `. A feldolgozó ezt kezeli; ha a formátum változik, a `test_real_doc.py` jelez.
- A 3D-s renderelés egy M4-es gépen, öt izommal párhuzamosan, képkockánként kb. 16 mp (izmonként 17 képkocka). A BodyParts3D STL-fájljai: `github.com/Kevin-Mattheus-Moerman/BodyParts3D` (`assets/BodyParts3D_data/stl/`, részleges klónozással). A koordinátarendszer: mm, a jobb oldal −x, elöl −y, fent +z.
- A doksi hibalistája Csabánál van (projekt: „Doksi hibalista – kártyagyártás előtt”). A hibás sorok (error szint) kimaradnak, a többi kártya elkészül; a `CARDS_ENABLED=false` repóváltozó leállítja a kártyafrissítést.
