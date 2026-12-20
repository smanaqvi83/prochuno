#!/usr/bin/env python3
"""Run: python3 src/winter-build.check.py

Integration checks for the winter solar scope. Run `python3 build.py` first:
missing generated pages fail here rather than being skipped. The service
evidence validator is tested with local fixtures without modifying the real
registry in src/winter-services.json.
"""

import datetime
import glob
import html
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "prochuno-site")
SITE = "https://prochuno.com/"
WA = "923254967648"
WINTER_PAGES = {
    "winter-solar-calculator.html": "calculator",
    "solar-water-heaters-pakistan.html": "guide",
    "solar-panel-cleaning-pakistan.html": "guide",
}


def load_hyphen_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "src", filename))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Register first so winter.py's `from winter_services import ...` resolves.
ws = load_hyphen_module("winter_services", "winter-services.py")
winter = load_hyphen_module("winter", "winter.py")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def json_ld(doc):
    nodes = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S):
        nodes.append(json.loads(block))
    return nodes


def graph_node(nodes, typ):
    for node in nodes:
        for item in node.get("@graph", [node]):
            if item.get("@type") == typ:
                return item
    return None


def faq_visible(doc):
    out = []
    for m in re.finditer(
            r'<details class="faq winter-faq"><summary>(.*?)</summary>\s*'
            r'<p class="aeo-summary">(.*?)</p></details>', doc, re.S):
        out.append((html.unescape(m.group(1)), html.unescape(m.group(2))))
    return out


def words(text):
    return len(re.findall(r"\S+", text))


def main():
    # --- 1. generated pages must exist (stale/missing builds fail) ----------
    for name in WINTER_PAGES:
        path = os.path.join(OUT, name)
        assert os.path.exists(path), f"missing {name}; run python3 build.py before this check"
    home = read(os.path.join(OUT, "index.html"))

    # --- 2. per-page title, canonical, forms, tables, FAQ and schema parity --
    for name, kind in WINTER_PAGES.items():
        doc = read(os.path.join(OUT, name))
        canon = SITE + name
        assert "<title>" in doc and "</title>" in doc, f"{name}: no title"
        assert f'<link rel="canonical" href="{canon}">' in doc, f"{name}: self-canonical missing"
        assert "<form" in doc, f"{name}: no static form"
        assert "<table" in doc, f"{name}: no static table"
        assert "<details class=\"faq winter-faq\">" in doc, f"{name}: no visible FAQ"

        visible = faq_visible(doc)
        assert len(visible) == 5, f"{name}: expected 5 visible FAQs, found {len(visible)}"
        for q, a in visible:
            n = words(a)
            assert 40 <= n <= 55, f"{name}: FAQ answer {n} words (need 40-55): {q}"

        nodes = json_ld(doc)
        faq = graph_node(nodes, "FAQPage")
        assert faq, f"{name}: FAQPage schema missing"
        schema_qa = [(x["name"], x["acceptedAnswer"]["text"]) for x in faq["mainEntity"]]
        assert schema_qa == visible, f"{name}: FAQ visible/schema parity mismatch"

        for typ in ("Organization", "WebPage", "BreadcrumbList", "ItemList"):
            assert graph_node(nodes, typ), f"{name}: {typ} missing from graph"
        org = graph_node(nodes, "Organization")
        assert org["@id"] == SITE + "#organization", f"{name}: organization @id wrong"
        web = graph_node(nodes, "WebPage")
        assert web["publisher"]["@id"] == SITE + "#organization", f"{name}: publisher @id wrong"
        assert web["@id"] == canon + "#webpage", f"{name}: webpage @id wrong"
        if not ws.evidence_count(ws.load(os.path.join(ROOT, "src", "winter-services.json"))):
            assert not graph_node(nodes, "Service"), f"{name}: Service entity with no evidenced provider"

        assert "NaN" not in doc and "Infinity" not in doc, f"{name}: NaN/Infinity in output"
        # every WhatsApp link on the page uses the one reconfirmed number
        for link in re.findall(r'https://wa\.me/([0-9]+)', doc):
            assert link == WA, f"{name}: unexpected WhatsApp number {link}"

    calc = read(os.path.join(OUT, "winter-solar-calculator.html"))
    assert graph_node(json_ld(calc), "SoftwareApplication"), "calculator: SoftwareApplication missing"
    assert calc.count('data-winter-panel="') == 3, "calculator: expected three modes"
    assert 'id="winter-calc-data"' in calc, "calculator: full data script missing"
    for fid in ("wc-form-generation", "wc-form-heating", "wc-form-water"):
        assert fid in calc, f"calculator: missing form {fid}"

    # --- 3. home widget, reduced data, city links ---------------------------
    assert "data-winter-widget" in home, "home: winter widget missing"
    assert 'id="winter-home-data"' in home, "home: reduced widget data missing"
    assert 'id="winter-calc-data"' not in home, "home: must not embed the full calculator data"
    home_data = json.loads(re.search(r'<script type="application/json" id="winter-home-data">(.*?)</script>', home, re.S).group(1))
    for cname, entry in home_data["cities"].items():
        for tilt in ("standard", "winter"):
            months = [m["month"] for m in entry[tilt]["months"]]
            assert months == [11, 12, 1], f"home data {cname}/{tilt}: expected only Nov,Dec,Jan, got {months}"
    calc_data = json.loads(re.search(r'<script type="application/json" id="winter-calc-data">(.*?)</script>', calc, re.S).group(1))
    for cname, entry in calc_data["cities"].items():
        assert len(entry["winter"]["months"]) == 12, f"calc data {cname}: expected 12 months"
    assert "NaN" not in home and "Infinity" not in home, "home: NaN/Infinity in output"

    # City pages exist only for cities with enough valid installers (PAGE_MIN_VALID in build.py),
    # so the expected set is whatever the home page links to; every link must have its page.
    city_files = sorted(glob.glob(os.path.join(OUT, "solar-installers-*.html")))
    n_cities = len(city_files)
    assert n_cities >= 5, f"expected the main city pages, found {n_cities}"
    for path in city_files:
        doc = read(path)
        assert "winter-solar-calculator.html" in doc, f"{os.path.basename(path)}: no winter contextual link"
    home_city_links = set(re.findall(r'href="(solar-installers-[a-z0-9-]+\.html)"', home))
    assert home_city_links == {os.path.basename(f) for f in city_files}, "home: city links and city pages differ"

    # --- 4. sitemap has exactly the three new pages -------------------------
    sm = read(os.path.join(OUT, "sitemap.xml"))
    for name in WINTER_PAGES:
        assert sm.count(SITE + name) >= 1, f"sitemap: missing {name}"
    assert sm.count("winter-solar-calculator.html") == 1, "sitemap: calculator listed more than once"
    assert "winter-solar-calculator.html" in read(os.path.join(OUT, "llms.txt")), "llms.txt: calculator not listed"

    # --- 5. zero unverified winter badges -----------------------------------
    registry = ws.load(os.path.join(ROOT, "src", "winter-services.json"))
    expected_badges = ws.evidence_count(registry)
    if not expected_badges:
        assert 'id="winter-inventory-note"' in home, "empty winter inventory should be stated on home"
        assert '<optgroup label="Winter services' not in home, "empty winter filters must not be offered"
        assert "No winter-specific product or service provider has been verified" in home
        assert "No winter-specific product or service provider has been verified" in calc
        assert "No provider for solar thermal / water heating has been verified" in read(
            os.path.join(OUT, "solar-water-heaters-pakistan.html"))
        assert "No provider for solar panel cleaning has been verified" in read(
            os.path.join(OUT, "solar-panel-cleaning-pakistan.html"))
    else:
        assert "Winter services (website evidence)" in home
        assert "Check each listing’s certificate date" in home
        for slug, entries in registry.items():
            profile = read(os.path.join(OUT, "installers", f"{slug}.html"))
            assert "Winter-relevant services" in profile, f"{slug}: evidence section missing"
            assert "not proof of current PPIB certification" in profile
            for entry in entries:
                assert html.escape(entry["source_url"], quote=True) in profile, (
                    f"{slug}: exact company source not linked")
                assert ws.KNOWN_SERVICES[entry["service"]] in profile, f"{slug}: service label missing"
    badges = 0
    # One badge per evidence row across the full directory payload, and across
    # city pages (from each city's lazy payload when compact, else inline HTML)
    # plus non-home/non-city HTML pages.
    home_ref = re.search(r'data-src="(assets/home-installers-[0-9a-f]+\.json)"', home)
    assert home_ref, "home: missing data-src payload"
    home_payload = json.loads(read(os.path.join(OUT, home_ref.group(1))))
    home_badges = sum(r["html"].count('class="wsvc-badge"') for r in home_payload["records"])
    assert home_badges == expected_badges, f"home payload has {home_badges} winter badges for {expected_badges} evidence rows"
    for path in glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True):
        base = os.path.basename(path)
        if base == "index.html" and os.path.dirname(path) == OUT.rstrip("/"):
            continue
        doc = read(path)
        city_ref = re.search(r'data-src="(assets/solar-installers-[a-z0-9-]+-[0-9a-f]+\.json)"', doc)
        if city_ref:
            cp = json.loads(read(os.path.join(OUT, city_ref.group(1))))
            badges += sum(r["html"].count('class="wsvc-badge"') for r in cp["records"])
        else:
            badges += doc.count('class="wsvc-badge"')
    assert badges == expected_badges, f"found {badges} winter badges for {expected_badges} evidence rows"
    # scan every generated HTML once for NaN/Infinity tokens
    for path in glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True):
        doc = read(path)
        assert ">NaN<" not in doc and ">Infinity<" not in doc, f"NaN/Infinity in {path}"

    # --- 6. evidence validator fixtures (never touches the real registry) ---
    rec = lambda slug, web: {"slug": slug, "web": web}
    records = [rec("nova-solar", "https://www.nova.pk"), rec("plain-co", "")]
    valid = {"nova-solar": [{"service": "thermal", "source_url": "https://nova.pk/services",
                             "checked_on": "2026-10-14"}]}
    assert ws.validate(valid, records) == {"nova-solar": ["thermal"]}
    assert ws.evidence_count({"nova-solar": valid["nova-solar"] * 2}) == 1
    assert ws.validate({}, records) == {}
    schema_ctx = {"site": SITE, "winter_counts": {"thermal": 0}}
    assert winter._service(SITE, schema_ctx, "thermal", "Solar thermal", "Example") is None
    schema_ctx["winter_counts"]["thermal"] = 1
    assert winter._service(SITE, schema_ctx, "thermal", "Solar thermal", "Example")["@type"] == "Service"

    def must_raise(bad, records_=records, label=""):
        try:
            ws.validate(bad, records_)
        except ValueError:
            return
        raise AssertionError(f"validator accepted invalid evidence: {label}")

    must_raise({"unknown-co": valid["nova-solar"]}, label="unknown slug")
    must_raise({"nova-solar": [{"service": "smog", "source_url": "https://nova.pk/x", "checked_on": "2026-10-14"}]}, label="unknown service")
    must_raise({"nova-solar": [{"service": "thermal", "source_url": "http://nova.pk/x", "checked_on": "2026-10-14"}]}, label="http url")
    must_raise({"nova-solar": [{"service": "thermal", "source_url": "https://evil.example/x", "checked_on": "2026-10-14"}]}, label="domain mismatch")
    must_raise({"nova-solar": [{"service": "thermal", "source_url": "https://nova.pk/x", "checked_on": "14-10-2026"}]}, label="bad date")
    must_raise({"plain-co": [{"service": "thermal", "source_url": "https://plain.pk/x", "checked_on": "2026-10-14"}]}, label="record has no website")
    must_raise({"nova-solar": {"service": "thermal"}}, label="not a list")

    print("winter-build ok: 3 pages, 5 FAQs each, parity, %d winter badges, %d city pages, sitemap+llms" % (badges, n_cities))


if __name__ == "__main__":
    main()
