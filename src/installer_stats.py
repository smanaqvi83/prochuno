"""Registry statistics page: guides/certified-solar-installers-pakistan-statistics.html.

Counts of PPIB certified-list records by status, category, province, city and
printed validity year. Every figure is computed from src/data.json at build
time with the same Valid/Lapsed rule as the rest of the site (the caller sets
r['status']), so nothing here is typed by hand and the page moves with the
nightly rebuild.

Call build_page(ctx) from build.py. summarize() is pure and covered by
src/installer_stats.check.py.
"""

import datetime
import html
from collections import Counter

FNAME = "guides/certified-solar-installers-pakistan-statistics.html"
CATS = ("C-1", "C-2", "C-3")
CAT_LIMIT = {"C-1": "Any size, including above 500 kW", "C-2": "Up to 500 kW", "C-3": "Up to 250 kW"}

E = lambda t: html.escape(str(t), quote=True)


def pct(part, whole):
    return f"{round(100 * part / whole)}%" if whole else "n/a"


def summarize(recs, today):
    """Counts only; r['status'] ('current' / 'historical') is set by build.py."""
    cur = [r for r in recs if r["status"] == "current"]
    days_left = [(datetime.date.fromisoformat(r["valid"]) - today).days for r in cur]
    return {
        "n": len(recs),
        "valid": len(cur),
        "cat": {c: (sum(r["cat"] == c for r in recs), sum(r["cat"] == c for r in cur)) for c in CATS},
        "province": _pairs(recs, cur, "province"),
        "city": _pairs(recs, cur, "city"),
        "year": sorted(Counter(r["valid"][:4] for r in recs).items()),
        "top_date": Counter(r["valid"] for r in cur).most_common(1)[0] if cur else None,
        "expiring_30": sum(d <= 30 for d in days_left),
        "expiring_90": sum(d <= 90 for d in days_left),
    }


def _pairs(recs, cur, key):
    """[(name, listed, valid)] sorted by listed, then name."""
    listed, valid = Counter(r[key] for r in recs), Counter(r[key] for r in cur)
    return sorted(((k, n, valid.get(k, 0)) for k, n in listed.items()), key=lambda t: (-t[1], t[0]))


def _table(caption, label, head, rows):
    body = "".join(
        f'<tr><th scope="row">{name}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
        for name, *cells in rows)
    cols = "".join(f'<th scope="col">{h}</th>' for h in head)
    return (f'<div class="table-scroll" role="region" aria-label="{E(label)}" tabindex="0">'
            f'<table class="guide-table"><caption>{caption}</caption>'
            f"<thead><tr>{cols}</tr></thead><tbody>{body}</tbody></table></div>")


def build_page(ctx):
    site, today, fdate = ctx["site"], ctx["today"], ctx["fdate"]
    recs, city_url, latest = ctx["recs"], ctx["city_url"], ctx["latest_list"]
    s = summarize(recs, today)
    n, valid = s["n"], s["valid"]
    lapsed = n - valid
    asof = fdate(today.isoformat())
    canonical = site + FNAME
    list_dates = sorted(set(latest.values()))
    lists_txt = ("all dated " + fdate(list_dates[0]) if len(list_dates) == 1
                 else ", ".join(f"{c} dated {fdate(latest[c])}" for c in CATS))
    older = sum(r["listdate"] != latest[r["cat"]] for r in recs)
    cities = s["city"]
    top3 = cities[:3]
    top3_n = sum(c[1] for c in top3)
    top3_names = ", ".join(c[0] for c in top3[:-1]) + " and " + top3[-1][0]

    title = "Certified Solar Installers in Pakistan by City | ProChuno"       # under ~60 chars
    description = (f"{n} companies are on PPIB's certified solar installer lists; {valid} ({pct(valid, n)}) have a "
                   f"current validity date as of {asof}. By city, province and category.")  # keep to ~155 chars

    cat_rows = [(c, CAT_LIMIT[c], a, b, pct(b, a)) for c, (a, b) in s["cat"].items()]
    cat_rows.append(("All categories", "", n, valid, pct(valid, n)))
    prov_rows = [(E(p), a, b, pct(b, a)) for p, a, b in s["province"]]
    city_rows = []
    for c, a, b in cities:
        url = city_url(c)
        name = f'<a href="../{url}">{E(c)}</a>' if url else E(c)
        city_rows.append((name, a, b, pct(b, a)))
    year_rows = [(y, k) for y, k in s["year"]]

    top_date = ""
    if s["top_date"]:
        d, k = s["top_date"]
        top_date = (f" The most common printed date among valid certificates is {fdate(d)}, on {k} of them "
                    f"({pct(k, valid)}), so many will need renewing at the same time.")

    c1, c2, c3 = (s["cat"][c][0] for c in CATS)
    top = cities[0]
    # Visible questions with the answer directly under each heading (plan §7); no FAQPage markup.
    faq = [
        ("How many certified solar installers are there in Pakistan?",
         f"{n} companies are on PPIB&rsquo;s certified installer lists. As of {asof}, {valid} of them ({pct(valid, n)}) "
         f"have a printed validity date that has not passed."),
        ("Which city has the most certified solar installers?",
         f"{E(top[0])}, with {top[1]} listed companies, {top[2]} of them with a validity date still ahead. "
         + " ".join(f"{E(c)} has {a} ({b} valid)." for c, a, b in cities[1:3])),
        ("How many installers are in each certificate category?",
         f"{c1} are C-1 (any system size), {c2} are C-2 (up to 500 kW) and {c3} are C-3 (up to 250 kW)."),
        ("Does a passed validity date mean a company is not certified?",
         "No. It means the date printed on the list has passed. Companies renew, and a renewal appears here only "
         "when PPIB publishes a new list, so ask the company for its current certificate."),
        ("Where do these numbers come from?",
         f"From PPIB&rsquo;s published lists of installers certified under the AEDB (Certification) Regulations, 2021 "
         f"({lists_txt}). ProChuno counts the records; it does not certify or inspect companies."),
    ]
    faq_html = "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in faq)

    cite = (f"ProChuno analysis of PPIB certified installer lists (C-1, C-2 and C-3, {lists_txt}), "
            f"as of {asof}. {canonical}")

    inner = f"""<p class="crumb"><a href="/">Home</a> / Certified installer numbers</p>
<header class="phead">
<h1>How many certified solar installers are there in Pakistan?</h1>
<p class="note">Counts from the PPIB certified installer lists, by status, category, province and city. Figures as of {asof}; they are recalculated every night as validity dates pass.</p>
</header>
<div class="guide">
<section class="guide-answer" aria-labelledby="st-answer-h">
<h2 id="st-answer-h">The short answer</h2>
<p><strong>{n} companies</strong> appear on the Private Power and Infrastructure Board (PPIB) lists of solar installers certified under the AEDB (Certification) Regulations, 2021. As of {asof}, <strong>{valid} of them ({pct(valid, n)})</strong> have a printed validity date that has not passed. For the other {lapsed} ({pct(lapsed, n)}) the printed date has passed.</p>
<p>The installers are spread over {len(cities)} cities, but {top3_names} hold {top3_n} of the {n} listings ({pct(top3_n, n)}).</p>
<p class="worksheet-caveat" role="note">A passed date does not prove a company is uncertified. Companies renew, and a renewal shows up here only when PPIB publishes a new list. PPIB is the authority; always ask a company for its current certificate.</p>
</section>

<section aria-labelledby="st-cat-h">
<h2 id="st-cat-h">By certificate category</h2>
<p>The category sets the largest system a company is certified to install.</p>
{_table("Listings by PPIB certificate category", "Listings by certificate category",
        ["Category", "Certified system size", "Listed", "Valid date", "Share valid"], cat_rows)}
</section>

<section aria-labelledby="st-prov-h">
<h2 id="st-prov-h">By province</h2>
<p>A company is counted under the city of its registered address on the list. Many are certified to work in other provinces too, so these numbers show where installers are based, not where they will install.</p>
{_table("Listings by province or territory of the registered address", "Listings by province",
        ["Province or territory", "Listed", "Valid date", "Share valid"], prov_rows)}
</section>

<section aria-labelledby="st-city-h">
<h2 id="st-city-h">By city</h2>
<p>All {len(cities)} cities with at least one listed installer. Linked cities have their own page with every listing.</p>
{_table("Listings by city of the registered address", "Listings by city",
        ["City", "Listed", "Valid date", "Share valid"], city_rows)}
</section>

<section aria-labelledby="st-exp-h">
<h2 id="st-exp-h">When certificates run out</h2>
<p>Of the {valid} certificates with a date still ahead, {s["expiring_30"]} pass their printed date within 30 days of {asof} and {s["expiring_90"]} within 90 days.{top_date}</p>
{_table("All listings by the year of the printed validity date", "Listings by validity year",
        ["Year of printed validity date", "Listings"], year_rows)}
</section>

<section aria-labelledby="st-method-h">
<h2 id="st-method-h">How these numbers are made</h2>
<ul class="checks">
<li><strong>Source.</strong> PPIB&rsquo;s published lists of certified installers for categories C-1, C-2 and C-3, {lists_txt}, imported on {fdate(ctx["data_date"].isoformat())}.{f" {older} listings come from an earlier list and are not on the newest one for their category." if older else ""}</li>
<li><strong>Valid date.</strong> The validity date printed on the list is on or after {asof}. Nothing else is checked: ProChuno does not inspect companies or their work.</li>
<li><strong>City and province.</strong> Taken from the registered address only. A company with branches is counted once, at its head office.</li>
<li><strong>What is not counted.</strong> Installers that are not on the PPIB lists, and renewals PPIB has not yet published.</li>
</ul>
<p>The <a href="../methodology.html">methodology page</a> has the full detail. Look up any single company in the <a href="../tools/installer-certificate-check.html">certificate check</a> or the <a href="/#installers">directory</a>.</p>
</section>

<section aria-labelledby="st-faq-h">
<h2 id="st-faq-h">Common questions</h2>
{faq_html}
</section>

<section aria-labelledby="st-cite-h">
<h2 id="st-cite-h">Using these figures</h2>
<p>You may quote these numbers with a link to this page. Because they change as dates pass, give the date with the figure.</p>
<p class="worksheet-caveat" role="note">Suggested credit: {E(cite)}</p>
<p>Questions or a correction: <a href="mailto:info@prochuno.com">info@prochuno.com</a>.</p>
</section>

<section class="guide-sources" aria-labelledby="st-sources-h">
<h2 id="st-sources-h">Sources</h2>
<ul class="srclist">
<li><a href="{ctx["ppib_folder"]}" target="_blank" rel="noopener">PPIB certified installer lists</a> (C-1, C-2 and C-3).</li>
<li><a href="https://www.ppib.gov.pk/Netmetering/AEDB_Certification_Regulations_2021.pdf" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a>, for what each category allows.</li>
</ul>
<p class="note">ProChuno is an independent directory. Being listed is not an endorsement.</p>
</section>
</div>"""
    ld = [{
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": site},
            {"@type": "ListItem", "position": 2, "name": "Certified solar installers in Pakistan: numbers", "item": canonical},
        ],
    }, {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Certified solar installers in Pakistan by city, province and category",
        "description": (f"Counts of the {n} companies on PPIB's certified solar installer lists (C-1, C-2, C-3), "
                        f"with how many have a printed validity date still ahead as of {asof}."),
        "url": canonical,
        "creator": {"@type": "Organization", "name": "ProChuno", "url": site},
        "isBasedOn": ctx["ppib_folder"],
        "spatialCoverage": "Pakistan",
        "dateModified": today.isoformat(),
    }]
    return {"fname": FNAME, "title": title, "desc": description, "inner": inner, "ld": ld}
