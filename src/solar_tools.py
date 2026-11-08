"""Solar quote comparison worksheet and choosing-an-installer guide.

Both pages are static HTML generated at build time. The worksheet's arithmetic
runs only in the browser: this module does not fetch, store or transmit quote
inputs, and the page script has no network or storage calls.

Call build_pages(ctx) from build.py; ctx carries the site URL.
"""

import html
import pathlib

PPIB_FOLDER = "https://drive.google.com/drive/folders/14HJp92Ea7l4-GvaU9H7zsYyOotyq53ZO"
AEDB_REGS = "https://www.ppib.gov.pk/Netmetering/AEDB_Certification_Regulations_2021.pdf"

SCOPE_ITEMS = [
    ("panels", "Solar panels"),
    ("inverter", "Inverter"),
    ("battery", "Battery, or a stated no-battery design"),
    ("mounting", "Mounting structure"),
    ("wiring", "Wiring and cabling"),
    ("protection", "Protection (breakers, earthing, surge)"),
    ("labor", "Installation labor"),
]

PAPERWORK_OPTIONS = [
    ("", "Not stated"),
    ("included", "Included in the quote"),
    ("extra", "Listed as extra cost"),
    ("customer", "Customer handles it"),
]

TAX_OPTIONS = [
    ("", "Not stated"),
    ("included", "Included in the quote"),
    ("extra", "Listed as extra cost"),
]

WORKSHEET_JS = pathlib.Path(__file__).with_name("solar-quote-comparison.js").read_text(encoding="utf-8")


def E(text):
    return html.escape(str("" if text is None else text), quote=True)


def _field(qid, key, label, kind="text", attrs="", hint="", placeholder=""):
    fid = "q%s-%s" % (qid, key)
    hint_html = '<p class="hint" id="%s-hint">%s</p>' % (fid, E(hint)) if hint else ""
    described = ' aria-describedby="%s-hint"' % fid if hint else ""
    if kind == "textarea":
        control = (
            '<textarea id="%s" data-field="%s" rows="3" placeholder="%s" autocomplete="off"%s></textarea>'
            % (fid, key, E(placeholder), described)
        )
    else:
        control = (
            '<input id="%s" data-field="%s" type="%s" placeholder="%s" autocomplete="off"%s %s>'
            % (fid, key, kind, E(placeholder), described, attrs)
        )
    return (
        '<div class="field"><label for="%s">%s</label>%s%s</div>'
        % (fid, E(label), control, hint_html)
    )


def _select(qid, key, label, options, hint=""):
    fid = "q%s-%s" % (qid, key)
    hint_html = '<p class="hint" id="%s-hint">%s</p>' % (fid, E(hint)) if hint else ""
    described = ' aria-describedby="%s-hint"' % fid if hint else ""
    opts = "".join(
        '<option value="%s">%s</option>' % (E(value), E(text))
        for value, text in options
    )
    control = '<select id="%s" data-field="%s"%s>%s</select>' % (fid, key, described, opts)
    return (
        '<div class="field"><label for="%s">%s</label>%s%s</div>'
        % (fid, E(label), control, hint_html)
    )


def _quote_fieldset(number):
    checks = "".join(
        '<label class="q-check" for="q%s-scope-%s">'
        '<input id="q%s-scope-%s" type="checkbox" data-scope="%s"> <span>%s</span></label>'
        % (number, key, number, key, key, E(label))
        for key, label in SCOPE_ITEMS
    )
    return """<fieldset class="q-quote" data-quote="{n}">
<legend>Quote {n}</legend>
<p class="hint">Enter what the written quote says. Leave a field blank if it is not stated.</p>
<h3>Quote figures</h3>
<div class="q-grid">
{label}
{total}
{kwp}
</div>
<h3>Equipment and warranties</h3>
<div class="q-grid">
{panel_model}
{inverter}
{battery}
{panel_warranty}
{inverter_warranty}
{battery_warranty}
{workmanship_warranty}
{warranty_terms}
</div>
<h3>Scope recorded in the quote</h3>
<fieldset class="q-scope">
<legend>Items the written quote says are included</legend>
<p class="hint">Tick only what the quote states. A blank box becomes a gap in the comparison.</p>
{checks}
</fieldset>
<h3>Paperwork, taxes and exclusions</h3>
<div class="q-grid">
{paperwork}
{taxes}
{exclusions}
</div>
</fieldset>""".format(
        n=number,
        label=_field(number, "label", "Installer or quote label", "text", "", "", "e.g. Company A"),
        total=_field(number, "total", "Total quote (PKR)", "number", 'min="0" step="1" inputmode="numeric"', "Use the grand total on the written quote.", "Grand total from the quote"),
        kwp=_field(number, "kwp", "System size (kWp)", "number", 'min="0" step="0.01" inputmode="decimal"', "Use the panel array size in kWp.", "e.g. 7.5"),
        panel_model=_field(number, "panelModel", "Panel brand and model", "text", 'spellcheck="false"', "", "e.g. Brand, model, wattage"),
        inverter=_field(number, "inverter", "Inverter brand and model", "text", 'spellcheck="false"', "", "e.g. Brand and model"),
        battery=_field(number, "battery", "Battery usable capacity (kWh)", "number", 'min="0" step="0.01" inputmode="decimal"', "Enter 0 if the quote has no battery, and tick the no-battery scope box below. Use usable kWh, not nominal capacity.", "e.g. 10"),
        panel_warranty=_field(number, "panelWarranty", "Panel warranty (years)", "number", 'min="0" step="1" inputmode="numeric"', "", "e.g. 12"),
        inverter_warranty=_field(number, "inverterWarranty", "Inverter warranty (years)", "number", 'min="0" step="1" inputmode="numeric"', "", "e.g. 5"),
        battery_warranty=_field(number, "batteryWarranty", "Battery warranty (years)", "number", 'min="0" step="1" inputmode="numeric"', "", "e.g. 10"),
        workmanship_warranty=_field(number, "workmanshipWarranty", "Workmanship warranty (years)", "number", 'min="0" step="1" inputmode="numeric"', "", "e.g. 2"),
        warranty_terms=_field(number, "warrantyTerms", "Warranty terms (as written)", "textarea", "", "Start date, who honors it, what is covered, and whether labor or transport is included.", "e.g. 12 years on panels; 5 years on inverter; 2 years on installation labor"),
        checks=checks,
        paperwork=_select(number, "paperwork", "Paperwork", PAPERWORK_OPTIONS, "Who completes the utility or regulatory application, inspections and handover documents."),
        taxes=_select(number, "taxes", "Taxes", TAX_OPTIONS, "State whether applicable taxes are included or added later."),
        exclusions=_field(number, "exclusions", "Exclusions and assumptions", "textarea", "", "", "e.g. scaffolding, extra cable, meter fee and roof repairs are not included"),
    )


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


SOLAR_CSS = """<style>
/* Solar quote worksheet and guide: page-scoped styles only. */
.worksheet,.qresult{display:grid;gap:14px;min-width:0}
.worksheet-intro p,.worksheet-intro li{max-width:78ch}
.q-print-head{display:none}
.q-print-only{display:none}
.worksheet-caveat{margin:0;padding:12px 14px;border:1px solid var(--line-strong);border-radius:var(--radius-card,12px);background:var(--sun-soft);color:var(--ink);font-size:.9rem;line-height:1.5;max-width:78ch}
.quote-form{display:grid;gap:16px;min-width:0}
.q-quotes{display:grid;gap:14px;grid-template-columns:1fr;min-width:0}
.q-quote{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius-card,16px);padding:16px;display:grid;gap:12px;min-width:0}
.q-quote>legend{font:800 1.05rem/1.2 var(--font);font-stretch:var(--wide);padding:0 6px;color:var(--ink)}
.q-quote h3{font:700 .95rem/1.3 var(--font);color:var(--ink);margin:2px 0 0;padding-top:10px;border-top:1px solid var(--line)}
.q-grid{display:grid;gap:12px;grid-template-columns:1fr;min-width:0}
.q-quote .field{min-width:0}
.q-quote .field>input,.q-quote .field>select,.q-quote .field>textarea{box-sizing:border-box;width:100%;min-height:44px;font:inherit;padding:10px 11px;border:1px solid var(--line-strong);border-radius:var(--radius-card,10px);background:var(--surface);color:var(--ink)}
.q-quote .field>textarea{min-height:82px;resize:vertical}
.q-check{display:flex;gap:9px;align-items:flex-start;font-size:.92rem;line-height:1.4;color:var(--ink)}
.q-check input{width:18px;height:18px;margin:2px 0 0;flex:none;accent-color:var(--link)}
.q-scope{border:0;padding:0;margin:0;display:grid;gap:8px;min-width:0}
.q-scope legend{font-weight:700;font-size:.92rem;padding:0;margin-bottom:2px}
.worksheet .actions .btn{flex:0 1 auto;min-width:170px}
.qresult{scroll-margin-top:90px;gap:12px}
.qresult:focus{outline:none}
.q-table{width:100%;border-collapse:collapse;min-width:780px;font-size:.9rem}
.q-table caption{caption-side:top;text-align:left;padding:10px 12px;font-weight:700;color:var(--ink);border-bottom:1px solid var(--line)}
.q-table th,.q-table td{padding:10px 11px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line);word-wrap:break-word;overflow-wrap:anywhere}
.q-table thead th{background:var(--paper);font-weight:700;white-space:nowrap}
.q-table tbody th{width:180px;font-weight:600}
.q-table tbody tr:last-child th,.q-table tbody tr:last-child td{border-bottom:0}
.q-table ul{margin:0;padding-left:1.1em;display:grid;gap:3px}
.q-col-label{display:block;font-weight:500;color:var(--muted);font-size:.85rem}
.guide{display:grid;grid-template-columns:minmax(0,1fr);gap:18px;max-width:78ch;min-width:0}
.guide-answer{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius-card,16px);padding:18px;display:grid;gap:10px}
.guide h2{font-size:1.35rem;margin-top:6px}
.guide h3{font-size:1.05rem;margin-top:4px}
.guide p{margin:0;max-width:72ch}
.guide .checks{max-width:72ch}
.guide-table{width:100%;border-collapse:collapse;font-size:.92rem;min-width:560px}
.guide-table caption{caption-side:top;text-align:left;padding:10px 12px;font-weight:700;color:var(--ink);border-bottom:1px solid var(--line)}
.guide-table th,.guide-table td{padding:9px 11px;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
.guide-table thead th{background:var(--paper);font-weight:700}
.guide-table tbody th{white-space:nowrap;font-weight:600}
.guide-table tr:last-child th,.guide-table tr:last-child td{border-bottom:0}
.guide-sources{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius-card,16px);padding:18px;display:grid;gap:10px}
.guide-sources .srclist{margin:0}
@media (min-width:720px){
  .q-quotes{grid-template-columns:repeat(auto-fit,minmax(310px,1fr))}
}
@media (max-width:380px){
  .q-quote{padding:12px}
  .worksheet .actions .btn{width:100%}
}
@page{size:A4 landscape;margin:10mm}
@media print{
  body{background:#fff;padding:0;color:#000;font-size:10pt}
  .wrap{max-width:none}
  .topbar,.crumb,footer,.no-print,.worksheet-intro,.phead .note{display:none!important}
  .doc{display:block}
  .phead{padding:0 0 6pt}
  .phead h1{font-size:22pt}
  .panel{border:0;padding:0;background:#fff}
  .q-print-head{display:block;border-bottom:1.5pt solid #000;margin-bottom:8pt;padding-bottom:4pt}
  .q-print-head p{margin:0;font-size:9pt}
  .q-print-only{display:block;font-size:8.5pt}
  body.q-has-results .quote-form{display:none!important}
  body.q-has-results .worksheet>.head{display:none!important}
  body.q-has-results .qresult{display:block!important;border:0;padding:0}
  .qresult[hidden]{display:none!important}
  .table-scroll{overflow:visible;border:0;border-radius:0}
  .q-table{min-width:0;width:100%;font-size:8pt;table-layout:fixed}
  .q-table th,.q-table td{border:1px solid #999;padding:4pt}
  .q-table thead{display:table-header-group}
  .q-table tr{break-inside:avoid}
  .q-table tbody th{width:22%}
  .qresult .worksheet-caveat{display:block;border:1pt solid #999;padding:6pt;margin-top:8pt;font-size:8.5pt;background:#fff}
  a{color:#000;text-decoration:none}
}
</style>"""


def _worksheet_page(ctx):
    site = ctx["site"]
    canonical = site + "tools/solar-quote-comparison.html"
    title = "Solar quote comparison worksheet for Pakistan | ProChuno"
    description = (
        "Compare two or three written solar quotes side by side: PKR total, system kWp, "
        "inverter, battery, warranties, scope, taxes and exclusions. Runs in your browser; "
        "quote inputs are not uploaded."
    )
    fieldsets = "".join(_quote_fieldset(n) for n in (1, 2, 3))
    inner = """<p class="crumb"><a href="../index.html">Home</a> / Solar quote comparison</p>
<div class="q-print-head"><p><strong>ProChuno &mdash; Solar quote comparison worksheet</strong></p><p>User-entered figures. ProChuno has not verified these quotes.</p></div>
<header class="phead">
<h1>Compare solar quotes side by side</h1>
<p class="note">A browser-only worksheet for two or three written quotes. Compare the same size and backup, then check the arithmetic, scope, paperwork, taxes and exclusions. Your figures are not uploaded or saved by this page.</p>
</header>
<section class="panel worksheet-intro" aria-labelledby="q-how-h">
<h2 id="q-how-h">How to use this worksheet</h2>
<ul class="checks">
<li>Ask each installer for a written quote for the same system size and backup.</li>
<li>Enter the grand total in PKR and the panel array size in kWp. Cost per kWp is shown only when both are positive numbers.</li>
<li>Tick only the scope items the written quote says are included. Record paperwork, taxes and exclusions as the quote states them.</li>
<li>Compare the gaps and the written terms. This worksheet does not review the design or approve any quote.</li>
</ul>
<p class="note"><strong>Estimate and organisation aid only.</strong> A quote based on a phone call is not a site survey. Ask for a site survey, a written scope and the model numbers before you pay.</p>
<p class="note">Read the <a href="../guides/choose-solar-installer.html">guide to choosing a solar installer</a> for the checks behind these fields. For a rough system size from your bill, use the <a href="../solar-calculator.html">solar size calculator</a>, and to check whether a quote pays back under net billing, use the <a href="solar-payback-calculator.html">payback calculator</a>.</p>
</section>
<section class="worksheet" aria-labelledby="q-quotes-h">
<div class="head"><h2 id="q-quotes-h">Your quotes</h2><p class="hint">Fill in two or three columns. Leave a field blank if the quote does not state it.</p></div>
<div id="quote-form" class="quote-form" role="group" aria-labelledby="q-quotes-h" data-clarity-mask="true">
<div class="q-quotes">{fieldsets}</div>
<div class="actions no-print">
<button class="btn" type="button" id="q-compare">Compare quotes</button>
<button class="btn ghost" type="button" id="q-print">Print / save as PDF</button>
<button class="btn ghost" type="button" id="q-clear">Clear worksheet</button>
</div>
<p class="err" id="q-error" role="alert" tabindex="-1" hidden></p>
<p class="hint" id="q-privacy">The worksheet does not save or send the quote figures you enter. The page still uses ProChuno&rsquo;s standard analytics; worksheet fields and results are masked from session replay. Reloading or closing the tab clears the figures.</p>
<noscript><p class="err">The comparison needs JavaScript. This worksheet does not send anything to a server.</p></noscript>
</div>
</section>
<section class="panel qresult" id="q-result" aria-labelledby="q-result-h" tabindex="-1" data-clarity-mask="true" hidden>
<div class="head"><h2 id="q-result-h">Comparison</h2></div>
<p class="q-print-only">User-entered worksheet. ProChuno has not verified these figures or the quotes. Get a site survey and a written scope from each installer.</p>
<p id="q-status" class="note" role="status" aria-live="polite"></p>
<p id="q-likeforlike" class="note"></p>
<p class="note">Quotes are shown in the order you entered them. Cost per kWp is arithmetic only and does not account for scope, equipment, warranties or workmanship. No quote is ranked or endorsed.</p>
<div class="table-scroll" role="region" aria-labelledby="q-table-h" tabindex="0">
<table class="q-table">
<caption id="q-table-h">Quote comparison</caption>
<thead><tr id="q-head-row"></tr></thead>
<tbody id="q-rows"></tbody>
</table>
</div>
<p class="worksheet-caveat"><strong>What this does not do.</strong> It does not check the design, the equipment, the installer&rsquo;s work or the certificate. It is not a technical review or an approval of any quote. Figures are only as good as what you enter. Ask each installer for a site survey, a written scope and model numbers, and confirm certificate status with the company and PPIB.</p>
</section>
<script>
{worksheet_js}
</script>""".format(fieldsets=fieldsets, worksheet_js=WORKSHEET_JS)
    return {
        "fname": "tools/solar-quote-comparison.html",
        "title": title,
        "desc": description,
        "inner": inner,
        "ld": _page_graph(site, canonical, "Solar quote comparison worksheet", description),
        "extra": SOLAR_CSS,
    }


def _guide_page(ctx):
    site = ctx["site"]
    canonical = site + "guides/choose-solar-installer.html"
    title = "How to choose a solar installer in Pakistan | ProChuno"
    description = (
        "A practical checklist for comparing solar quotes in Pakistan: equal size and backup, "
        "itemized scope, model numbers, written warranties, certificate status, payment milestones "
        "and exclusions."
    )
    inner = """<p class="crumb"><a href="../index.html">Home</a> / Choosing a solar installer</p>
<header class="phead">
<h1>Choosing a solar installer in Pakistan</h1>
<p class="note">A practical checklist for comparing written quotes, checking certificate status and agreeing payment stages before you sign.</p>
</header>
<div class="guide">
<section class="guide-answer" aria-labelledby="g-answer-h">
<h2 id="g-answer-h">The short answer</h2>
<p>Compare written quotes for the same system size and backup. Ask for an itemized scope, exact model numbers and written warranties. Request a site survey before the final quote. Check the certificate number, category and printed validity date, then confirm the current status with the company and PPIB because a local list can be out of date. Agree payment milestones and exclusions in writing before you pay.</p>
<p>ProChuno is an independent directory, not a certification or workmanship rating. Its listing order reflects registry and listed-service details; it does not endorse an installer or a quote.</p>
</section>

<section aria-labelledby="g-size-h">
<h2 id="g-size-h">1. Compare equal system size and backup</h2>
<p>A total is only comparable when it covers the same system. Ask every installer to quote the same array size in kWp, the same inverter type and capacity, the same battery usable capacity in kWh, and the same backup circuits or loads.</p>
<ul class="checks">
<li><strong>Array size:</strong> compare kWp, not the number of panels alone. Panel wattage and count can differ.</li>
<li><strong>Backup:</strong> compare usable battery kWh, not nominal kWh, and list the circuits or appliances the battery is meant to support.</li>
<li><strong>Inverter:</strong> compare type and capacity, and ask whether a battery can be added later.</li>
<li>If one quote is smaller or has no battery, treat the totals as different products rather than a direct comparison.</li>
</ul>
<p>Use the <a href="../solar-calculator.html">solar size calculator</a> for a rough size from your monthly units. It is an estimate, not a design or a quote.</p>
</section>

<section aria-labelledby="g-itemize-h">
<h2 id="g-itemize-h">2. Ask for an itemized quote</h2>
<p>A single lump sum hides what is included. Ask for each of these lines to say included, extra cost, or excluded in writing.</p>
<div class="table-scroll" role="region" aria-label="Items to ask for in a written solar quote" tabindex="0">
<table class="guide-table">
<caption>What a written quote should itemize</caption>
<thead><tr><th scope="col">Item</th><th scope="col">Ask the installer to state in writing</th></tr></thead>
<tbody>
<tr><th scope="row">Panels</th><td>Brand, model, wattage, quantity and the panel warranty.</td></tr>
<tr><th scope="row">Inverter</th><td>Brand, model, type, capacity and the inverter warranty.</td></tr>
<tr><th scope="row">Battery</th><td>Brand, model, chemistry, usable kWh and the battery warranty, or a clear statement that no battery is included.</td></tr>
<tr><th scope="row">Mounting structure</th><td>Structure type and material, roof fixings, and who makes good or waterproofs the roof.</td></tr>
<tr><th scope="row">Wiring and cabling</th><td>Cable types and routes, and whether extra cable is included.</td></tr>
<tr><th scope="row">Protection</th><td>Breakers, isolators, earthing and surge protection included in the scope.</td></tr>
<tr><th scope="row">Labor and commissioning</th><td>Installation labor, testing, commissioning, labeling and handover.</td></tr>
<tr><th scope="row">Taxes</th><td>Which taxes are included in the total and which are added later.</td></tr>
<tr><th scope="row">Paperwork and handover</th><td>Who completes the utility or regulatory application, inspections and handover documents, and which fees are included.</td></tr>
<tr><th scope="row">Exclusions</th><td>Every item the installer will not supply, install or pay for.</td></tr>
</tbody>
</table>
</div>
</section>

<section aria-labelledby="g-models-h">
<h2 id="g-models-h">3. Check model numbers and written warranties</h2>
<p>Record the exact brand and model for the panels, inverter, battery and mounting system. At delivery, compare the model and serial numbers with the quote and the warranty documents.</p>
<p>Ask for the warranty terms in writing: start date, duration, who honors the warranty, what is covered, what is excluded, and whether labor, transport or replacement is included. A manufacturer&rsquo;s warranty is not the same as the installer&rsquo;s workmanship warranty.</p>
<ul class="checks">
<li>Ask for a written workmanship warranty and the process for making a claim.</li>
<li>Keep the model numbers, serial numbers, invoices and handover documents together.</li>
<li>If a term is only spoken, ask for it in the quote or an attached annex.</li>
</ul>
</section>

<section aria-labelledby="g-survey-h">
<h2 id="g-survey-h">4. Request a site survey and a written scope</h2>
<p>A phone estimate is not a site survey. Ask for a visit before the final quote, and ask what the survey will cover.</p>
<ul class="checks">
<li>Roof condition, mounting points and any structural work the installer will or will not do.</li>
<li>Shading, panel layout, cable route, inverter and battery location, ventilation and access.</li>
<li>Earthing, isolation, surge protection, breaker positions and the connection point.</li>
<li>Work that is excluded, and who is responsible for making good, waterproofing and removing waste.</li>
</ul>
<p>Attach the written scope to the quote. If the survey changes the scope, ask for a revised written quote. A qualified installer should confirm the design; this checklist is not a technical review.</p>
</section>

<section aria-labelledby="g-cert-h">
<h2 id="g-cert-h">5. Check certificate status with the company and PPIB</h2>
<p>Installers who connect rooftop systems to the grid must be certified under the AEDB (Certification) Regulations, 2021. The category limits the system size: C-1 covers any size, C-2 up to 500 kW and C-3 up to 250 kW. Ask for a copy of the current certificate and match the company name, category and certificate number.</p>
<p>ProChuno&rsquo;s directory records the certificate number, category, the validity date printed on the PPIB list and the source list. The methodology page records the import date for those lists. That record is a snapshot, not live verification. The list ProChuno holds may be out of date, and a printed validity date can pass. Confirm the current certificate with the company and PPIB before you pay.</p>
<p><a href="../tools/installer-certificate-check.html">Search the certificate records and see how to check one on PPIB&rsquo;s list</a>.</p>
<p><a href="{ppib}" target="_blank" rel="noopener">PPIB certified installer lists</a> &middot; <a href="{aedb}" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a> &middot; <a href="../methodology.html">ProChuno methodology and source dates</a></p>
</section>

<section aria-labelledby="g-payment-h">
<h2 id="g-payment-h">6. Compare payment milestones and exclusions</h2>
<p>Ask for a written payment schedule tied to milestones, not just dates. Do not pay the full amount before the system is commissioned and the handover documents are complete.</p>
<ul class="checks">
<li>Advance and equipment order.</li>
<li>Delivery, with model and serial numbers checked against the quote.</li>
<li>Mounting, wiring and protection progress.</li>
<li>Commissioning, testing and handover.</li>
<li>Final payment after the agreed documents and any utility paperwork are complete.</li>
</ul>
<p>Ask what is excluded. Common exclusions include roof repair or waterproofing, scaffolding or lifting, extra cable, trenching, transport or travel, utility application fees, meters, taxes, batteries, monitoring and maintenance. An exclusion is not automatically a problem, but it changes the real cost and should be written down.</p>
<p>Do not sign a blank or incomplete payment schedule. Keep every version of the quote and note what changed.</p>
</section>

<section aria-labelledby="g-worksheet-h">
<h2 id="g-worksheet-h">7. Put the quotes side by side</h2>
<p>Need the quotes in the first place? <a href="../get-quotes.html">Ask ProChuno for three written quotes</a> from installers currently listed for your city; the list is free to use and nobody is ranked or recommended.</p>
<p>Use the <a href="../tools/solar-quote-comparison.html">solar quote comparison worksheet</a> to record two or three written quotes. It runs in your browser, and the page does not upload or save the figures. It shows cost per kWp and the gaps you have not recorded only when a quote has a positive total and system size. For a sense of current panel and battery rates before you negotiate, see <a href="solar-system-prices-pakistan.html">solar prices in Pakistan</a>.</p>
</section>

<section aria-labelledby="g-prochuno-h">
<h2 id="g-prochuno-h">8. What ProChuno is and is not</h2>
<p>ProChuno is an independent directory built from PPIB&rsquo;s published lists of installers certified under the AEDB (Certification) Regulations, 2021. A listing is a registry record, not a certification by ProChuno, a workmanship rating or an endorsement. ProChuno does not rank installers by quality and does not endorse a quote.</p>
<p>Directory counts, categories and validity labels come from ProChuno&rsquo;s own import of those lists. The <a href="../methodology.html">methodology page</a> explains the sources, import dates, city and coverage rules, and how to report a correction. The <a href="../index.html#installers">installer directory</a> holds the individual records.</p>
</section>

<section class="guide-sources" aria-labelledby="g-sources-h">
<h2 id="g-sources-h">Sources used on this page</h2>
<ul class="srclist">
<li><a href="{ppib}" target="_blank" rel="noopener">PPIB certified installer lists</a> for certificate numbers, categories, validity dates and source-list dates.</li>
<li><a href="{aedb}" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a> for the certification categories and system-size limits.</li>
<li><a href="../methodology.html">ProChuno methodology and sources</a> for how the directory imports and labels those lists.</li>
<li><a href="../index.html#installers">ProChuno installer directory</a> for the individual records.</li>
</ul>
<p class="note">These are the references used by the directory. They are not endorsements of any installer or quote.</p>
</section>
</div>""".format(ppib=PPIB_FOLDER, aedb=AEDB_REGS)
    return {
        "fname": "guides/choose-solar-installer.html",
        "title": title,
        "desc": description,
        "inner": inner,
        "ld": _page_graph(site, canonical, "Choosing a solar installer in Pakistan", description),
        "extra": SOLAR_CSS,
    }


def build_pages(ctx):
    return [_worksheet_page(ctx), _guide_page(ctx)]
