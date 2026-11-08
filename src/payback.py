"""Payback calculator: tools/solar-payback-calculator.html.

Answers the question the 2026 rule change created: will a new rooftop system pay
for itself under net billing, and how much worse is it than net metering was?

Editorial rules (same as src/net_metering.py): the page owns no current rupee
figures. The buy-back rate is shown as a dated, linked report and is editable by
the visitor; the import tariff and installed cost are entered by the visitor and
never supplied by ProChuno. The arithmetic runs only in the browser.

Call build_page(ctx) from build.py; ctx carries 'site' and 'today'.
"""

import datetime
import pathlib

FNAME = "tools/solar-payback-calculator.html"

# The rules this page's arithmetic assumes, last checked. Past STALE_DAYS the
# page warns that the buy-back report may have moved.
REVIEWED = datetime.date(2026, 10, 19)
STALE_DAYS = 90

# The only rupee figure on the page: a dated, linked press report, not a
# ProChuno claim. BUYBACK_DEFAULT prefills the input; the visitor can change it.
BUYBACK_REPORTED = (datetime.date(2026, 2, 10), 11, 10, 26)
BUYBACK_SOURCE = ("Dawn", "https://www.dawn.com/news/1972203")
NEPRA_LEGAL = "https://nepra.org.pk/Legal.php"

# Planning assumption for generation, same range the size calculator uses
# (src/calc.js): a well-sited rooftop system in Pakistan makes roughly 120-135
# units per kWp per month. Deliberately one national figure; no per-city table.
YIELD_DEFAULT = 125
YIELD_RANGE = "120 to 135"

PAYBACK_JS = pathlib.Path(__file__).with_name("payback.js").read_text(encoding="utf-8")

STEPS = [
    ("System size", "kWp of panels. A typical house is 5 to 10 kWp."),
    ("Installed cost", "The total on a written quote, all-in. Divide by kWp to see cost per kWp."),
    ("Monthly units", "From your bill. Caps how much of your own generation you can use."),
    ("Your per-unit rate", "Bill total ÷ units. On a slab tariff, use the rate of the slab you are in."),
    ("Buy-back rate", "What the distribution company pays for exported units. Dated report below."),
]


def _fdate(d):
    return f"{d.day} {d.strftime('%b %Y')}"


def _page_graph(site, canonical, name, description):
    org_id = site + "#organization"
    website_id = site + "#website"
    return [{
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": org_id,
                "name": "ProChuno",
                "url": site,
                "email": "info@prochuno.com",
                "telephone": "+923254967648",
                "description": "Independent directory of PPIB/AEDB-certified solar installers in Pakistan.",
            },
            {
                "@type": "WebSite",
                "@id": website_id,
                "name": "ProChuno",
                "url": site,
                "description": "Directory of PPIB/AEDB-certified solar installers in Pakistan.",
                "publisher": {"@id": org_id},
            },
            {
                "@type": "WebPage",
                "@id": canonical + "#webpage",
                "url": canonical,
                "name": name,
                "description": description,
                "isPartOf": {"@id": website_id},
                "publisher": {"@id": org_id},
                "inLanguage": "en-PK",
            },
            {
                "@type": "BreadcrumbList",
                "@id": canonical + "#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": site},
                    {"@type": "ListItem", "position": 2, "name": name, "item": canonical},
                ],
            },
        ],
    }]


PAYBACK_CSS = """<style>
/* Payback calculator: EnergySage & SolarReviews inspired card layout */
.pb-intro p { max-width: 76ch; }
.pb-grid { display: grid; gap: 18px 22px; grid-template-columns: 1fr; }
@media (min-width: 700px) { .pb-grid { grid-template-columns: 1fr 1fr; } }
.pb-form { display: grid; gap: 20px; min-width: 0; }
.pb-form .field {
  background: var(--color-paper);
  border: 1px solid var(--color-rule);
  border-radius: 10px;
  padding: 14px 16px;
  display: grid;
  gap: 8px;
  align-content: start;
}
.pb-form .field > input, .pb-form .field > select {
  box-sizing: border-box;
  width: 100%;
  min-height: 46px;
  font: 600 1.05rem/1.2 var(--font-display);
  padding: 10px 14px;
  border: 1.5px solid var(--input-border);
  border-radius: 8px;
  background: var(--color-sheet);
  color: var(--color-ink);
  transition: border-color 140ms ease, box-shadow 140ms ease;
}
.pb-form .field > input:focus, .pb-form .field > select:focus {
  border-color: var(--color-link);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--color-link) 16%, transparent);
  outline: none;
}
.pb-form label { font-weight: 700; color: var(--color-ink); font-size: 0.95rem; }
.pb-form .actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--color-rule);
}
.pb-out {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  margin: 0;
  padding: 0;
  list-style: none;
}
.pb-out li {
  display: grid;
  gap: 4px;
  padding: 14px 16px;
  background: var(--color-paper);
  border: 1px solid var(--color-rule);
  border-radius: 10px;
}
.pb-out .k { color: var(--color-muted); font-size: 0.85rem; font-weight: 600; }
.pb-out .v { font-variant-numeric: tabular-nums; font-weight: 700; font-size: 1.15rem; color: var(--color-ink); }
.pb-hero-out {
  display: grid;
  gap: 6px;
  padding: 20px 24px;
  border: 1px solid var(--sun-border);
  border-left: 5px solid var(--cta-call);
  border-radius: 12px;
  background: var(--sun-soft);
}
.pb-hero-out .big {
  font-size: clamp(1.85rem, 2.5vw + 1rem, 2.5rem);
  font-weight: 800;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
  color: var(--color-ink);
}
.pb-hero-out .sub { color: var(--color-muted); font-size: 0.95rem; font-weight: 500; }
.pb-assume {
  margin: 0;
  padding: 16px 18px;
  border: 1px solid var(--color-rule-2);
  border-radius: 10px;
  background: var(--color-paper);
  font-size: 0.94rem;
  line-height: 1.6;
  max-width: 82ch;
}
.pb-table td.num, .pb-table th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.pb-formula { font-size: 0.96rem; line-height: 1.75; max-width: 78ch; display: grid; gap: 8px; }
.pb-cmp-h { margin: 0 0 6px; }
.pb-cmp-n { margin: 0; }
.pb-formula code {
  background: var(--color-paper-2);
  border: 1px solid var(--color-rule-2);
  border-radius: 6px;
  padding: 2px 8px;
  font-family: var(--font-outlier);
  font-size: 0.9em;
  color: var(--color-ink);
}
</style>"""


def build_page(ctx):
    site = ctx["site"]
    today = ctx["today"]
    canonical = site + FNAME
    title = "Is solar worth it in Pakistan? Payback calculator | ProChuno"
    description = (
        "How long solar takes to pay back in Pakistan under net billing. Enter your cost, tariff and "
        "buy-back rate; it compares net billing with net metering."
    )

    stale = ""
    if (today - REVIEWED).days > STALE_DAYS:
        stale = (
            '<p class="worksheet-caveat" role="note"><strong>Check before you rely on this.</strong> '
            "The rules and the reported buy-back rate behind this calculator were last checked on "
            f"{_fdate(REVIEWED)}, more than {STALE_DAYS} days ago. Confirm the current rate with your "
            "distribution company.</p>"
        )

    reported_date, default_rate, low, high = BUYBACK_REPORTED
    pub, url = BUYBACK_SOURCE

    steps = "".join(
        f'<tr><th scope="row">{k}</th><td>{v}</td></tr>' for k, v in STEPS
    )

    inner = """<p class="crumb"><a href="../index.html">Home</a> / Payback calculator</p>
<header class="phead">
<h1>Will a solar system pay for itself under net billing?</h1>
<p class="note pb-intro">Enter your own figures to see the monthly saving and the payback period, and how the same system compares with the old net metering rules. Runs in your browser; nothing is uploaded or saved.</p>
</header>

<div class="guide">
<section class="guide-answer pb-intro" aria-labelledby="pb-answer-h">
<h2 id="pb-answer-h">How long does rooftop solar take to pay back in Pakistan now?</h2>
__STALE__
<p><strong>In most cases, yes, it still pays for itself &mdash; but more slowly than the three-to-four-year paybacks people quote from the net-metering years.</strong> The reason is simple: <strong>a unit you use yourself is worth your full per-unit rate, while a unit you export is worth only the buy-back rate.</strong> So the number that now decides your payback is how much of your own generation you use during the day, not how much you export.</p>
<p>The case that got worse in 2026 is the biggest one: a system sized to cover your whole monthly bill and export the surplus. The case that still works is a system sized to your daytime load.</p>
</section>

<section class="panel" aria-labelledby="pb-in-h">
<h2 id="pb-in-h">Your numbers</h2>
<p class="hint">Nothing is prefilled for installed cost or your per-unit rate: both come from your own paperwork.</p>
<noscript><p class="hint"><strong>The calculator needs JavaScript.</strong> The method, the reported buy-back rate, the limits and the sources are all on this page without it, and the <a href="../guides/net-metering-pakistan.html">net billing guide</a> explains the rules in full.</p></noscript>
<form class="pb-form" id="p-form" novalidate>
<div class="pb-grid">
<div class="field"><label for="p-kw">System size (kWp)</label><input id="p-kw" type="number" inputmode="decimal" min="0.5" max="2000" step="0.5" value="10"><p class="hint">A typical house is 5 to 10 kWp. <a href="../solar-calculator.html">Size it from your bill</a>.</p></div>
<div class="field"><label for="p-cost">Total installed cost (PKR)</label><input id="p-cost" type="number" inputmode="numeric" min="50000" step="1000" placeholder="from a written quote"><p class="hint">The all-in total from a quote, not the panel price alone. Compare quotes with the <a href="solar-quote-comparison.html">worksheet</a>.</p></div>
<div class="field"><label for="p-units">Monthly units you use now (kWh)</label><input id="p-units" type="number" inputmode="numeric" min="0" max="100000" step="1" value="900"><p class="hint">From your bill. Caps how much of your own generation you can use in a month.</p></div>
<div class="field"><label for="p-tariff">Your per-unit rate (PKR/kWh)</label><input id="p-tariff" type="number" inputmode="decimal" min="1" max="500" step="0.01" placeholder="bill total &divide; units"><p class="hint">Add up the bill and divide by the units on it. On a slab tariff, use the rate of the slab you are in.</p></div>
<div class="field"><label for="p-yieldM">Generation per kWp per month (kWh)</label><input id="p-yieldM" type="number" inputmode="numeric" min="40" max="250" step="5" value="125"><p class="hint">Planning assumption of __YIELD_RANGE__ units per kWp per month for a well-sited rooftop system. Lower it for shade, dust or a poor tilt.</p></div>
<div class="field"><label for="p-self">Share of generation you use on site (%)</label><input id="p-self" type="number" inputmode="numeric" min="0" max="100" step="5" value="60"><p class="hint">The part used while the sun is up: air conditioners, pumps, shop or office load. Exports are the rest.</p></div>
<div class="field"><label for="p-buyback">Buy-back rate for exported units (PKR/kWh)</label><input id="p-buyback" type="number" inputmode="decimal" min="0" max="500" step="0.5" value="__BUYBACK__"><p class="hint">Reported as about Rs __LOW__&ndash;__HIGH__ per unit for new net-billing connections in February 2026, against about Rs __OLD__ under old contracts. __SOURCE_LINK__. Confirm the rate with your distribution company.</p></div>
<div class="field"><label for="p-oldbuyback">Old net-metering rate for surplus units (PKR/kWh)</label><input id="p-oldbuyback" type="number" inputmode="decimal" min="0" max="500" step="0.5" value="__OLD__"><p class="hint">Used only for the comparison with the old rules. Under net metering, units left over after netting against your own use were bought back, reported as about Rs __OLD__ under old contracts (same source). Set it to 0 to ignore surplus.</p></div>
</div>
<div class="actions no-print">
<p class="hint" id="p-prompt">Enter your installed cost and your per-unit rate to see the payback. The other fields are already set to typical values you can change.</p>
<button class="btn ghost" type="button" id="p-reset">Reset to defaults</button>
</div>
<p class="err" id="p-error" role="alert" hidden></p>
</form>
</section>

<section class="panel" id="p-result" aria-labelledby="pb-out-h" tabindex="-1" hidden>
<h2 id="pb-out-h">Your estimate</h2>
<div class="pb-hero-out">
<span class="sub">Simple payback</span>
<span class="big" id="r-payback">&mdash;</span>
<span class="sub">At <span id="r-month">&mdash;</span> a month, or <span id="r-year">&mdash;</span> a year</span>
</div>
<ul class="pb-out">
<li><span class="k">Generation</span><span class="v" id="r-gen">&mdash;</span></li>
<li><span class="k">Used on site</span><span class="v" id="r-selfuse">&mdash;</span></li>
<li><span class="k">Exported</span><span class="v" id="r-export">&mdash;</span></li>
<li><span class="k">Cost per kWp</span><span class="v" id="r-costkw">&mdash;</span></li>
</ul>
<p class="pb-assume" id="r-cap" role="note" hidden></p>
<div class="pb-assume" id="r-compare" hidden>
<p class="pb-cmp-h"><strong>Compared with the old net metering rules.</strong> Under net metering, every generated unit cancelled an imported one and any monthly surplus was bought back at the old rate, so the same system would have paid back in <span id="r-nm">&mdash;</span>. Under net billing it takes <span id="r-payback2">&mdash;</span> &mdash; <span id="r-gap">&mdash;</span>.</p>
<p class="hint pb-cmp-n">Net metering is no longer available for new connections from 9 February 2026. Consumers with a valid net-metering agreement were told they keep their terms until it expires. <a href="../guides/net-metering-pakistan.html">Read the rules</a>.</p>
</div>
<p class="hint">Arithmetic on the numbers you entered. It is not a quote, a design, an approval or financial advice, and it does not rank any installer.</p>
</section>

<section aria-labelledby="pb-sens-h">
<h2 id="pb-sens-h">What changes the answer</h2>
<p>Every row below uses the same figures you entered, changing only one thing. This is the honest range of outcomes around your estimate.</p>
<div class="table-scroll">
<table class="pb-table">
<caption>Payback under one changed assumption at a time</caption>
<thead><tr><th scope="col">Scenario</th><th scope="col">Monthly saving</th><th scope="col" class="num">Payback</th></tr></thead>
<tbody id="p-sens"><tr><td colspan="3">Enter your figures above to see the range.</td></tr></tbody>
</table>
</div>
<p class="hint">If the tabulated paybacks move by years, the answer depends on the assumption rather than the equipment. Ask any installer quoting a payback period which buy-back rate and which self-use share they assumed.</p>
</section>

<section aria-labelledby="pb-why-h">
<h2 id="pb-why-h">Why the answer changed in 2026</h2>
<p>NEPRA notified the Prosumer Regulations, 2026 on 10 February 2026. New rooftop connections move from net metering, where exported units cancelled imported units one for one, to net billing, where exported units are bought at a regulated buy-back rate and every imported unit is billed at your normal tariff. The change applies to new connections from 9 February 2026; agreements already in place keep their terms until they expire.</p>
<p>Two consequences matter for this calculator:</p>
<ul class="checks">
<li><strong>Exporting got cheap.</strong> A unit sent to the grid is now worth the buy-back rate, roughly a third of what Dawn reported as the old offset value. A unit used on site is still worth your full per-unit rate.</li>
<li><strong>Oversizing stopped working.</strong> New systems are capped at your sanctioned load, and a distribution company can refuse new applications on a transformer that already carries a lot of solar. Size for daytime use, not for the export cheque.</li>
</ul>
<p>There are also costs outside this arithmetic: NEPRA introduced a processing fee of Rs 1,000 per kW for new applications in April 2026, and the consumer pays for the two-way meter and any connection work. Systems up to 25 kW no longer need NEPRA's prior approval; the distribution company approves them.</p>
<p><a href="../guides/net-metering-pakistan.html">The net metering and net billing guide</a> has the dated timeline and how to apply.</p>
</section>

<section aria-labelledby="pb-method-h">
<h2 id="pb-method-h">How the arithmetic works</h2>
<div class="pb-formula">
<p>Generation per month = <code>system kWp &times; units per kWp per month</code>.</p>
<p>Used on site = <code>generation &times; self-use share</code>, capped at your monthly units.</p>
<p>Monthly saving under net billing = <code>used on site &times; your per-unit rate + exported units &times; buy-back rate</code>.</p>
<p>Payback in years = <code>installed cost &divide; (monthly saving &times; 12)</code>.</p>
<p>The comparison figure uses the old net metering rule: <code>min(generation, monthly units) &times; your per-unit rate + any surplus above your monthly units &times; the old net-metering rate</code>.</p>
</div>
<p>That is the whole model. It is deliberately simple so you can check it, and it is the same arithmetic an installer uses when they quote a payback period.</p>
</section>

<section aria-labelledby="pb-limit-h">
<h2 id="pb-limit-h">What this calculator leaves out</h2>
<ul class="checks">
<li><strong>Costs.</strong> Financing interest, the two-way meter, DISCO connection work, the per-kW processing fee, insurance and inverter replacement are not included. Add them to the installed cost if you want them reflected.</li>
<li><strong>Technical performance.</strong> Shading, tilt, soiling, panel degradation, temperature and inverter efficiency are not modelled; they are folded into the units-per-kWp figure you choose.</li>
<li><strong>Tariffs over time.</strong> The per-unit rate and the buy-back rate are held flat for the whole payback period. In reality tariffs change, and the buy-back rate has already been revised once.</li>
<li><strong>Billing rules.</strong> The one-month carry-over of exported units under net billing is not modelled, and neither are taxes on the bill.</li>
<li><strong>Batteries.</strong> There is no battery line. A battery raises self-use and adds cost; compare quotes with and without one using the <a href="solar-quote-comparison.html">quote comparison worksheet</a>.</li>
</ul>
<p class="hint">ProChuno supplies no installed cost and no tariff on this page. Both are yours, and both are the inputs most likely to be wrong in someone else's brochure.</p>
</section>

<section aria-labelledby="pb-faq-h">
<h2 id="pb-faq-h">Common questions</h2>
<details class="faq"><summary>Is a solar system still worth it in Pakistan after the 2026 change?</summary><p>For most daytime loads, yes, but the payback is longer than the three-to-four years quoted under net metering. Enter your own figures above and watch which assumption moves the result. A system sized to your daytime consumption holds up much better than one sized to export.</p></details>
<details class="faq"><summary>Should I oversize the system to sell more units?</summary><p>Under net billing, exported units earn the buy-back rate rather than your tariff, so surplus panels pay back slowly. New systems are also capped at your sanctioned load, and a distribution company can refuse new applications on a transformer that is already heavily solarised. Ask your installer what your daytime load can actually absorb.</p></details>
<details class="faq"><summary>Does a battery improve the payback?</summary><p>It raises the share of your generation you use, which is now the thing that matters, but it adds a large cost. Run the calculator with and without the battery's cost in the installed total, and ask for both quotes in writing. The calculator has no separate battery line.</p></details>
<details class="faq"><summary>Why does my installer's payback look better than this?</summary><p>Usually one of three inputs: a buy-back rate from the old net-metering rules, a self-use share close to 100%, or an installed cost that leaves out structure, wiring, meter or fees. Ask which rate and which share they used, and put the whole total in the cost field.</p></details>
<details class="faq"><summary>What is my per-unit rate if my bill has slabs?</summary><p>Divide the bill by the units on it to get the average, then check which slab the units fall in. The relevant figure here is the rate you avoid paying for each extra unit you generate, which is the rate of the slab you are in. If you are unsure, use the average and treat the answer as an estimate.</p></details>
</section>

<section class="guide-sources" aria-labelledby="pb-src-h">
<h2 id="pb-src-h">Sources used on this page</h2>
<ul class="srclist">
<li>Buy-back rate and the net billing change: <a href="__URL__" target="_blank" rel="noopener">__PUB__, __REPORT_DATE__</a>. Reported figures only; confirm the current rate with your distribution company.</li>
<li><a href="__NEPRA__" target="_blank" rel="noopener">NEPRA legal and regulatory documents</a> for the Prosumer Regulations, 2026 and its amendments.</li>
<li><a href="../guides/net-metering-pakistan.html">ProChuno net metering and net billing guide</a> for the rules, the dated timeline, the processing fee and the 25 kW exemption.</li>
<li><a href="../solar-calculator.html">ProChuno size calculator</a> for the __YIELD_RANGE__ units per kWp per month planning range used as the default here.</li>
</ul>
<p class="note">Rules last checked __REVIEWED__. This page is arithmetic, not advice: it does not review a design, approve a quote or rank any installer.</p>
</section>
</div>
<script>
__JS__
</script>"""

    inner = (
        inner
        .replace("__STALE__", stale)
        .replace("__YIELD_RANGE__", YIELD_RANGE)
        .replace("__BUYBACK__", str(default_rate))
        .replace("__LOW__", str(low))
        .replace("__HIGH__", str(high))
        .replace("__OLD__", str(BUYBACK_REPORTED[3]))
        .replace("__SOURCE_LINK__", f'<a href="{url}" target="_blank" rel="noopener">{pub}, {_fdate(reported_date)}</a>')
        .replace("__URL__", url)
        .replace("__PUB__", pub)
        .replace("__REPORT_DATE__", _fdate(reported_date))
        .replace("__NEPRA__", NEPRA_LEGAL)
        .replace("__REVIEWED__", _fdate(REVIEWED))
        .replace("__JS__", PAYBACK_JS.replace("__BUYBACK_DEFAULT__", str(default_rate)).replace("__OLD_DEFAULT__", str(BUYBACK_REPORTED[3])))
    )

    return {
        "fname": FNAME,
        "title": title,
        "desc": description,
        "inner": inner,
        "ld": _page_graph(site, canonical, "Solar payback calculator", description),
        "extra": PAYBACK_CSS,
    }
