"""A feldolgozó, az ellenőrző és a kártyagenerátor tesztjei egy mesterséges mintadoksin."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))

from parse_tables import parse, clean_cell          # noqa: E402
from validate import validate                        # noqa: E402
import build_cards as bc                             # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "mini_doc.md")


@pytest.fixture(scope="module")
def parsed():
    return parse(open(FIX, encoding="utf-8").read())


@pytest.fixture(scope="module")
def issues(parsed):
    return validate(parsed)


def codes(issues, severity=None):
    return {i.code for i in issues if severity is None or i.severity == severity}


# --- beolvasás -----------------------------------------------------------

def test_harom_tabla_beolvasva(parsed):
    assert parsed["summary"]["header"][2] == "Agonista(k)"
    assert len(parsed["summary"]["rows"]) == 9
    assert len(parsed["must"]["rows"]) == 2
    assert len(parsed["other"]["rows"]) == 3            # a testtájék-sorok nem izmok


def test_cella_tisztitas_felsorolas_es_escape():
    c = clean_cell("  - Kulcscsont mediális fele;&#10;  - Szegycsont és az 1–6. bordaporc")
    assert c.items == ["Kulcscsont mediális fele", "Szegycsont és az 1–6. bordaporc"]
    c = clean_cell("• háromfejű karizom• deltaizom elülső rostjai")
    assert c.items == ["háromfejű karizom", "deltaizom elülső rostjai"]
    from parse_tables import unescape
    assert unescape("1\\\\.") == "1."
    assert unescape("\\*m. biceps\\*") == "*m. biceps*"


def test_megjegyzes_levalasztasa():
    c = clean_cell("• széles hátizom ⚠ a videó nem mondja, de mondd")
    assert c.items == ["széles hátizom"]
    assert c.notes and c.notes[0].startswith("⚠")


def test_belso_felsorolas_egy_soron_belul():
    c = clean_cell("Vállízület:   - közelítés: addukció&#10;  - befelé forgatás")
    assert "befelé forgatás" in c.items and len(c.items) == 3


def test_szintek_es_testtajek(parsed):
    rows = parsed["other"]["rows"]
    assert rows[0].group == "Hátizomzat" and rows[0].level == "low"
    assert rows[1].level == "mid" and not rows[1].cells[0].text.startswith("◆")


# --- ellenőrzés ----------------------------------------------------------

@pytest.mark.parametrize("code", ["A1", "A2", "A3", "A4"])
def test_szerkezeti_hibak_felismerve(issues, code):
    assert code in codes(issues, "error")


@pytest.mark.parametrize("code", ["C1", "C2", "B4", "B1"])
def test_figyelmeztetesek_felismerve(issues, code):
    assert code in codes(issues, "warning")


def test_hianyzo_izom_neve(issues):
    msgs = " ".join(i.message for i in issues if i.code == "B1")
    assert "m. anconeus" in msgs


def test_egysegesitendo_nevek(issues):
    msgs = " ".join(i.message for i in issues if i.code == "E")
    assert "karcsont" in msgs and "csípőtaraj" in msgs


def test_adat_nelkuli_sor_csak_info(issues):
    assert any(i.code == "B0" and i.severity == "info" for i in issues)


# --- kártyák -------------------------------------------------------------

@pytest.fixture(scope="module")
def cards(parsed, issues):
    m, t = bc.muscle_records(parsed, issues)
    return bc.build(m, t, [{"id": "supraglenoid", "q": "Mi ered a vállízületi árok felett?", "a": ["kétfejű karizom hosszú feje"]}])


def by_id(cards):
    return {c["id"]: c for c in cards}


def test_stabil_azonositok(cards):
    ids = by_id(cards)
    for k in ("pectoralis-major:origin", "pectoralis-major:insertion", "pectoralis-major:function", "pectoralis-major:tap", "tetel:01", "rev:supraglenoid"):
        assert k in ids


def test_nincs_felismeres_kartya(cards):
    assert not any(c["type"] == "recognition" for c in cards)


def test_nevelo_es_kerdes(cards):
    ids = by_id(cards)
    assert ids["pectoralis-major:origin"]["front"]["q"] == "Honnan ered a nagy mellizom?"
    assert ids["serratus-anterior:origin"]["front"]["q"] == "Honnan ered az elülső fűrészizom?"


def test_cimkezett_sor_szetbontva(cards):
    ids = by_id(cards)
    assert ids["transversus-abdominis:origin"]["back"]["items"] == ["lágyékszalag", "csípőtaraj"]
    assert ids["obliquus-internus-abdominis:insertion"]["back"]["items"] == ["9–12. borda alsó széle"]
    fn = ids["transversus-abdominis:function"]["back"]["items"][0]
    assert "(porckorong-tehermentesítés, „öv”)" in fn          # zárójelen belül nem vág


def test_szint_sulyok(cards):
    ids = by_id(cards)
    assert ids["levator-scapulae:origin"]["weight"] < ids["serratus-anterior:origin"]["weight"] < ids["pectoralis-major:origin"]["weight"]


def test_elcsuszott_sor_nem_kerul_be(cards):
    assert not any(c.get("muscle") == "m. gluteus maximus" for c in cards)


def test_ures_anatomia_a_tetelnel_nem_dupla(cards):
    lat = [c for c in cards if c.get("muscle") == "m. latissimus dorsi" and c["type"] == "origin"]
    assert len(lat) == 1


def test_adat_nelkuli_izmokbol_felsorolo_kartya(cards):
    assert any(c["type"] == "list" for c in cards)


def test_egysegesitett_nevek_a_kartyan(cards):
    ids = by_id(cards)
    assert ids["supraspinatus:insertion"]["back"]["items"] == ["felkarcsont"]


def test_valtozas_jelolese(tmp_path, cards):
    prev = tmp_path / "cards.json"
    old = [dict(c) for c in cards]
    old[0] = {**old[0], "hash": "régi"}
    prev.write_text(json.dumps({"cards": old}), encoding="utf-8")
    out = bc.merge_previous([dict(c) for c in cards], str(prev), "2026-12-28T00:00:00+00:00")
    assert out[0].get("changed_at") == "2026-12-28T00:00:00+00:00"
    assert "changed_at" not in out[1]


def test_hibas_sorok_kimaradnak(cards):
    ids = by_id(cards)
    assert not any(c.get("muscle") == "m. rectus abdominis" for c in cards)      # A2
    assert "tetel:14" not in ids and "tetel:16" not in ids                       # A3, A4
    assert "tetel:10" in ids and "pectoralis-major:origin" in ids                # a többi megmarad


def test_parancssor_hibanal_nem_nulla(tmp_path):
    rc = bc.main(["--doc", FIX, "--out", str(tmp_path / "c.json"), "--report", str(tmp_path / "v.json")])
    assert rc == 0
    rc = bc.main(["--doc", FIX, "--out", str(tmp_path / "c.json"), "--report", str(tmp_path / "v.json"), "--strict"])
    assert rc == 1
    rep = json.loads((tmp_path / "v.json").read_text(encoding="utf-8"))
    assert rep["summary"]["error"] >= 4


def test_valtozatlan_tartalomnal_marad_az_idobelyeg(tmp_path):
    from build_cards import write_json
    p = tmp_path / "x.json"
    write_json(str(p), {"count": 1}, "elso")
    write_json(str(p), {"count": 1}, "masodik")
    assert json.loads(p.read_text())["generated_at"] == "elso"
    write_json(str(p), {"count": 2}, "harmadik")
    assert json.loads(p.read_text())["generated_at"] == "harmadik"


# --- „Ellenőrizendő” jelölés ----------------------------------------------

def test_ellenorizendo_jeloles_a_megfelelo_mezon(parsed, issues, cards):
    dev = [{"muscle": "m. pectoralis major", "field": "function", "tankonyv": "más", "forras": "tankönyv"}]
    ids = by_id(bc.add_checks([dict(c) for c in cards], issues, parsed, dev))
    assert ids["supraspinatus:insertion"]["check"]                  # B4: csak „karcsont”
    assert "check" not in ids["supraspinatus:origin"]
    assert ids["pectoralis-major:function"]["deviation"]["text"] == "más"
    assert "deviation" not in ids["pectoralis-major:origin"]


def test_izomnev_vesszo_utani_resz_nelkul():
    assert bc.hu_name("Deltaizom (*m. deltoideus*), elülső és oldalsó rostok").split(",")[0] == "Deltaizom"
