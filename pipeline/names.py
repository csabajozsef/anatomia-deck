"""Egységes izom- és csontnevek. Egy fogalomnak a kártyákon egy neve legyen."""
from __future__ import annotations

import re

# változat -> egységes alak (kisbetűvel keresve)
SYNONYMS = {
    "karcsont": "felkarcsont",
    "csípőhorpaszizom": "csípő-horpaszizom",
    "csípőtaréj": "csípőtaraj",
    "csípőlapát éle": "csípőtaraj",
    "félig inas": "féligínas",
    "félig hártyás": "félighártyás",
    "trapéz": "csuklyásizom",
    "lábikraizmok": "háromfejű lábikraizom",
}

LATIN_RE = re.compile(r"\*?\(?\*?(m\.\s?[a-z][a-z]+(?:\s[a-z]+){0,2})\*?\)?")


def latin_of(text: str) -> str:
    """Az első latin izomnév egy szövegből, pl. 'm. biceps brachii'."""
    m = re.search(r"m\.\s?([a-z]+(?:\s[a-z]+){0,2})", text or "")
    if not m:
        return ""
    words = m.group(1).split()
    stop = {"vagy", "és", "ha"}
    words = [w for w in words if w not in stop]
    return "m. " + " ".join(words)


def canonical(text: str) -> str:
    t = text
    for k, v in SYNONYMS.items():
        t = re.sub(rf"\b{re.escape(k)}\b", v, t, flags=re.IGNORECASE)
    return t


def canonical_variants(parsed: dict) -> list[tuple[set[str], str]]:
    """Mely változatok fordulnak elő ténylegesen a táblákban (egységesítési javaslat)."""
    blob = []
    for key in ("summary", "must", "other"):
        for row in parsed[key]["rows"]:
            blob.extend(c.text.lower() for c in row.cells)
    text = "\n".join(blob)
    found: dict[str, set[str]] = {}
    for k, v in SYNONYMS.items():
        if re.search(rf"\b{re.escape(k)}\b", text):
            found.setdefault(v, set()).add(k)
    out = []
    for canon, vs in found.items():
        if re.search(rf"\b{re.escape(canon)}\b", text):
            vs = vs | {canon}
        out.append((vs, canon))
    return out
