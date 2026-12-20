#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing, Yandex, Seznam, Naver; not Google) which
ProChuno URLs changed, after Netlify has deployed them.

Run from the repo root after `python3 build.py` (it reads the built sitemap):
  python3 src/indexnow.py --wait-for <commit sha> [--all] [--dry-run]

--wait-for polls https://prochuno.com/version.txt until it shows that commit,
so engines never fetch a page before the deploy is live. --all includes the
installer profiles; otherwise only home, guides, tools and city pages are sent.
The key is public by design: build.py publishes it at /<KEY>.txt.
"""

import argparse
import json
import pathlib
import re
import sys
import time
import urllib.request

KEY = "eea80d835e7d10e8b5fa337788cc9b36"
HOST = "prochuno.com"
SITE = f"https://{HOST}/"
UA = "Mozilla/5.0 (compatible; ProChuno-IndexNow/1.0; +https://prochuno.com)"
ENDPOINT = "https://api.indexnow.org/indexnow"
SITEMAP = pathlib.Path("prochuno-site/sitemap.xml")


def urls(include_profiles):
    locs = re.findall(r"<loc>([^<]+)</loc>", SITEMAP.read_text())
    return [u for u in locs if include_profiles or u.endswith("/installers/index.html") or "/installers/" not in u]


def wait_for(sha, timeout=900, every=20):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            # Cloudflare answers 403 to the default "Python-urllib" user agent.
            req = urllib.request.Request(SITE + "version.txt", headers={"User-Agent": UA, "Cache-Control": "no-cache"})
            with urllib.request.urlopen(req, timeout=20) as r:
                live = r.read().decode().strip()
                if live == sha:
                    return
                print(f"live: {live[:12]}, waiting for {sha[:12]}", flush=True)
        except OSError as e:
            print(f"version.txt: {e}", flush=True)
        time.sleep(every)
    sys.exit(f"Deploy of {sha} not live after {timeout}s; nothing submitted.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-for", metavar="SHA")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    body = {"host": HOST, "key": KEY, "keyLocation": f"{SITE}{KEY}.txt", "urlList": urls(a.all)}
    if a.dry_run:
        print(json.dumps(dict(body, urlList=body["urlList"][:3] + ["…"]), indent=1), len(body["urlList"]), "urls")
        return
    if a.wait_for:
        wait_for(a.wait_for)
    req = urllib.request.Request(ENDPOINT, json.dumps(body).encode(), {"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print("IndexNow", r.status, len(body["urlList"]), "urls")
    except urllib.error.HTTPError as e:
        sys.exit(f"IndexNow rejected the submission: HTTP {e.code} {e.read()[:300]!r}")


if __name__ == "__main__":
    main()
