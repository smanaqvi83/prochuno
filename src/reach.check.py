"""Every sitemap URL must be reachable from the home page by plain HTML links, without JavaScript.

Search engines find pages by following links; the home page and city pages load most installer
cards with JavaScript, so profiles rely on installers/index.html (all installers, A to Z by city).
Run after `python3 build.py`:  python3 src/reach.check.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1] / "prochuno-site"
SITE = "https://prochuno.com/"


def links(page):
    s = re.sub(r"<script.*?</script>", "", page.read_text(), flags=re.S)
    out = set()
    for h in re.findall(r'href="([^"#?]+\.html)"', s):
        if h.startswith("http"):
            if not h.startswith(SITE):
                continue
            t = ROOT / h[len(SITE):]
        elif h.startswith("/"):
            t = ROOT / h[1:]
        else:
            t = page.parent / h
        t = t.resolve()
        if t.is_file():
            out.add(t)
    return out


def main():
    home = (ROOT / "index.html").resolve()
    seen, queue = {home}, [home]
    while queue:
        for t in links(queue.pop()):
            if t not in seen:
                seen.add(t)
                queue.append(t)
    locs = re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text())
    pages = [(ROOT / (u[len(SITE):] or "index.html")).resolve() for u in locs]
    missing = [str(p.relative_to(ROOT)) for p in pages if p not in seen]
    if missing:
        print(f"{len(missing)} of {len(pages)} sitemap URLs unreachable from / without JavaScript, e.g. {missing[:5]}")
        sys.exit(1)
    print(f"reach checks passed: all {len(pages)} sitemap URLs reachable from /")


main()
