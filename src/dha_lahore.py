"""DHA Lahore page: guides/dha-lahore-approved-solar-companies.html.

DHA Lahore publishes its own list of approved solar companies. This page shows
that list next to each company's record on the PPIB certified installer lists.
Names come from src/dha-lahore.json (as printed by DHA); certificate category,
validity date and status come from the PPIB record with the same company name,
using the site's own Valid/Lapsed rule. Nothing else is copied from DHA's list.

DHA's rules are described in general terms only, with a link to DHA's own
document, because nobody owns their upkeep (plan rule 9). CHECKED in the JSON
is the date the list and rules were last read; past STALE_DAYS the page warns.

Call build_page(ctx) from build.py. load() validates the JSON and is covered by
src/dha_lahore.check.py.
"""

import datetime
import html
import json
import pathlib

FNAME = "guides/dha-lahore-approved-solar-companies.html"
SRC = pathlib.Path(__file__).with_name("dha-lahore.json")
STALE_DAYS = 90

E = lambda t: html.escape(str(t), quote=True)


def load(recs):
    """Return (meta, rows); each row is (n, dha_name, ppib_record_or_None). Raises on bad data."""
    d = json.loads(SRC.read_text(encoding="utf-8"))
    by_slug = {r["slug"]: r for r in recs}
    rows, seen = [], set()
    for i, c in enumerate(d["companies"], 1):
        if c["n"] != i:
            raise ValueError(f"dha-lahore.json: serial {c['n']} out of order (expected {i})")
        slug = c["slug"]
        if slug is not None:
            if slug not in by_slug:
                raise ValueError(f"dha-lahore.json: no PPIB record with slug {slug!r}")
            if slug in seen:
                raise ValueError(f"dha-lahore.json: slug {slug!r} used twice")
            seen.add(slug)
        rows.append((c["n"], c["name"], by_slug.get(slug)))
    for key in ("list_url", "forms_url", "byelaws_url"):
        if not d[key].startswith("https://dhalahore.org/"):
            raise ValueError(f"dha-lahore.json: {key} must be on dhalahore.org")
    for key in ("list_date", "checked"):
        datetime.date.fromisoformat(d[key])
    return d, rows


def build_page(ctx):
    site, today, fdate = ctx["site"], ctx["today"], ctx["fdate"]
    d, rows = load(ctx["recs"])
    canonical = site + FNAME
    asof = fdate(today.isoformat())
    list_date = fdate(d["list_date"])
    checked = datetime.date.fromisoformat(d["checked"])
    total = len(rows)
    matched = [r for _, _, r in rows if r]
    valid = sum(r["status"] == "current" for r in matched)
    lapsed = len(matched) - valid
    unmatched = total - len(matched)

    title = f"DHA Lahore Approved Solar Companies ({total}) | ProChuno"      # under ~60 chars
    description = (f"The {total} solar companies on DHA Lahore's approved list (to {list_date}), with each one's PPIB "
                   f"category and validity date. {valid} are currently valid.")  # ~155 chars

    # Visible questions with the answer directly under each heading (plan §7); no FAQPage markup.
    faq = [
        ("How many solar companies are approved by DHA Lahore?",
         f"{total}, on DHA&rsquo;s list of approved solar companies dated {list_date}. DHA can add or remove companies, "
         f"so open DHA&rsquo;s own list for the current one."),
        ("Does DHA Lahore require a PPIB-certified installer?",
         "Yes. DHA&rsquo;s guidelines say only a vendor approved by PPIB and eligible to work in Punjab may install "
         "the system, and DHA asks for a valid copy of the installer&rsquo;s PPIB licence."),
        ("Are all DHA-approved companies&rsquo; PPIB certificates current?",
         (f"Not on the printed dates. Of the {total}, {valid} have a PPIB validity date still ahead as of {asof} and "
          f"{lapsed} have a printed date that has passed. " if lapsed else
          f"As of {asof}, all {valid} matched companies have a PPIB validity date still ahead. ")
         + "A passed date does not prove a company is uncertified, so ask for its current certificate."),
        ("Do I need DHA&rsquo;s approval before installing solar panels?",
         "Yes. DHA&rsquo;s guidelines ask for a complete proposal, with the installation design, to be approved by DHA "
         "before work starts."),
    ]
    faq_html = "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in faq)

    stale = ""
    if (today - checked).days > STALE_DAYS:
        stale = (f'<p class="worksheet-caveat" role="note"><strong>Check before you rely on this.</strong> '
                 f'DHA&rsquo;s list and rules were last read on {fdate(d["checked"])}, more than {STALE_DAYS} days ago. '
                 f'Open DHA&rsquo;s own page for the current list.</p>')

    def row(n, name, r):
        if not r:
            return (f'<tr><th scope="row">{n}</th><td>{E(name)}</td><td>Not found on the PPIB lists</td>'
                    f'<td></td><td></td></tr>')
        status = (f'<span class="status current">Valid to {fdate(r["valid"])}</span>' if r["status"] == "current"
                  else f'<span class="status historical">Validity lapsed {fdate(r["valid"])}</span>')
        return (f'<tr><th scope="row">{n}</th><td><a href="../installers/{r["slug"]}.html">{E(r["name"])}</a></td>'
                f'<td>{r["cat"]}</td><td>{status}</td><td>{E(r["city"])}</td></tr>')

    table = "".join(row(*x) for x in rows)
    found = (f"All {total} are also on PPIB&rsquo;s certified installer lists" if not unmatched
             else f"{len(matched)} of the {total} are also on PPIB&rsquo;s certified installer lists")
    lapsed_txt = (f" For the other {lapsed}, the date printed on the PPIB list has passed." if lapsed else "")
    unmatched_txt = (f" {unmatched} could not be found on the PPIB lists under the name DHA prints." if unmatched else "")

    inner = f"""<p class="crumb"><a href="/">Home</a> / <a href="../solar-installers-lahore.html">Lahore</a> / DHA Lahore approved solar companies</p>
<header class="phead">
<h1>DHA Lahore approved solar companies and their PPIB certificates</h1>
<p class="note">DHA Lahore&rsquo;s own list of approved solar companies, shown next to each company&rsquo;s record on the PPIB certified installer lists. DHA list dated {list_date}; PPIB status as of {asof}.</p>
</header>
<div class="guide">
<section class="guide-answer" aria-labelledby="dha-answer-h">
<h2 id="dha-answer-h">The short answer</h2>
{stale}
<p>The Defence Housing Authority (DHA) Lahore publishes a list of solar companies it has approved to work in DHA. The list dated {list_date} has <strong>{total} companies</strong>. {found}, and as of {asof}, <strong>{valid} have a PPIB validity date still ahead</strong>.{lapsed_txt}{unmatched_txt}</p>
<p>DHA asks for a valid copy of the installer&rsquo;s PPIB licence with a solar application, so check both lists before you sign: the company should be on DHA&rsquo;s list, and its PPIB certificate should be current.</p>
<p class="worksheet-caveat" role="note">ProChuno is not connected to DHA. DHA decides who is approved and can change its list at any time; <a href="{d["forms_url"]}" target="_blank" rel="noopener">DHA&rsquo;s Building Control page</a> has the current one. A passed PPIB date does not prove a company is uncertified: companies renew, and a renewal shows here only when PPIB publishes a new list.</p>
</section>

<section aria-labelledby="dha-list-h">
<h2 id="dha-list-h">The list, with PPIB certificate status</h2>
<p>In the order DHA prints them. Company names link to the PPIB record, which has the certificate number, address and phone. The city is the registered address on the PPIB list; several of these companies are registered outside Lahore.</p>
<div class="table-scroll" role="region" aria-label="DHA Lahore approved solar companies with PPIB certificate status" tabindex="0">
<table class="guide-table">
<caption>DHA Lahore approved solar companies (DHA list to {list_date}) and their PPIB records</caption>
<thead><tr><th scope="col">DHA no.</th><th scope="col">Company</th><th scope="col">PPIB category</th><th scope="col">PPIB validity date</th><th scope="col">Registered city</th></tr></thead>
<tbody>{table}</tbody>
</table>
</div>
<p class="hint">C-1: any system size. C-2: up to 500 kW. C-3: up to 250 kW. Records are matched by company name; DHA&rsquo;s list sometimes shows a different office address from the PPIB list.</p>
</section>

<section aria-labelledby="dha-rules-h">
<h2 id="dha-rules-h">What DHA Lahore asks for</h2>
<p>DHA&rsquo;s guidelines for installing a solar system, in outline. The details, including the height limits for each plot size, are in <a href="{d["byelaws_url"]}" target="_blank" rel="noopener">DHA&rsquo;s own document</a>, which is the final word.</p>
<ul class="checks">
<li><strong>A PPIB-approved installer.</strong> Only a vendor approved by PPIB and eligible to work in Punjab may install the system.</li>
<li><strong>DHA approval before work starts.</strong> A complete proposal, with the installation design and panel placement, goes to DHA for scrutiny first.</li>
<li><strong>Limits on panel height and placement.</strong> The limits depend on plot size, and panels over the mumtee, machine room or water tank need separate permission.</li>
<li><strong>A safe structure.</strong> The guidelines cover wind resistance, how the frame is fixed to the roof, earthing and a lightning arrester.</li>
<li><strong>Documents.</strong> These include a valid copy of the installer&rsquo;s PPIB licence, the installer&rsquo;s structure stability certificate and a commissioning certificate.</li>
</ul>
</section>

<section aria-labelledby="dha-steps-h">
<h2 id="dha-steps-h">If you live in DHA Lahore</h2>
<ol class="checks">
<li>Open <a href="{d["list_url"]}" target="_blank" rel="noopener">DHA&rsquo;s current list</a> and confirm the company is still on it.</li>
<li>Ask the company for its current PPIB certificate and compare the number with its record here or in the <a href="../tools/installer-certificate-check.html">certificate check</a>.</li>
<li>Get written quotes from three companies for the same system size and backup. The <a href="choose-solar-installer.html">guide to choosing an installer</a> lists what a quote should include.</li>
<li>Ask who prepares the DHA proposal and the LESCO net-billing application, and whether both are in the price. See <a href="net-metering-pakistan.html">how net billing works</a>.</li>
</ol>
<p>Not in DHA? See <a href="../solar-installers-lahore.html">all solar companies in Lahore</a>.</p>
</section>

<section aria-labelledby="dha-faq-h">
<h2 id="dha-faq-h">Common questions</h2>
{faq_html}
</section>

<section class="guide-sources" aria-labelledby="dha-sources-h">
<h2 id="dha-sources-h">Sources</h2>
<ul class="srclist">
<li><a href="{d["list_url"]}" target="_blank" rel="noopener">DHA Lahore: {E(d["list_title"])}</a>, linked from <a href="{d["forms_url"]}" target="_blank" rel="noopener">DHA&rsquo;s Building Control Forms page</a>. Read {fdate(d["checked"])}.</li>
<li><a href="{d["byelaws_url"]}" target="_blank" rel="noopener">DHA Lahore: guidelines for installation of solar system</a>. Read {fdate(d["checked"])}.</li>
<li><a href="{ctx["ppib_folder"]}" target="_blank" rel="noopener">PPIB certified installer lists</a> (C-1, C-2 and C-3), for certificate category and validity date.</li>
</ul>
<p class="note">Being on either list is not an endorsement by ProChuno. To report a mistake, email <a href="mailto:info@prochuno.com">info@prochuno.com</a>.</p>
</section>
</div>"""
    ld = [{
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": site},
            {"@type": "ListItem", "position": 2, "name": "Solar companies in Lahore", "item": site + "solar-installers-lahore.html"},
            {"@type": "ListItem", "position": 3, "name": "DHA Lahore approved solar companies", "item": canonical},
        ],
    }, {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "@id": canonical,
        "url": canonical,
        "name": "DHA Lahore approved solar companies and their PPIB certificates",
        "description": description,
        "dateModified": d["checked"],            # when DHA's list was last read, not the nightly rebuild
        "publisher": {"@type": "Organization", "name": "ProChuno", "url": site},
        "isBasedOn": [d["list_url"], ctx["ppib_folder"]],
        "mainEntity": {
            "@type": "ItemList",                 # DHA's printed order, not a quality rank
            "name": f"DHA Lahore approved solar companies (DHA list to {list_date})",
            "numberOfItems": total,
            "itemListElement": [
                {"@type": "ListItem", "position": n, "name": r["name"] if r else name,
                 **({"url": f'{site}installers/{r["slug"]}.html'} if r else {})}
                for n, name, r in rows],
        },
    }]
    return {"fname": FNAME, "title": title, "desc": description, "inner": inner, "ld": ld}
