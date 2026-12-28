"""Letölti a Google Docot Markdownként egy szolgáltatásfiókkal (csak olvasási jog).

Környezeti változók:
  GOOGLE_SA_KEY  – a szolgáltatásfiók JSON-kulcsa (GitHub: Settings › Secrets › Actions)
  DOC_ID         – a doksi azonosítója (GitHub: Settings › Variables › Actions)
A doksit a szolgáltatásfiók e-mail-címével „Megtekintő” joggal meg kell osztani.
A letöltött fájl a .cache/ mappába kerül, ami nincs a tárolóban.
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".cache/doc.md")
    a = ap.parse_args(argv)
    key, doc_id = os.environ.get("GOOGLE_SA_KEY"), os.environ.get("DOC_ID")
    if not key or not doc_id:
        print("Nincs GOOGLE_SA_KEY vagy DOC_ID: a letöltés kimarad.", file=sys.stderr)
        return 2
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession

    creds = service_account.Credentials.from_service_account_info(
        json.loads(key), scopes=["https://www.googleapis.com/auth/drive.readonly"])
    s = AuthorizedSession(creds)
    r = s.get(f"https://www.googleapis.com/drive/v3/files/{doc_id}/export", params={"mimeType": "text/markdown"}, timeout=60)
    if r.status_code != 200:
        print(f"A letöltés nem sikerült: HTTP {r.status_code} {r.text[:300]}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w", encoding="utf-8").write(r.text)
    print(f"Letöltve: {len(r.text)} karakter → {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
