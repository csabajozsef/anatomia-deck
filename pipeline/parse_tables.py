"""A Google Doc Markdown-exportjából kiolvassa a doksi végén lévő három táblát.

Kimenet: nyers sorok, cellánként tisztított szöveggel. Itt még nincs értelmezés,
csak beolvasás; a hibák keresése a validate.py dolga.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

SUMMARY_HEADING = "Összesítő: agonisták"
MUST_HEADING = "Mindenképp tanuld meg"
OTHER_HEADING = "A többi izom testtájék szerint"


@dataclass
class Cell:
    raw: str
    text: str                       # tisztított, egysoros szöveg
    items: list[str] = field(default_factory=list)   # felsorolás elemei
    notes: list[str] = field(default_factory=list)   # ⚠ / ★ megjegyzések


@dataclass
class Row:
    table: str          # summary | must | other
    index: int          # sor sorszáma a táblán belül (0-tól)
    cells: list[Cell]
    group: str = ""     # testtájék (csak az "other" táblában)
    level: str = ""     # core | mid | low


def unescape(s: str) -> str:
    s = html.unescape(s)
    s = s.replace("\\\\", "\\")
    s = re.sub(r"\\([\\*_#!.\-\[\]()|`])", r"\1", s)
    s = s.replace("\\", "")
    return s


NOTE_RE = re.compile(r"\s*((?:⚠+|★+)[^•]*)")


def clean_cell(raw: str) -> Cell:
    s = unescape(raw).replace("\u00a0", " ")
    s = s.replace("&#10;", "\n")
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)            # félkövér
    # felsorolás: "- " sorok vagy "•" jelek
    parts: list[str] = []
    for line in s.split("\n"):
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"^-\s+", "", line)
        for p in re.split(r"•|\s{2,}-\s+", line):
            p = p.strip(" ;")
            if p:
                parts.append(p)
    notes: list[str] = []
    items: list[str] = []
    for p in parts:
        found = NOTE_RE.findall(p)
        for n in found:
            notes.append(n.strip(" .;"))
        p2 = NOTE_RE.sub("", p).strip(" .;–-")
        if p2:
            items.append(p2)
    text = " · ".join(items)
    return Cell(raw=raw, text=text, items=items, notes=notes)


def split_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    # a cellákon belüli "\|" nem fordul elő a doksiban; egyszerű vágás
    return [c.strip() for c in line.split("|")]


def _table_after(doc: str, heading: str) -> list[list[str]]:
    i = doc.find(heading)
    if i < 0:
        raise ValueError(f"nem található a tábla: {heading}")
    lines = doc[i:].split("\n")
    rows: list[list[str]] = []
    started = False
    for ln in lines[1:]:
        if ln.strip().startswith("|"):
            started = True
            rows.append(split_row(ln))
        elif started:
            break
    # első két sor: üres fejléc + igazítás; a harmadik a valódi fejléc
    body = [r for r in rows if not all(re.fullmatch(r":?-+:?", c) for c in r if c)]
    body = [r for r in body if any(c.strip() for c in r)]
    return body


def parse(doc: str) -> dict:
    out: dict = {}
    for key, heading in (("summary", SUMMARY_HEADING), ("must", MUST_HEADING), ("other", OTHER_HEADING)):
        raw_rows = _table_after(doc, heading)
        header = [clean_cell(c).text for c in raw_rows[0]]
        rows: list[Row] = []
        group = ""
        for idx, rr in enumerate(raw_rows[1:]):
            cells = [clean_cell(c) for c in rr]
            first = cells[0].text if cells else ""
            if key == "other" and len(cells) > 1 and all(not c.text for c in cells[1:]):
                group = first            # testtájék alcím sor, pl. "Hátizomzat"
                continue
            level = "core"
            if key == "other":
                level = "mid" if first.startswith("◆") else "low"
                if first.startswith("◆"):
                    cells[0] = clean_cell(cells[0].raw.replace("◆", "", 1))
            rows.append(Row(table=key, index=idx, cells=cells, group=group, level=level))
        out[key] = {"header": header, "rows": rows}
    out["tail"] = _tail_text(doc)
    return out


def _tail_text(doc: str) -> str:
    """A táblák utáni szabad szöveg (pl. az eltérések felsorolása)."""
    i = doc.find(OTHER_HEADING)
    j = doc.find("Eltérések a PDF", i)
    return unescape(doc[j:]).strip() if j > 0 else ""
