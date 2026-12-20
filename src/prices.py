"""Solar prices guide: guides/solar-system-prices-pakistan.html.

Figures come only from src/prices.json: one row per dated, linked public price
report. Nobody owns manual upkeep (plan D5), so freshness is enforced here:
rows older than HIDE_DAYS are dropped, and the page warns when the newest row
is older than WARN_DAYS. With no fresh rows, the page publishes the guide text
without any figures. load() rejects malformed rows so a bad edit fails the build.

Call build_page(ctx) from build.py; ctx carries 'site' and 'today'.
"""

import datetime
import html
import json
import pathlib

WARN_DAYS = 30
HIDE_DAYS = 60
ITEMS = {"panels": "Solar panels", "batteries": "Lithium batteries"}
UNITS = {"per_watt": "Rs per watt", "per_kwh": "Rs per kWh"}
# Sanity bounds per unit (Rs). Catch typos like a missing zero, not market moves.
BOUNDS = {"per_watt": (5, 200), "per_kwh": (5000, 300000)}
FNAME = "guides/solar-system-prices-pakistan.html"
FIELDS = {"item", "spec", "low", "high", "unit", "date", "source", "url", "seller"}


def load(path=None):
    path = path or pathlib.Path(__file__).with_name("prices.json")
    rows = json.loads(pathlib.Path(path).read_text())["rows"]
    for i, r in enumerate(rows):
        where = f"prices.json row {i}"
        if set(r) != FIELDS:
            raise ValueError(f"{where}: fields must be exactly {sorted(FIELDS)}")
        if r["item"] not in ITEMS or r["unit"] not in UNITS:
            raise ValueError(f"{where}: unknown item or unit")
        if not r["url"].startswith("https://") or not r["source"].strip() or not r["spec"].strip():
            raise ValueError(f"{where}: needs spec, source and an https url")
        datetime.date.fromisoformat(r["date"])
        lo, hi = BOUNDS[r["unit"]]
        if not (lo <= r["low"] <= r["high"] <= hi):
            raise ValueError(f"{where}: need {lo} <= low <= high <= {hi}")
        if not isinstance(r["seller"], bool):
            raise ValueError(f"{where}: seller must be true or false")
    return rows


def freshness(rows, today):
    """Return (fresh rows newest first, age in days of the newest row or None)."""
    fresh = [r for r in rows if (today - datetime.date.fromisoformat(r["date"])).days <= HIDE_DAYS]
    fresh.sort(key=lambda r: r["date"], reverse=True)
    age = (today - datetime.date.fromisoformat(fresh[0]["date"])).days if fresh else None
    return fresh, age


def _num(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def _fdate(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def _range(rows):
    return _num(min(r["low"] for r in rows)), _num(max(r["high"] for r in rows))


SELLER = ' <span class="hint">(sells systems)</span>'


def _table(item, rows):
    body = "".join(
        f'<tr><td>{html.escape(r["spec"])}</td><td>Rs {_num(r["low"])}–{_num(r["high"])}</td>'
        f'<td>{_fdate(r["date"])}</td><td><a href="{html.escape(r["url"])}" target="_blank" rel="noopener">{html.escape(r["source"])}</a>'
        f'{SELLER if r["seller"] else ""}</td></tr>'
        for r in rows)
    unit = UNITS[rows[0]["unit"]]
    return (f'<div class="table-scroll" role="region" aria-label="{ITEMS[item]} price reports" tabindex="0">'
            f'<table class="guide-table"><caption>{ITEMS[item]}: {unit}, by source</caption>'
            f'<thead><tr><th scope="col">What was priced</th><th scope="col">{unit}</th><th scope="col">Date</th><th scope="col">Source</th></tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def _figures(fresh, age):
    panels = [r for r in fresh if r["item"] == "panels"]
    a_grade = [r for r in panels if not r["spec"].lower().startswith("b-grade")]
    batteries = [r for r in fresh if r["item"] == "batteries"]
    newest = _fdate(fresh[0]["date"])
    lines = []
    if a_grade:
        lo, hi = _range(a_grade)
        lines.append(f"A-grade solar panels: about <strong>Rs {lo}–{hi} per watt</strong> (a 585 W panel at Rs 40/W is about Rs 23,400).")
    if batteries:
        lo, hi = _range(batteries)
        lines.append(f"Lithium batteries: about <strong>Rs {lo}–{hi} per kWh</strong>, battery only; see each report for what its price includes.")
    warn = ""
    if age > WARN_DAYS:
        warn = (f'<p class="worksheet-caveat" role="note"><strong>These prices may be out of date.</strong> '
                f'The newest report below is from {newest}, more than {WARN_DAYS} days ago. Ask dealers for today&rsquo;s rate.</p>')
    answer = (f'<p>Published price reports from the last {HIDE_DAYS} days (newest {newest}):</p>'
              f'<ul class="checks">{"".join(f"<li>{l}</li>" for l in lines)}</ul>')
    tables = "".join(
        f'<section aria-labelledby="p-{k}-h"><h2 id="p-{k}-h">{ITEMS[k]} prices</h2>{_table(k, [r for r in fresh if r["item"] == k])}</section>'
        for k in ITEMS if any(r["item"] == k for r in fresh))
    return warn + answer, tables


def build_page(ctx, rows=None):
    site, today = ctx["site"], ctx["today"]
    rows = load() if rows is None else rows
    fresh, age = freshness(rows, today)
    canonical = site + FNAME
    month = datetime.date.fromisoformat(fresh[0]["date"]).strftime("%B %Y") if fresh else ""
    h1 = f"Solar panel prices in Pakistan{f' ({month})' if fresh else ''}"
    title = "Solar panel price in Pakistan today: per-watt rates | ProChuno"
    description = ("Solar panel prices in Pakistan per watt and lithium battery prices per kWh, from dated, "
                   "linked market reports. A starting point for negotiating with certified installers.")
    if fresh:
        answer, tables = _figures(fresh, age)
    else:
        answer = ('<p>ProChuno has no price report from the last '
                  f'{HIDE_DAYS} days, so no figures are shown. Prices in Pakistan change every few weeks; ask '
                  'two or three dealers or installers for today&rsquo;s rate.</p>')
        tables = ""
    inner = f"""<p class="crumb"><a href="/">Home</a> / Solar prices</p>
<header class="phead">
<h1>{h1}</h1>
<p class="note">Price ranges for solar panels and lithium batteries from dated, linked market reports. Use them to start a negotiation, not as a quote.</p>
</header>
<div class="guide">
<section class="guide-answer" aria-labelledby="p-answer-h">
<h2 id="p-answer-h">The short answer</h2>
{answer}
<p class="worksheet-caveat" role="note"><strong>Prices are negotiated.</strong> In Pakistan the final price depends on brand, grade, wattage, quantity, stock, city, taxes and documentation, and most deals are negotiated. These figures are a starting point, not a quote or an offer from ProChuno, and ProChuno does not sell panels or systems.</p>
</section>
{tables}
<section aria-labelledby="p-system-h">
<h2 id="p-system-h">From panel price to system price</h2>
<p>Panel price × total watts gives the cost of the panels only. A complete system also needs an inverter, mounting structure, wiring, protection, labour and, for net metering, paperwork, plus a battery if you want backup. Installers quote these differently, so compare full written quotes, not panel rates.</p>
<ul class="checks">
<li>Get a rough system size from your bill with the <a href="../solar-calculator.html">solar size calculator</a>.</li>
<li>Ask two or three certified installers for itemized written quotes for the same size and backup.</li>
<li>Compare them on cost per kWp with the <a href="../tools/solar-quote-comparison.html">quote comparison worksheet</a>.</li>
</ul>
</section>
<section aria-labelledby="p-why-h">
<h2 id="p-why-h">Why two quotes for the same panel differ</h2>
<ul class="checks">
<li><strong>Grade:</strong> A-grade panels cost more than B-grade panels, which often come with limited import documentation or warranty.</li>
<li><strong>Technology:</strong> N-type TOPCon, HJT and back-contact (HPBC/ABC) panels usually cost more per watt than older PERC panels.</li>
<li><strong>Quantity and stock:</strong> full pallets and current stock are cheaper than single panels or scarce models.</li>
<li><strong>City and dealer:</strong> rates differ between markets and dealers, and transport adds cost.</li>
<li><strong>Taxes and paperwork:</strong> check whether GST is included and whether you get a proper invoice for warranty claims.</li>
</ul>
</section>
<section aria-labelledby="p-find-h">
<h2 id="p-find-h">Get real quotes</h2>
<p>Quotes from installers on the PPIB certified lists are the reliable price. Find them by city in the <a href="/#installers">ProChuno directory</a>, then read <a href="choose-solar-installer.html">how to choose a solar installer</a> before you pay. Before you compare payback periods, check them against the <a href="../tools/solar-payback-calculator.html">payback calculator</a>, which shows what each exported unit is worth under net billing.</p>
</section>
<section class="guide-sources" aria-labelledby="p-sources-h">
<h2 id="p-sources-h">How these prices are collected</h2>
<p>Each row is copied from one public price report and links to it, with the date that report gives for its figures. ProChuno does not survey dealers itself and does not average or adjust figures. Ranges in the short answer are the lowest and highest figures across the listed reports. Sources marked &ldquo;sells systems&rdquo; are companies that sell solar equipment.</p>
<p>Reports older than {HIDE_DAYS} days are removed automatically, and this page warns when the newest report is older than {WARN_DAYS} days. Inverter prices are not listed yet because ProChuno has not found enough dated, comparable reports.</p>
</section>
</div>"""
    ld = [{
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": site},
            {"@type": "ListItem", "position": 2, "name": "Solar prices in Pakistan", "item": canonical},
        ],
    }]
    return {"fname": FNAME, "title": title, "desc": description, "inner": inner, "ld": ld}
