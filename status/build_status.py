"""Állapotoldal: hogyan áll a fejlesztés, és milyen hibákra futunk.

Bemenet (ami megvan, azt használja):
  reports/pytest.xml, reports/node.xml   – tesztek (JUnit XML)
  data/validation.json                   – a doksi ellenőrzése (az éjszakai szinkron írja)
  data/cards.json                        – a generált kártyák
  render/muscles/*.json                  – 3D-beállítások izmonként
  site/frames/<izom>/                    – a renderelt képkockák
  PLAN.md                                – mérföldkövek (- [x] / - [ ] sorok)
Kimenet: site/status/index.html és site/status/status.json
"""
from __future__ import annotations

import glob
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def p(*a):
    return os.path.join(ROOT, *a)


def junit(path):
    if not os.path.exists(path):
        return None
    root = ET.parse(path).getroot()
    cases = []
    for s in [root]:
        for tc in s.iter("testcase"):
            st = "pass"
            msg = ""
            for k in ("failure", "error"):
                e = tc.find(k)
                if e is not None:
                    st, msg = "fail", (e.get("message") or e.text or "")[:300]
            if tc.find("skipped") is not None:
                st = "skip"
            cases.append({"name": tc.get("name"), "suite": tc.get("classname") or "", "status": st, "message": msg})
    return cases


def plan_progress():
    if not os.path.exists(p("PLAN.md")):
        return []
    phases, cur = [], None
    for line in open(p("PLAN.md"), encoding="utf-8"):
        m = re.match(r"^##\s+(.*)", line)
        if m:
            cur = {"title": m.group(1).strip(), "done": 0, "total": 0, "open": []}
            phases.append(cur)
            continue
        m = re.match(r"^\s*- \[( |x)\]\s+(.*)", line)
        if m and cur:
            cur["total"] += 1
            if m.group(1) == "x":
                cur["done"] += 1
            else:
                cur["open"].append(m.group(2).strip())
    return [ph for ph in phases if ph["total"]]


def coverage(cards):
    muscles = {}
    for c in cards:
        if c.get("muscle"):
            m = muscles.setdefault(c["muscle"], {"level": c.get("level"), "cards": 0})
            m["cards"] += 1
    out = []
    for lat, m in sorted(muscles.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", lat.replace("m. ", "")).strip("-")
        cfg = os.path.exists(p("render", "muscles", f"{slug}.json"))
        frames = len(glob.glob(p("site", "frames", slug, "*.webp")))
        if slug == "biceps-brachii" and not frames:
            frames = len(glob.glob(p("site", "labor", "frames", "shaded-oi", "*.webp")))
        out.append({"muscle": lat, "level": m["level"], "cards": m["cards"], "config": cfg, "frames": frames})
    return out


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def build():
    tests = {"Python": junit(p("reports", "pytest.xml")), "JavaScript": junit(p("reports", "node.xml")),
             "Böngésző": junit(p("reports", "e2e.xml"))}
    val = load(p("data", "validation.json"), None)
    cards = load(p("data", "cards.json"), {"cards": []}).get("cards", [])
    cov = coverage(cards)
    plan = plan_progress()
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    status = {"generated_at": now, "tests": tests, "validation": val, "coverage": cov, "plan": plan, "cards": len(cards)}
    os.makedirs(p("site", "status"), exist_ok=True)
    json.dump(status, open(p("site", "status", "status.json"), "w"), ensure_ascii=False, indent=1)
    open(p("site", "status", "index.html"), "w", encoding="utf-8").write(render(status))
    fails = sum(1 for v in tests.values() if v for c in v if c["status"] == "fail")
    return status, fails


def e(s):
    return html.escape(str(s))


def render(st):
    t_rows, tot = [], {"pass": 0, "fail": 0, "skip": 0}
    for group, cases in st["tests"].items():
        if cases is None:
            t_rows.append(f"<tr><td>{e(group)}</td><td colspan=3 class=mut>nem futott</td></tr>")
            continue
        c = {k: sum(1 for x in cases if x["status"] == k) for k in tot}
        for k in tot:
            tot[k] += c[k]
        t_rows.append(f"<tr><td>{e(group)}</td><td class=ok>{c['pass']}</td><td class={'bad' if c['fail'] else 'mut'}>{c['fail']}</td><td class=mut>{c['skip']}</td></tr>")
    fails = [(g, x) for g, cs in st["tests"].items() if cs for x in cs if x["status"] == "fail"]
    fail_html = "".join(f"<li><b>{e(g)}</b> · {e(x['suite'])} › {e(x['name'])}<br><span class=mut>{e(x['message'])}</span></li>" for g, x in fails) or "<li class=mut>Nincs hibás teszt.</li>"

    v = st["validation"]
    if v:
        s = v["summary"]
        order = {"error": 0, "warning": 1, "info": 2}
        items = sorted(v["issues"], key=lambda i: (order[i["severity"]], i["code"]))
        lab = {"error": "Hiba", "warning": "Figyelmeztetés", "info": "Info"}
        v_html = (f"<p class=big><span class=bad>{s['error']}</span> hiba · <span class=warn>{s['warning']}</span> figyelmeztetés · <span class=mut>{s['info']}</span> info"
                  f" <span class=mut>— {e(v.get('generated_at', ''))}</span></p><table class=stack><thead><tr><th>Szint</th><th>Kód</th><th>Hely</th><th>Leírás</th></tr></thead><tbody>"
                  + "".join(f"<tr class={i['severity']}><td>{lab[i['severity']]}</td><td>{e(i['code'])}</td><td>{e(i['where'])}</td><td>{e(i['message'])}</td></tr>" for i in items)
                  + "</tbody></table>")
    else:
        v_html = "<p class=mut>A doksi ellenőrzése még nem futott (az éjszakai szinkronhoz a Google-kulcs kell).</p>"

    plan_html = "".join(
        f"<div class=ph><div class=pt><b>{e(ph['title'])}</b><span>{ph['done']}/{ph['total']}</span></div>"
        f"<div class=bar><i style='width:{round(100 * ph['done'] / ph['total'])}%'></i></div>"
        + (f"<details><summary>{len(ph['open'])} nyitott</summary><ul>" + "".join(f"<li>{e(o)}</li>" for o in ph["open"]) + "</ul></details>" if ph["open"] else "")
        + "</div>" for ph in st["plan"]) or "<p class=mut>Nincs PLAN.md.</p>"

    cov = st["coverage"]
    lvl = {"core": "alap", "mid": "◆ középső", "low": "kiegészítő"}
    done3d = sum(1 for c in cov if c["frames"])
    cov_html = (f"<p class=big>{done3d} / {len(cov)} izom kész 3D-ben · {st['cards']} kártya</p><table class=stack><thead><tr><th>Izom</th><th>Szint</th><th>Kártya</th><th>3D-beállítás</th><th>Képkocka</th></tr></thead><tbody>"
                + "".join(f"<tr><td>{e(c['muscle'])}</td><td>{lvl.get(c['level'], c['level'])}</td><td>{c['cards']}</td><td>{'✓' if c['config'] else '–'}</td><td class={'ok' if c['frames'] else 'mut'}>{c['frames'] or '–'}</td></tr>" for c in cov)
                + "</tbody></table>") if cov else "<p class=mut>Még nincsenek generált kártyák (a doksi hibáinak átnézése után készülnek el).</p>"

    return f"""<!DOCTYPE html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anatómia deck – állapot</title><meta name="robots" content="noindex">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f4f5f3,#111315);--card:light-dark(#fff,#1b1e21);--ink:light-dark(#15181b,#eceef0);--mut:light-dark(#5b636b,#a3abb3);--line:light-dark(#dfe2df,#2e3337)}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:1100px;margin:0 auto;padding:20px 16px 60px}}h1{{font-size:34px;margin:0 0 4px}}h2{{font-size:22px;margin:32px 0 10px}}
section{{background:var(--card);border-radius:16px;padding:16px 18px;margin-top:14px}}
table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}}
.ok{{color:light-dark(#11734b,#5fd39b)}}.bad{{color:light-dark(#b3261e,#ff8a80);font-weight:700}}.warn{{color:light-dark(#8a5a00,#f3cf7c);font-weight:700}}.mut{{color:var(--mut)}}
tr.error td:first-child{{color:light-dark(#b3261e,#ff8a80);font-weight:700}}tr.warning td:first-child{{color:light-dark(#8a5a00,#f3cf7c)}}
.big{{font-size:18px;margin:0 0 10px}}.ph{{margin:10px 0 16px}}.pt{{display:flex;justify-content:space-between}}.bar{{height:10px;background:var(--line);border-radius:6px;overflow:hidden;margin-top:6px}}.bar i{{display:block;height:100%;background:#c64536}}
.wrapt{{overflow-x:auto}}a{{color:inherit}}
@media(max-width:640px){{.stack thead{{display:none}}.stack tr{{display:grid;padding:8px 0;border-bottom:1px solid var(--line)}}.stack td{{border:0;padding:2px 0}}}}
</style></head><body><main>
<h1>Anatómia deck – állapot</h1><p class=mut>Frissítve: {e(st['generated_at'])} (UTC) · <a href="../">Deck</a> · <a href="../labor/">Kártyalabor</a> · <a href="status.json">status.json</a></p>
<h2>Tesztek</h2><section><p class=big><span class=ok>{tot['pass']} átment</span> · <span class={'bad' if tot['fail'] else 'mut'}>{tot['fail']} hibás</span> · <span class=mut>{tot['skip']} kihagyva</span></p>
<div class=wrapt><table><thead><tr><th>Csoport</th><th>Átment</th><th>Hibás</th><th>Kihagyva</th></tr></thead><tbody>{''.join(t_rows)}</tbody></table></div><ul>{fail_html}</ul></section>
<h2>Fejlesztés a terv szerint</h2><section>{plan_html}</section>
<h2>A doksi ellenőrzése</h2><section class=wrapt>{v_html}</section>
<h2>Izmok és 3D-s ábrák</h2><section class=wrapt>{cov_html}</section>
</main></body></html>"""


if __name__ == "__main__":
    st, fails = build()
    print(json.dumps({"tests_failed": fails, "cards": st["cards"], "validation": (st["validation"] or {}).get("summary")}, ensure_ascii=False))
    sys.exit(0)
