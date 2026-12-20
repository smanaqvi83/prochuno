#!/usr/bin/env python3
"""Check static HTML link integrity and crawl reachability after `python3 build.py`.

1. Every local href, src and data-src across generated HTML files resolves to a
   real file in prochuno-site/.
2. Starting from prochuno-site/index.html and following only plain <a href>
   links (no JavaScript), every <loc> URL in prochuno-site/sitemap.xml is
   reachable, and no noindexed page appears in sitemap.xml.

Run: python3 src/reach.check.py
"""

from collections import deque
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE_DIR = ROOT / "prochuno-site"
ORIGIN = "https://prochuno.com/"


def resolve_local(page_path, raw_ref):
    ref = raw_ref.split("#", 1)[0].split("?", 1)[0].strip()
    if not ref or ref.startswith(("mailto:", "tel:", "data:", "javascript:")):
        return None
    if ref.startswith(("http://", "https://")):
        if not ref.startswith(ORIGIN):
            return None
        ref = "/" + ref[len(ORIGIN):]
    if ref == "/":
        return SITE_DIR / "index.html"
    target = (SITE_DIR / ref.lstrip("/")) if ref.startswith("/") else (page_path.parent / ref).resolve()
    if target.is_dir():
        target = target / "index.html"
    return target


def rel_url(path):
    rel = path.resolve().relative_to(SITE_DIR.resolve()).as_posix()
    return ORIGIN if rel == "index.html" else ORIGIN + rel


def main():
    assert (SITE_DIR / "index.html").exists(), "Run python3 build.py first"
    smap_text = (SITE_DIR / "sitemap.xml").read_text(encoding="utf-8")
    sitemap_urls = set(re.findall(r"<loc>([^<]+)</loc>", smap_text))
    assert sitemap_urls, "sitemap.xml has no <loc> entries"

    html_files = sorted(SITE_DIR.rglob("*.html"))
    broken = []
    adj = {}

    for f in html_files:
        txt = f.read_text(encoding="utf-8")
        u = rel_url(f)
        if re.search(r'<meta[^>]+name="robots"[^>]+noindex', txt):
            assert u not in sitemap_urls, f"noindexed page in sitemap.xml: {u}"
        # Strip inline <script> blocks so JS string fragments are not misread as HTML attributes.
        html_only = re.sub(r"<script\b[^>]*>.*?</script>", "", txt, flags=re.S | re.I)
        for m in re.finditer(r'\b(?:href|src|data-src)="([^"]+)"', html_only):
            target = resolve_local(f, m.group(1))
            if target is not None and not target.exists():
                broken.append((f.relative_to(SITE_DIR).as_posix(), m.group(1)))
        links = set()
        for m in re.finditer(r'<a\b[^>]*\bhref="([^"]+)"', html_only, flags=re.I):
            target = resolve_local(f, m.group(1))
            if target is not None and target.exists() and target.suffix == ".html":
                links.add(rel_url(target))
        adj[u] = links

    assert not broken, f"Broken local references ({len(broken)}): {broken[:10]}"

    seen = {ORIGIN}
    queue = deque([ORIGIN])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

    unreachable = sorted(sitemap_urls - seen)
    assert not unreachable, (
        f"{len(unreachable)} sitemap URLs unreachable from / without JS; "
        f"first 10: {unreachable[:10]}"
    )
    print(f"reach.check.py: {len(sitemap_urls)} sitemap URLs reachable from /, 0 broken refs across {len(html_files)} pages")


if __name__ == "__main__":
    main()
