"""A 3D-s ábrák: a kész figure.json-ok épsége, a beállítófájlok, és az izom alakváltása (numpy/scipy kell hozzá)."""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FRAMES = ROOT / "site" / "frames"
READY = json.loads((FRAMES / "index.json").read_text(encoding="utf-8"))
CARDS = json.loads((ROOT / "data" / "cards.json").read_text(encoding="utf-8"))["cards"]
sys.path.insert(0, str(ROOT / "render"))


def test_minden_izomkartyanak_van_abraja():
    slugs = {c["id"].split(":")[0] for c in CARDS if c["type"] in ("origin", "insertion", "function")}
    assert slugs <= set(READY), slugs - set(READY)


@pytest.mark.parametrize("slug", READY)
def test_figure_json_ep(slug):
    d = json.loads((FRAMES / slug / "figure.json").read_text(encoding="utf-8"))
    n = d["n"]
    assert (n == 1) == bool(d.get("static"))
    assert (FRAMES / slug / "bare.webp").exists()
    assert sorted(p.name for p in (FRAMES / slug).glob("f*.webp")) == [f"f{i:02d}.webp" for i in range(n)]
    assert d["origin"] and d["insertion"] and d["parts"]
    for g in d["origin"] + d["insertion"]:
        assert g["hu"] and g["la"] and len(g["pts"]) in (1, n)
        assert all(0 <= v <= d["res"] for p in g["pts"] for v in p), f"{g['hu']}: a jelölő kilóg a képből"
    for l in d["labels"]:
        assert l["hu"] and l["la"] and len(l["pts"]) in (1, n)
    if n > 1:
        assert d["motion"]
        assert any(len(g["pts"]) > 1 for g in d["insertion"] + d["origin"]), "a mozgásnál legalább az egyik végnek mozognia kell"


@pytest.mark.parametrize("path", sorted((ROOT / "render" / "muscles").glob("*.json")), ids=lambda p: p.stem)
def test_beallitofajl(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    if path.stem == "biceps-brachii":
        return      # az első, kézzel beállított izom a régi mezőkészlettel
    assert d.get("static") or (d["motion"] and d["motion_hu"])
    for h in d["heads"]:
        assert h["models"] and h["origin"] and h["insertion"]
        if h.get("marker", True):
            assert all(h[k] for k in ("org_hu", "org_la", "ins_hu", "ins_la"))


def rod():
    """Két „csont” (gömb) között függőleges cső: a legegyszerűbb izom."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    k, m = 16, 41
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    V = np.array([[8 * np.cos(t), 8 * np.sin(t), z] for z in np.linspace(0, 200, m) for t in a])
    F = [q for i in range(m - 1) for j in range(k) for q in (
        [i * k + j, i * k + (j + 1) % k, (i + 1) * k + j], [i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j])]
    F = np.array(F)
    cap = lambda z: (np.array([[x, y, z] for x in range(-12, 13, 3) for y in range(-12, 13, 3)], float))
    tri = np.array([q for i in range(8) for j in range(8) for q in ([i * 9 + j, i * 9 + 9 + j, i * 9 + j + 1], [i * 9 + j + 1, i * 9 + 9 + j, i * 9 + j + 10])])
    from deform import Bone, Muscle
    bones = {"fent": Bone(cap(202.0), tri), "lent": Bone(cap(-2.0), tri)}
    return np, V, Muscle(V, F, bones, ["fent"], ["lent"], tol=4)


def test_izom_nyugalomban_valtozatlan_es_a_vegei_a_csonttal_mennek():
    np, V, mu = rod()
    I = np.eye(4)
    assert np.abs(mu.pose({"fent": I, "lent": I}) - V).max() < 1.0
    up = np.eye(4); up[2, 3] = 40          # a tapadás 40 mm-t közelít az eredéshez
    X = mu.pose({"fent": I, "lent": up})
    assert np.abs(X[mu.origin] - V[mu.origin]).max() < 1.0
    assert np.abs(X[mu.insertion] - V[mu.insertion] - [0, 0, 40]).max() < 1.0
    r = lambda P: np.hypot(P[:, 0], P[:, 1])[np.abs(V[:, 2] - 100) < 6].mean()
    assert r(X) > r(V) * 1.02, "a rövidülő izomnak vastagodnia kell"
