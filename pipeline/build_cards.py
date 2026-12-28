"""Táblák -> izom- és tételrekordok -> kártyák (data/cards.json).

Használat:
  python pipeline/build_cards.py --doc .cache/doc.md --out data/cards.json --report reports/validation.json
Ha egy sorban 'error' szintű hiba van, az a sor nem frissül: a korábbi cards.json
változata marad (ha van), és a jelentés jelzi.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from parse_tables import parse            # noqa: E402
from validate import validate, summarize, _where  # noqa: E402
from names import canonical, latin_of     # noqa: E402

LEVEL_WEIGHT = {"core": 1.0, "mid": 0.5, "low": 0.25}


def slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower().replace("m. ", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def hu_name(cell_text: str) -> str:
    t = re.sub(r"\(\*?m\..*?\)", "", cell_text.split(" · ")[0])
    t = re.sub(r"\s*–.*$", "", t)
    t = re.sub(r"\s*\(a PDF.*?\)", "", t)
    t = canonical(re.sub(r"\s+,", ",", t.replace("*", "")).strip(" ,"))
    return t[:1].upper() + t[1:]


def verb(base: str, name: str) -> str:
    plural = name.lower().endswith(("izmok", "izmai"))
    return {"Honnan ered": "Honnan erednek", "Hova tapad": "Hova tapadnak", "Mit csinál": "Mit csinálnak", "hol ered": "hol erednek"}[base] if plural else base


def with_article(name: str) -> str:
    n = name[:1].lower() + name[1:]
    return ("az " if n[:1] in "aáeéiíoóöőuúüű" else "a ") + n


def split_top(text: str) -> list[str]:
    """Vesszőnél és ' · '-nál vág, de zárójelen belül nem."""
    out, depth, cur = [], 0, ""
    i = 0
    while i < len(text):
        ch = text[i]
        depth += ch == "("
        depth -= ch == ")"
        if depth == 0 and (ch == "," or text.startswith(" · ", i)):
            out.append(cur)
            cur = ""
            i += 3 if ch == " " else 1
            continue
        cur += ch
        i += 1
    out.append(cur)
    return out


def split_labeled(cell, labels: list[str]) -> dict[str, list[str]]:
    """'Haránt: … Belső ferde: …' -> {'Haránt': [...], 'Belső ferde': [...]}"""
    text = " · ".join(cell.items)
    pat = "(" + "|".join(re.escape(l) for l in labels) + "):"
    parts = re.split(pat, text)
    out: dict[str, list[str]] = {}
    for i in range(1, len(parts) - 1, 2):
        out[parts[i]] = [canonical(x.strip(" ·,;")) for x in split_top(parts[i + 1]) if x.strip(" ·,;")]
    return out


def items(cell) -> list[str]:
    return [canonical(i) for i in cell.items]


def muscle_records(parsed: dict, issues) -> tuple[dict, dict]:
    # Hibás sorok: az izom-anatómia (A0, A2) vagy a tétel-kártya (A3, A4) kimarad, amíg a doksiban nem javítják.
    skip_muscle = {i.row for i in issues if i.severity == "error" and i.code in ("A0", "A2")}
    skip_tetel = {i.row for i in issues if i.severity == "error" and i.code in ("A3", "A4")}
    muscles: dict[str, dict] = {}
    tetels: dict[int, dict] = {}
    skipped: list[str] = []

    def add(lat, rec):
        if lat and lat not in muscles:
            muscles[lat] = rec

    for row in parsed["summary"]["rows"]:
        c = row.cells
        n = c[0].text
        if not n:
            continue      # folytatósor (pl. elcsúszott nagy farizom) – az A1 hiba jelzi
        lat_list = re.findall(r"m\. [a-z]+(?: [a-z]+){0,2}", c[2].text)
        lat_list = [latin_of(x) for x in lat_list]
        tet = {"n": int(re.sub(r"\D", "", n)), "exercise": c[1].text, "agonists": lat_list,
               "agonist_text": c[2].text.replace("*", ""), "synergists": items(c[6]), "antagonists": items(c[7]),
               "tips": c[6].notes + c[7].notes}
        key = f"summary:{row.index}"
        if key in skip_tetel:
            skipped.append(f"tetel:{tet['n']:02d}")
        else:
            tetels[tet["n"]] = tet
        if key in skip_muscle:
            skipped.extend(lat_list)
            continue
        if len(c) > 5 and c[3].text and len(lat_list) > 1:
            # több izom egy sorban, címkékkel (pl. 17. tétel: "Haránt: …", "Belső ferde: …")
            names = re.findall(r"([a-záéíóöőúüű ]+?)\s*\(\*?m\.", c[2].text.lower())
            names = [re.sub(r"^(vagy|és)\s+", "", nm.strip()) for nm in names]
            labels = [nm.replace(" hasizom", "").capitalize() for nm in names]
            cols = [split_labeled(c[j], labels) for j in (3, 4, 5)]
            for lat, lab, nm in zip(lat_list, labels, names):
                if all(lab in col for col in cols):
                    add(lat, {"latin": lat, "hu": hu_name(nm.strip()), "origin": cols[0][lab], "insertion": cols[1][lab],
                              "function": cols[2][lab], "level": "core", "source": f"Összesítő, {tet['n']}. tétel", "tips": []})
        if len(c) > 5 and c[3].text and len(lat_list) == 1:
            add(lat_list[0], {"latin": lat_list[0], "hu": hu_name(c[2].text).split(",")[0], "origin": items(c[3]),
                               "insertion": items(c[4]), "function": items(c[5]), "level": "core",
                               "source": f"Összesítő, {tet['n']}. tétel", "tips": c[3].notes + c[4].notes + c[5].notes})
    for key in ("must", "other"):
        for row in parsed[key]["rows"]:
            c = row.cells
            if f"{key}:{row.index}" in skip_muscle:
                skipped.append(c[0].text)
                continue
            lat = latin_of(c[0].text)
            nodata = "nem ad adatot" in c[1].text or "címszó" in c[1].text
            rec = {"latin": lat or slug(hu_name(c[0].text)), "hu": hu_name(c[0].text), "origin": [] if nodata else items(c[1]),
                   "insertion": [] if nodata else items(c[2]), "function": [] if nodata else items(c[3]),
                   "level": "core" if key == "must" else row.level, "group": row.group,
                   "source": "Mindenképp tanuld meg" if key == "must" else f"A többi izom – {row.group}",
                   "tips": (c[4].items if len(c) > 4 else []), "nodata": nodata}
            add(rec["latin"], rec)
    muscle_records.skipped = skipped
    return muscles, tetels


def card(cid, ctype, front, back, meta) -> dict:
    h = hashlib.sha1(json.dumps([front, back], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
    return {"id": cid, "type": ctype, "front": front, "back": back, "hash": h, **meta}


def build(muscles: dict, tetels: dict, reverse: list[dict]) -> list[dict]:
    cards = []
    for lat, m in muscles.items():
        base = {"muscle": lat, "level": m["level"], "weight": LEVEL_WEIGHT[m["level"]], "source": m["source"], "tips": m.get("tips", [])}
        if m.get("nodata"):
            continue
        s = slug(lat)
        name = {"hu": m["hu"], "la": lat}
        if m["origin"]:
            cards.append(card(f"{s}:origin", "origin", {"q": f"{verb('Honnan ered', m['hu'])} {with_article(m['hu'])}?", **name}, {"items": m["origin"]}, base))
            cards.append(card(f"{s}:tap", "tap", {"q": f"Mutasd meg, {verb('hol ered', m['hu'])} {with_article(m['hu'])}!", **name}, {"items": m["origin"]}, {**base, "needs_figure": True}))
        if m["insertion"]:
            cards.append(card(f"{s}:insertion", "insertion", {"q": f"{verb('Hova tapad', m['hu'])} {with_article(m['hu'])}?", **name}, {"items": m["insertion"]}, base))
        if m["function"]:
            cards.append(card(f"{s}:function", "function", {"q": f"{verb('Mit csinál', m['hu'])} {with_article(m['hu'])}?", **name}, {"items": m["function"]}, base))
    nodata = [m for m in muscles.values() if m.get("nodata") and m["latin"].startswith("m.") or (m.get("nodata") and "stabil" in " ".join(m.get("tips", [])))]
    if nodata:
        cards.append(card("list:local-stabilizers", "list", {"q": "Sorold fel a helyi stabilizátorokat (17. tétel)!"},
                          {"items": [x.strip() for m in nodata for x in m["hu"].split(",")]}, {"level": "mid", "weight": LEVEL_WEIGHT["mid"], "source": "A többi izom – Core", "tips": []}))
    for n, t in sorted(tetels.items()):
        cards.append(card(f"tetel:{n:02d}", "tetel", {"q": f"{n}. tétel – {t['exercise']}"},
                          {"agonists": t["agonist_text"], "synergists": t["synergists"], "antagonists": t["antagonists"]},
                          {"tetel": n, "muscles": t["agonists"], "level": "core", "weight": 1.0, "source": f"Összesítő, {n}. tétel", "tips": t["tips"]}))
    for r in reverse:
        cards.append(card(f"rev:{r['id']}", "reverse", {"q": r["q"]}, {"items": r["a"]},
                          {"level": "mid", "weight": 0.5, "source": r.get("source", ""), "tips": r.get("tips", [])}))
    return cards


FIELD_TYPES = {"Eredés": ("origin", "tap"), "Tapadás": ("insertion",), "Funkció": ("function",)}
FIELD_OF = {"origin": "origin", "tap": "origin", "insertion": "insertion", "function": "function"}


def add_checks(cards: list[dict], issues, parsed: dict, deviations: list[dict]) -> list[dict]:
    """„Ellenőrizendő” jelölés: az ellenőrző figyelmeztetései (check) és a tankönyvi eltérések (deviation).
    A hash-be nem számít bele: a jelölés miatt a kártya nem lesz „változott”."""
    where_lat = {}
    for key in ("summary", "must", "other"):
        for row in parsed[key]["rows"]:
            cell = row.cells[2 if key == "summary" else 0].text if len(row.cells) > 2 else ""
            lat = latin_of(cell)
            if lat:
                where_lat.setdefault(_where(row), lat)
    for c in cards:
        if not c.get("muscle"):
            continue
        for i in issues:
            if i.severity != "warning" or i.code == "B1":
                continue
            base, _, col = i.where.rpartition(" – ")
            if col not in FIELD_TYPES:      # oszlop nélküli jelzés: az izom minden kártyájára vonatkozik
                base, col = i.where, None
            if where_lat.get(base) == c["muscle"] and (col is None or c["type"] in FIELD_TYPES[col]):
                c.setdefault("check", []).append(i.message)
        for d in deviations:
            if d["muscle"] == c["muscle"] and d["field"] == FIELD_OF.get(c["type"]):
                c["deviation"] = {"text": d["tankonyv"], "source": d["forras"], "url": d.get("url", "")}
    return cards


def merge_previous(cards: list[dict], prev_path: str, now: str) -> list[dict]:
    prev = {}
    if os.path.exists(prev_path):
        prev = {c["id"]: c for c in json.load(open(prev_path)).get("cards", [])}
    for c in cards:
        p = prev.get(c["id"])
        if p and p["hash"] != c["hash"]:
            c["changed_at"] = now
        elif p and "changed_at" in p:
            c["changed_at"] = p["changed_at"]
    return cards


def write_json(path: str, data: dict, now: str) -> None:
    """Ha csak az időbélyeg változna, a régi marad: így nem születik éjszakánként üres commit."""
    stamp = now
    if os.path.exists(path):
        try:
            old = json.load(open(path, encoding="utf-8"))
        except ValueError:
            old = {}
        if {k: v for k, v in old.items() if k != "generated_at"} == data:
            stamp = old.get("generated_at", now)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"generated_at": stamp, **data}, f, ensure_ascii=False, indent=1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True)
    ap.add_argument("--out", default="data/cards.json")
    ap.add_argument("--report", default="reports/validation.json")
    ap.add_argument("--reverse", default="data/reverse.json")
    ap.add_argument("--deviations", default="data/elteresek.json")
    ap.add_argument("--strict", action="store_true", help="hiba esetén nem nulla kilépési kód")
    a = ap.parse_args(argv)
    parsed = parse(open(a.doc, encoding="utf-8").read())
    issues = validate(parsed)
    muscles, tetels = muscle_records(parsed, issues)
    reverse = json.load(open(a.reverse)) if os.path.exists(a.reverse) else []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    deviations = json.load(open(a.deviations, encoding="utf-8")) if os.path.exists(a.deviations) else []
    cards = add_checks(build(muscles, tetels, reverse), issues, parsed, deviations)
    cards = merge_previous(cards, a.out, now)
    write_json(a.out, {"count": len(cards), "cards": cards}, now)
    write_json(a.report, {"summary": summarize(issues), "issues": [i.to_dict() for i in issues],
                          "muscles": len(muscles), "tetels": len(tetels), "cards": len(cards),
                          "skipped": getattr(muscle_records, "skipped", [])}, now)
    print(json.dumps({"cards": len(cards), "muscles": len(muscles), "skipped": getattr(muscle_records, "skipped", []), **summarize(issues)}, ensure_ascii=False))
    # a hibás sorok kimaradnak, a többi kártya elkészül: hiba esetén is 0, ha --strict nincs megadva
    return 1 if (a.strict and summarize(issues)["error"]) else 0


if __name__ == "__main__":
    sys.exit(main())
