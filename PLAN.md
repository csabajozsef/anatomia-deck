# Anatómia deck – terv

Cél: tanulókártya-pakli az IWI Fitness Instruktor gyakorlati vizsgájához (2027.01.12.), a vizsga után is fenntartható módon.
A kártyák a Google Doc („Modulzáró gyakorlati tételek – kidolgozás”) végén lévő táblákból készülnek, éjszakánként automatikusan frissülnek, és egy nyilvános GitHub Pages oldalon élnek.

Az állapotoldal (`/status/`) ezt a fájlt olvassa: a `- [x]` / `- [ ]` sorokból számolja a haladást. Ha egy lépés kész, itt kell kipipálni.

## Döntések (ne változtasd meg kérdés nélkül)

- Rajzstílus: **4. stílus**, árnyalt 3D, az anatobase Instagram-reeljének logikája szerint (rajzolt anatómia; valódi videó nincs). Az anatobase rajzait, videóit, szövegeit nem vesszük át.
- Csak a **kék–narancs** paletta (eredés kék #0072B2 kör „E” betűvel, tapadás narancs #E69F00 négyzet „T” betűvel). Agonista piros, antagonista lila.
- Minden ábrán magyar–latin feliratok (pl. „felkarcsont / humerus”) minden látható részhez, és jelmagyarázat a kártya alatt.
- Kártyatípusok: eredés, tapadás, bökd meg, funkció (animációval), tétel, néhány fordított, felsoroló. **Felismerés kártya nincs.**
- Minden izom bekerül, prioritás nélkül gyártjuk. A „nem életbevágó” (◆ vagy jelöletlen, „nem kell”) kártyák ritkábban jönnek elő (súly 0,5 / 0,25).
- Forrássorrend: IWI-diasor (Ungvári Máté) → tankönyv (Gray's, Sobotta, Netter, Szentágothai) → Kenhub, TeachMeAnatomy. Eltérésnél a kártya az IWI-alakot tanítja, „Ellenőrizendő” címkével.
- Anatómiát MI nem rajzol: minden ábra a BodyParts3D-modellekből renderelt kép (CC BY-SA 2.1 JP, forrásmegjelölés kötelező).
- Frissítés: GitHub Actions minden éjjel + kézzel indítható. Az ábrák nem frissülnek éjjel, csak a szöveg.
- Ágak: `main` = élő deck (`/`), `lab` = a következő verzió tesztje (`/teszt/`). A kártyalabor (`/labor/`) megmarad a rajzstílusok és új funkciók kipróbálására.

## 0. Alapok

- [x] Tároló szerkezete, PLAN.md, CLAUDE.md
- [x] Tesztkészlet: Python (feldolgozó, ellenőrző, kártyák), JavaScript (ismétlés), böngésző (telefon, asztali)
- [x] Állapotoldal (`/status/`) és futás-összefoglaló
- [x] CI: minden push után tesztek; éjszakai szinkron és Pages-telepítés
- [x] GitHub Pages bekapcsolása (Settings › Pages › Source: GitHub Actions)
- [x] `lab` ág létrehozása és első `/teszt/` telepítés

## 1. Adat: doksi → kártyák

- [x] A három tábla beolvasása (Összesítő, Mindenképp tanuld meg, A többi izom)
- [x] Ellenőrző szabályok (A1–A5, B0–B4, C1–C3, E) a hibalistával egyezően
- [x] Kártyagenerátor: stabil azonosítók, névelő, címkés sorok szétbontása, szintek, változásjelölés
- [x] Fordított kártyák javaslata (`data/reverse.json`, 10 db)
- [ ] A hibalista átnézése (Csaba) és a doksi javítása
- [x] Eltérésjelölés a kártyán: `data/elteresek.json` (D2, D3, D7, D8 forrással)
- [ ] A D4–D6 eltérések pótlása a hibalista alapján (D1 kimaradt: a Kenhub és az Elsevier is 1–6. bordaporcot ír)
- [ ] Google szolgáltatásfiók, `GOOGLE_SA_KEY` titok és `DOC_ID` változó
- [ ] Az első éjszakai szinkron sikeres a CI-ban (a Drive Markdown-exportja egyezik a feldolgozó várakozásával)
- [x] Az első kártyakészlet legyártva a hibás sorok nélkül (197 kártya, 44 izom; kimaradt: egyenes hasizom, 14. és 16. tétel)
- [ ] A hibás sorok javítása után a kimaradt kártyák pótlása

## 2. A deck

- [x] Ismétlési algoritmus a vizsgához igazítva, tesztekkel (`site/js/srs.js`)
- [x] Kártyanézet a kártyalabor motorjából (telefonos és asztali nézet, egy kódbázis)
- [x] „Ma” képernyő: esedékes + napi 20 új, hátralévő napok
- [x] Böngészés: izmok és tételek, szűrő (tétel, ízület, életbevágó)
- [x] Haladás tételenként
- [x] Haladás mentése a böngészőben + „haladás átvitele” kód telefon és gép között
- [x] Vizsga mód (utolsó 3 nap)
- [x] „Változott” és „Ellenőrizendő” jelölés a kártyán
- [x] Böngészős tesztek a deck fő folyamataira

## 3. 3D-s ábrák

- [x] Bicepsz kézzel beállítva (kártyalabor), beállításai: `render/muscles/biceps-brachii.json`
- [x] `render/scene.py` általánosítása: beállítófájlból dolgozik (modellek, ízület, mozgás, kamera, izomtípus)
- [x] Legyező alakú izommodell (nagy mellizom, széles hátizom, deltaizom, farizmok)
- [x] Több csont együttmozgatása (gerinc, lapocka) a törzs- és lapockaizmokhoz
- [x] Beállítófájl minden izomhoz (44: a két még hiányzó kártyához, a nagy farizomhoz és az egyenes hasizomhoz is)
- [ ] Renderelő workflow (`render.yml` megvan; képet a GitHub gépén még nem renderelt): a beállítófájl változására a GitHub gépe renderel
- [x] Magyar–latin feliratok és jelmagyarázat mind a négy rajzstílusban (kártyalabor)
- [x] Feliratok kiszámítása minden izom 3D-s nézetéhez, ütközésmentes elrendezéssel (`site/js/layout.js`)
- [x] Áttekintő lap izmonként (kezdő/véghelyzet, jelölők) az ellenőrzéshez: `/labor/abrak.html`
- [ ] Mind a 45 izom átnézve (Csaba)

## 4. Élesítés

- [ ] A deck élesben a GitHub Pagesen, telefonon kipróbálva
- [ ] Vizsga előtti teljes kör (jan. 9–12.)
