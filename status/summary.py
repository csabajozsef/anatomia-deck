"""Rövid Markdown-összefoglaló a GitHub Actions futás oldalára (site/status/status.json alapján)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
st = json.load(open(os.path.join(ROOT, "site", "status", "status.json"), encoding="utf-8"))

print("## Anatómia deck – állapot\n")
print("| Csoport | Átment | Hibás | Kihagyva |\n|---|---|---|---|")
for g, cases in st["tests"].items():
    if cases is None:
        print(f"| {g} | – | – | nem futott |")
        continue
    c = {k: sum(1 for x in cases if x["status"] == k) for k in ("pass", "fail", "skip")}
    print(f"| {g} | {c['pass']} | {c['fail']} | {c['skip']} |")
fails = [(g, x) for g, cs in st["tests"].items() if cs for x in cs if x["status"] == "fail"]
if fails:
    print("\n### Hibás tesztek\n")
    for g, x in fails:
        print(f"- **{g}** · {x['suite']} › {x['name']}: {x['message'][:200]}")
v = st.get("validation")
if v:
    s = v["summary"]
    print(f"\n**Doksi:** {s['error']} hiba, {s['warning']} figyelmeztetés, {s['info']} info.")
print("\n**Terv:** " + " · ".join(f"{p['title']}: {p['done']}/{p['total']}" for p in st["plan"]))
