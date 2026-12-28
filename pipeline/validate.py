"""Ellenőrzi a beolvasott táblákat, és hibalistát ad.

Minden hiba egy Issue: kód, súlyosság, hely, leírás. A súlyosság:
  error   – a feldolgozást akasztja meg vagy rossz kártyát adna; a sor nem kerül át
  warning – hiányzó vagy bizonytalan adat; a sor átkerül, „Ellenőrizendő” jelöléssel
  info    – csak tájékoztatás (pl. eltérés a PDF-től, egységesítendő név)
A kódok a hibalista (projekt: „Doksi hibalista – kártyagyártás előtt”) betűjelére utalnak.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict

from names import canonical_variants, latin_of

GENERIC_BONES = {"karcsont", "felkarcsont", "singcsont", "orsócsont", "combcsont", "sípcsont", "lapocka", "lapockacsont"}
KNOWN_TYPOS = {"abduckió": "abdukció", ")j:": "):"}


@dataclass
class Issue:
    code: str
    severity: str
    where: str
    message: str
    row: str = ""          # "summary:3" – a hibás sor azonosítója (a generátor ez alapján hagyja ki)

    def to_dict(self):
        return asdict(self)


def _where(row, col_name=""):
    t = {"summary": "Összesítő", "must": "Mindenképp tanuld meg", "other": "A többi izom"}[row.table]
    first = row.cells[0].text if row.cells else ""
    label = f"{first}. tétel" if row.table == "summary" and first else (first[:40] or f"{row.index}. sor")
    return f"{t} – {label}" + (f" – {col_name}" if col_name else "")


def validate(parsed: dict) -> list[Issue]:
    issues: list[Issue] = []
    summary = parsed["summary"]["rows"]
    hdr = parsed["summary"]["header"]

    known_muscles: set[str] = set()
    mentioned: dict[str, str] = {}

    for row in summary:
        c = row.cells
        n = c[0].text
        # A1: elcsúszott folytatósor (nincs sorszám, a 2. oszlopban izomnév)
        if not n and len(c) > 2 and "m. " in c[1].text and c[2].text and not latin_of(c[2].text):
            issues.append(Issue("A1", "error", _where(row), row=f"summary:{row.index}", message=f"Elcsúszott sor: az izomnév ({c[1].text[:40]}) a gyakorlat oszlopban van, a többi cella is egy oszloppal balra."))
            continue
        ex = c[1].text
        if "Térjen ki" in ex or "Mutasson be" in ex:
            issues.append(Issue("A3", "error", _where(row, hdr[1]), "A gyakorlat cellában a tételsor szövege is benne van.", row=f"summary:{row.index}"))
        if re.search(r"\bVagy:", ex):
            issues.append(Issue("A4", "error", _where(row, hdr[1]), "Két alternatív gyakorlat egy cellában: el kell dönteni, melyikből legyen kártya.", row=f"summary:{row.index}"))
        for j in (3, 4, 5):
            if j >= len(c):
                continue
            t = c[j].text
            if re.search(r"ez a (tapadás|eredés)", t):
                issues.append(Issue("A2", "error", _where(row, hdr[j]), f"Önellentmondó cella: „{t[:60]}”.", row=f"summary:{row.index}"))
            if "?" in t:
                issues.append(Issue("C2", "warning", _where(row, hdr[j]), f"Kérdőjel a szövegben: „{t[:60]}”."))
            for typo in KNOWN_TYPOS:
                if typo in c[j].raw or typo in t:
                    issues.append(Issue("C3", "warning", _where(row, hdr[j]), f"Elírás: „{typo}”."))
            if "3/4 borda" in t:
                issues.append(Issue("C1", "warning", _where(row, hdr[j]), "„3/4 borda”: háromnegyednek is olvasható, javasolt „3–4.”."))
        for j in (6, 7):
            if j < len(c):
                for it in c[j].items:
                    lat = latin_of(it)
                    if lat:
                        mentioned.setdefault(lat, _where(row, hdr[j]))
        if c[3].text if len(c) > 3 else "":
            lat = latin_of(c[2].text)
            if lat:
                known_muscles.add(lat)
        for j in range(len(c)):
            if c[j].notes:
                issues.append(Issue("A5", "info", _where(row, hdr[j] if j < len(hdr) else ""), f"Megjegyzés a cellában, tippként a hátoldalra kerül: {'; '.join(c[j].notes)[:80]}"))

    for key in ("must", "other"):
        hdr2 = parsed[key]["header"]
        for row in parsed[key]["rows"]:
            c = row.cells
            name = c[0].text
            for lat in re.findall(r"m\. [a-z][a-z ]+", name):
                known_muscles.add(lat.strip())
            if len(c) < 4:
                issues.append(Issue("A0", "error", _where(row), "Hiányzó oszlopok.", row=f"{key}:{row.index}"))
                continue
            if "nem ad adatot" in c[1].text or "csak címszóként" in c[1].text:
                issues.append(Issue("B0", "info", _where(row), "Nincs anatómiai adat: csak felsoroló kártya készül."))
                continue
            tap = c[2].text.lower().strip(" .")
            if tap in GENERIC_BONES:
                issues.append(Issue("B4", "warning", _where(row, hdr2[2]), f"A tapadás csak „{c[2].text}”: pontos csontpont kell a tapadás-kártyához és a 3D-s jelöléshez."))
            for typo in KNOWN_TYPOS:
                if typo in c[1].raw + c[2].raw + c[3].raw:
                    issues.append(Issue("C3", "warning", _where(row), f"Elírás: „{typo}”."))

    for lat, where in sorted(mentioned.items()):
        if lat not in known_muscles:
            issues.append(Issue("B1", "warning", where, f"A(z) {lat} szerepel, de egyik táblában sincs eredése, tapadása, funkciója."))

    for variants, canon in canonical_variants(parsed):
        issues.append(Issue("E", "info", "több tábla", f"Egységesítendő név: {', '.join(sorted(variants))} → {canon}"))

    return issues


def summarize(issues: list[Issue]) -> dict:
    out = {"error": 0, "warning": 0, "info": 0}
    for i in issues:
        out[i.severity] += 1
    return out
