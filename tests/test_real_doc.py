"""A valódi doksin futó ellenőrzések. Csak akkor futnak, ha a doksi le van töltve
(.cache/doc.md – helyben, vagy a CI-ban az éjszakai szinkron után). A doksi maga
nincs a tárolóban."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
DOC = os.path.join(ROOT, ".cache", "doc.md")

pytestmark = pytest.mark.skipif(not os.path.exists(DOC), reason="a doksi nincs letöltve (.cache/doc.md)")


def test_valodi_doksi_beolvashato():
    from parse_tables import parse
    p = parse(open(DOC, encoding="utf-8").read())
    assert len(p["summary"]["rows"]) >= 20
    assert len(p["must"]["rows"]) >= 10


def test_valodi_doksi_kartyak():
    from parse_tables import parse
    from validate import validate
    import build_cards as bc
    p = parse(open(DOC, encoding="utf-8").read())
    m, t = bc.muscle_records(p, validate(p))
    cards = bc.build(m, t, [])
    assert len(t) >= 18          # a hibás tételsorok (A3, A4) kimaradnak
    assert len(m) >= 40
    assert len({c["id"] for c in cards}) == len(cards), "ismétlődő kártyaazonosító"
