"""Melyik izom ábrája régebbi a beállítófájljánál? A figure.json `cfg` mezője a beállítófájl ujjlenyomata.

python render/stale.py            # az újrarenderelendő izmok, soronként egy
python render/stale.py --stamp    # a jelenlegi ábrák megjelölése naprakésznek
"""
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def fingerprint(path):
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def figure(slug):
    return ROOT / "site" / "frames" / slug / "figure.json"


def stale():
    out = []
    for p in sorted((ROOT / "render" / "muscles").glob("*.json")):
        if "heads" not in json.loads(p.read_text(encoding="utf-8")):
            continue        # biceps-brachii: kézzel beállított, a régi szkripttel készült
        f = figure(p.stem)
        if not f.exists() or json.loads(f.read_text(encoding="utf-8")).get("cfg") != fingerprint(p):
            out.append(p.stem)
    return out


if __name__ == "__main__":
    if "--stamp" in sys.argv:
        for slug in stale():
            f = figure(slug)
            if f.exists():
                d = json.loads(f.read_text(encoding="utf-8"))
                d["cfg"] = fingerprint(ROOT / "render" / "muscles" / f"{slug}.json")
                f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        ready = sorted(p.parent.name for p in (ROOT / "site" / "frames").glob("*/figure.json"))
        (ROOT / "site" / "frames" / "index.json").write_text(json.dumps(ready) + "\n", encoding="utf-8")
    print("\n".join(stale()))
