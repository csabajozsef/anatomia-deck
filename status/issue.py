"""A doksi hibáiról egy GitHub-hibajegyet tart naprakészen (gh CLI-vel, a futás tokenjével).
Ha nincs hiba, a jegyet lezárja. Egy jegy van, mindig ugyanaz a címe."""
import json
import os
import subprocess

TITLE = "Doksi-ellenőrzés: hibák a táblákban"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v = json.load(open(os.path.join(ROOT, "data", "validation.json"), encoding="utf-8"))
errs = [i for i in v["issues"] if i["severity"] == "error"]
warns = [i for i in v["issues"] if i["severity"] == "warning"]


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True)


found = gh("issue", "list", "--state", "open", "--search", f'"{TITLE}" in:title', "--json", "number", "-q", ".[0].number").stdout.strip()

if not errs and not warns:
    if found:
        gh("issue", "close", found, "--comment", "Az éjszakai ellenőrzés nem talált hibát. ✔")
    raise SystemExit(0)

body = [f"Az éjszakai ellenőrzés ({v['generated_at']}) eredménye. A hibás sorok nem kerülnek át a deckbe, a korábbi változatuk marad.\n"]
for title, items in (("Hibák", errs), ("Figyelmeztetések", warns)):
    if items:
        body.append(f"### {title}\n")
        body += [f"- [ ] **{i['code']}** · {i['where']}: {i['message']}" for i in items]
        body.append("")
body.append("A részletek és a javasolt javítások: projekt, „Doksi hibalista – kártyagyártás előtt”.")
text = "\n".join(body)
if found:
    gh("issue", "edit", found, "--body", text)
else:
    gh("issue", "create", "--title", TITLE, "--body", text)
