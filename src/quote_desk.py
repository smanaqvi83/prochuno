"""Quote desk: get-quotes.html and its thank-you page.

A homeowner sends their requirement once; ProChuno passes it to up to three
certified installers who are currently listed, and the homeowner compares three
written quotes. The form posts to Web3Forms when a key is set in src/forms.json, otherwise Netlify Forms (see formcfg.py); the
WhatsApp button carries the same answers so the desk still works if the form is
not yet wired up.

Editorial rules honoured here: ProChuno does not rank or endorse installers, the
page promises only what a manual desk can deliver, and it carries no rupee
figures or installer counts of its own.

Call build_pages(ctx) from build.py; ctx carries 'site', 'today' and 'cities'.
"""

import datetime
import html

import formcfg

FNAME = "get-quotes.html"
THANKS_FNAME = "thanks-quote.html"
WA_NUM = "923254967648"

NEEDS = [
    ("Home rooftop", "Home rooftop"),
    ("Shop or office", "Shop or office"),
    ("Factory or large site", "Factory or large site"),
    ("Tubewell or farm", "Tubewell or farm"),
    ("Batteries for an existing system", "Batteries for an existing system"),
    ("Not sure yet", "Not sure yet"),
]

SIZES = [
    ("", "Not sure, please advise"),
    ("Up to 5 kW", "Up to 5 kW"),
    ("5 to 15 kW", "5 to 15 kW"),
    ("15 to 250 kW", "15 to 250 kW"),
    ("Above 250 kW", "Above 250 kW"),
]

ROOFS = [
    ("", "Not sure"),
    ("Concrete roof", "Concrete roof"),
    ("Tin or metal sheet", "Tin or metal sheet"),
    ("Ground or open land", "Ground or open land"),
]

TIMES = [
    ("", "Not sure yet"),
    ("This month", "This month"),
    ("In 1 to 3 months", "In 1 to 3 months"),
    ("Just comparing prices", "Just comparing prices"),
]

FORM_JS = """(function(){
  var f = document.getElementById('quote-form');
  if(!f) return;
  var wa = document.getElementById('q-wa');
  function val(k){
    var el = f.querySelector('[name="'+k+'"]');
    if(!el) return '';
    if(el.type === 'checkbox') return el.checked ? 'yes' : '';
    return String(el.value || '').trim();
  }
  function label(k){
    var el = f.querySelector('[name="'+k+'"]');
    if(!el || !el.selectedOptions || !el.selectedOptions.length) return val(k);
    return el.selectedOptions[0].textContent.trim();
  }
  function build(){
    var lines = ['Assalam o Alaikum, I would like 3 written quotes for solar.'];
    var need = label('need'); if(need) lines.push('Need: ' + need + '.');
    var city = val('city'); if(city) lines.push('City: ' + city + '.');
    var units = val('units'); if(units) lines.push('Monthly units: ' + units + '.');
    var size = label('size'); if(size) lines.push('Size: ' + size + '.');
    var roof = label('roof'); if(roof) lines.push('Roof: ' + roof + '.');
    var when = label('timeline'); if(when) lines.push('When: ' + when + '.');
    var name = val('name'); if(name) lines.push('Name: ' + name + '.');
    var notes = val('notes'); if(notes) lines.push('Notes: ' + notes);
    return lines.join('\\n');
  }
  function sync(){
    if(!wa) return;
    wa.href = 'https://wa.me/__WANUM__?text=' + encodeURIComponent(build());
  }
  f.addEventListener('input', sync);
  f.addEventListener('change', sync);
  sync();

  // GA4 events for the two actions that matter on this page (see the traffic
  // plan's measurement section). Guarded: gtag only exists on prochuno.com.
  f.addEventListener('submit', function () {
    if (window.gtag) { try { gtag('event', 'quote_request_submit', { need: label('need'), city: val('city') }); } catch (e) {} }
  });
  if (wa) wa.addEventListener('click', function () {
    if (window.gtag) { try { gtag('event', 'quote_whatsapp_click', {}); } catch (e) {} }
  });
})();"""


def E(text):
    return html.escape(str("" if text is None else text), quote=True)


def _options(items):
    return "".join('<option value="%s">%s</option>' % (E(v), E(t)) for v, t in items)


def _field(name, label, control, hint="", required=False, wrap="field"):
    req = ' required' if required else ""
    mark = "" if required else ' <span class="hint-inline">(optional)</span>'
    hint_html = '<p class="hint">%s</p>' % hint if hint else ""
    return (
        '<div class="%s"><label for="%s">%s%s</label>%s%s</div>'
        % (wrap, "q-" + name, E(label), mark, control.replace("%REQ%", req), hint_html)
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


QUOTE_CSS = """<style>
/* Quote desk: page-scoped styles only. */
.quote-lead{max-width:78ch}
.qd-steps{display:grid;gap:14px;grid-template-columns:1fr;margin:6px 0 0}
@media (min-width:720px){.qd-steps{grid-template-columns:repeat(3,1fr)}}
.qd-step{border:1px solid var(--line);border-radius:var(--radius-card,14px);padding:16px;background:var(--surface)}
.qd-step b{display:block;font:800 .78rem/1 var(--font);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.qd-step p{margin:0;font-size:.95rem}
.quote-form{display:grid;gap:16px;min-width:0}
.quote-form .field{display:grid;align-content:start;gap:6px}
.quote-form .field>input,.quote-form .field>select,.quote-form .field>textarea{box-sizing:border-box;width:100%;min-height:46px;font:inherit;padding:10px 12px;border:1.5px solid var(--input-border,var(--line-strong));border-radius:var(--radius-pill,8px);background:var(--input-bg,var(--surface));color:var(--ink)}
.quote-form .field>textarea{min-height:88px;resize:vertical}
.quote-form fieldset{border:1px solid var(--line);border-radius:var(--radius-card,12px);padding:20px;margin:0;display:grid;gap:14px;min-width:0;background:var(--paper)}
.quote-form legend{font:800 1.02rem/1.2 var(--font);padding:0 6px;color:var(--ink)}
.q-row2{display:grid;gap:14px;grid-template-columns:1fr}
@media (min-width:720px){.q-row2{grid-template-columns:1fr 1fr}}
.hint-inline{font-weight:400;color:var(--muted);font-size:.85em}
.q-consent{display:grid;grid-template-columns:auto 1fr;gap:10px;align-items:start;font-size:.95rem;line-height:1.5}
.q-consent input{margin-top:.3em;width:20px;height:20px}
.q-alt{margin-top:6px}
.q-assure{margin:0;padding:12px 14px;border:1px solid var(--line-strong);border-radius:var(--radius-card,12px);background:var(--sun-soft);color:var(--ink);font-size:.9rem;line-height:1.5;max-width:78ch}
</style>"""


def build_pages(ctx):
    site = ctx["site"]
    today = ctx["today"]
    cities = ctx["cities"]
    canonical = site + FNAME
    title = "Solar quotes from certified installers in Pakistan | ProChuno"
    description = (
        "Send your bill details once; up to three AEDB-certified solar installers in your city get "
        "the request so you can compare written quotes. Free for homeowners."
    )
    city_opts = '<option value="">Choose your city</option>' + "".join(
        '<option value="%s">%s</option>' % (E(c), E(c)) for c in cities
    ) + '<option value="Other city">Other city</option>'

    form = """{form_open}
<p class="hidden-field"><label for="q-bot">Leave this field empty: <input id="q-bot" name="bot-field" tabindex="-1" autocomplete="off"></label></p>
<fieldset>
<legend>What do you need?</legend>
<div class="q-row2">
{need_field}
{city_field}
</div>
<div class="q-row2">
{units_field}
{size_field}
</div>
<div class="q-row2">
{roof_field}
{time_field}
</div>
</fieldset>
<fieldset>
<legend>How we reach you</legend>
<div class="q-row2">
{name_field}
{wa_field}
</div>
{notes_field}
<label class="q-consent" for="q-consent"><input id="q-consent" type="checkbox" name="consent" value="yes" required>
<span>I agree that ProChuno may share this request with up to three installers, and that they may contact me on WhatsApp or by phone. I have read the <a href="privacy.html">privacy page</a>.</span></label>
</fieldset>
<div class="actions no-print">
<button class="btn" type="submit">Send my request</button>
<a class="btn ghost q-wa" id="q-wa" href="https://wa.me/{wa_num}" target="_blank" rel="noopener">Or send it on WhatsApp</a>
</div>
<p class="hint">One request, three installers. If the form does not work, use the WhatsApp button: it carries the same answers.</p>
<p class="hint" id="q-form-note">Nothing is charged to you. ProChuno does not take a commission on your system and does not act as your agent.</p>
</form>""".format(
        form_open=formcfg.form_open('quote-request', 'id="quote-form" class="quote-form"', '/' + THANKS_FNAME, site + THANKS_FNAME, 'New solar quote request'),
        wa_num=WA_NUM,
        need_field=_field(
            "need", "What do you need solar for?", '<select id="q-need" name="need"%REQ%>' + _options(NEEDS) + "</select>", required=True
        ),
        city_field=_field(
            "city", "Which city is the site in?", '<select id="q-city" name="city"%REQ%>' + city_opts + "</select>",
            hint="Choose the city where the roof or site is, not where you live.", required=True
        ),
        units_field=_field(
            "units", "Monthly electricity units", '<input id="q-units" name="units" type="number" inputmode="numeric" min="0" max="100000" step="1"%REQ%>',
            hint="Find “Units consumed” on your bill. An average of your last 6 to 12 bills is more useful than one month."
        ),
        size_field=_field(
            "size", "Roughly what size system?", '<select id="q-size" name="size"%REQ%>' + _options(SIZES) + "</select>",
            hint="Not sure? Leave it blank and the installers will advise. The <a href=\"solar-calculator.html\">size calculator</a> gives a rough number from your bill."
        ),
        roof_field=_field(
            "roof", "Roof or mounting", '<select id="q-roof" name="roof"%REQ%>' + _options(ROOFS) + "</select>"
        ),
        time_field=_field(
            "timeline", "When do you want it installed?", '<select id="q-timeline" name="timeline"%REQ%>' + _options(TIMES) + "</select>"
        ),
        name_field=_field("name", "Your name", '<input id="q-name" name="name" type="text" autocomplete="name"%REQ%>', required=True),
        wa_field=_field(
            "whatsapp", "WhatsApp number", '<input id="q-whatsapp" name="whatsapp" type="tel" inputmode="tel" autocomplete="tel" placeholder="03xx xxxxxxx"%REQ%>',
            hint="Installers contact you here. Use the number that has WhatsApp.", required=True
        ),
        notes_field=_field(
            "notes", "Anything else we should know?",
            '<textarea id="q-notes" name="notes" rows="3" placeholder="Load-shedding hours, an existing inverter, a quote you already have, a budget…"%REQ%></textarea>'
        ),
    )

    inner = """<p class="crumb"><a href="index.html">Home</a> / Get 3 written quotes</p>
<header class="phead">
<h1>Get three written quotes from certified installers</h1>
<p class="note quote-lead">Send your details once. ProChuno passes your request to up to three solar installers that are currently listed in our directory for your city, so you can compare three written quotes for the same size and backup. Free for homeowners.</p>
</header>

<section class="panel" aria-labelledby="qd-how-h">
<h2 id="qd-how-h">How it works</h2>
<div class="qd-steps">
<div class="qd-step"><b>1 · You tell us once</b><p>City, monthly units, and roughly what you need. Two minutes. No account, no documents.</p></div>
<div class="qd-step"><b>2 · We pass it on</b><p>Up to three installers whose current listing covers your city receive the same brief. They contact you directly on WhatsApp.</p></div>
<div class="qd-step"><b>3 · You compare</b><p>Ask each for a written quote for the same size and backup, then line them up in the <a href="tools/solar-quote-comparison.html">quote comparison worksheet</a>.</p></div>
</div>
</section>

<section class="panel" aria-labelledby="qd-form-h">
<h2 id="qd-form-h">Your request</h2>
<form_slot>
</section>

<section aria-labelledby="qd-ask-h">
<h2 id="qd-ask-h">What we ask, and why</h2>
<div class="table-scroll">
<table>
<thead><tr><th scope="col">Question</th><th scope="col">Why it matters</th></tr></thead>
<tbody>
<tr><th scope="row">City of the site</th><td>Installer listings, site visits and the distribution company all depend on where the roof actually is.</td></tr>
<tr><th scope="row">Monthly units</th><td>Gives installers a starting size, so you get comparable quotes instead of three different guesses.</td></tr>
<tr><th scope="row">Roof or mounting</th><td>Concrete, tin and ground mount need different structure, labour and sometimes different equipment.</td></tr>
<tr><th scope="row">WhatsApp number</th><td>It is how installers reach you in Pakistan. We do not publish it and we do not use it for marketing.</td></tr>
</tbody>
</table>
</div>
</section>

<section aria-labelledby="qd-not-h">
<h2 id="qd-not-h">What this is not</h2>
<ul class="checks">
<li><strong>It is not a ranking.</strong> ProChuno does not rank installers by quality and does not choose one for you. Who contacts you depends on your city, your system size and which installers are currently listed.</li>
<li><strong>It is not a quote.</strong> Only the installer can quote. Nobody can price a system without a site survey.</li>
<li><strong>It is not a guarantee of certification.</strong> Check the certificate number and validity date on the installer's ProChuno profile and confirm it with the company and PPIB before you pay.</li>
<li><strong>It is not free of risk.</strong> Ask for a site survey, a written scope, model numbers and a payment schedule tied to milestones. The <a href="guides/choose-solar-installer.html">guide to choosing a solar installer</a> lists the checks.</li>
</ul>
<p class="q-assure"><strong>What we do with your details.</strong> We use them to pass your request to up to three installers and to follow up with you. We do not sell your details, and we do not add you to a marketing list. Ask us to delete your request at any time by emailing <a href="mailto:info@prochuno.com">info@prochuno.com</a>. Full detail on the <a href="privacy.html">privacy page</a>.</p>
</section>

<section aria-labelledby="qd-faq-h">
<h2 id="qd-faq-h">Common questions</h2>
<details class="faq"><summary>Does this cost me anything?</summary><p>No. ProChuno does not charge homeowners and does not take a commission on your system. ProChuno may earn a fee from an installer when an introduction leads to work; that fee never changes who is listed in the directory or the order of the listings.</p></details>
<details class="faq"><summary>How many installers will contact me?</summary><p>Up to three. Keeping it to three means each one has a reason to quote properly, and you can actually compare what you get.</p></details>
<details class="faq"><summary>How quickly will they call?</summary><p>Usually within a working day, but ProChuno does not control an installer's response time. If nobody has contacted you after two working days, message ProChuno on <a href="https://wa.me/{wa_num}" target="_blank" rel="noopener">WhatsApp</a> and we will follow up.</p></details>
<details class="faq"><summary>Will I be added to a marketing list?</summary><p>Not by ProChuno. The installers who receive your request may follow up about your enquiry. Tell them to stop if you are not interested.</p></details>
<details class="faq"><summary>Can I choose which installers see my request?</summary><p>Shortlist them yourself from the <a href="index.html#installers">directory</a> and contact them directly using the call and WhatsApp buttons on their profile. The quote desk is for people who would rather have three installers come to them.</p></details>
</section>

<section class="guide-sources" aria-labelledby="qd-src-h">
<h2 id="qd-src-h">Where the directory data comes from</h2>
<ul class="srclist">
<li>The installer lists behind this directory come from PPIB under the <a href="https://www.ppib.gov.pk/Netmetering/AEDB_Certification_Regulations_2021.pdf" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a>. Source lists and import dates are on the <a href="methodology.html">methodology page</a>.</li>
<li>System-size help uses the <a href="solar-calculator.html">solar size calculator</a>; payback arithmetic is on the <a href="tools/solar-payback-calculator.html">payback calculator</a>.</li>
<li>Rules for connecting to the grid are explained in the <a href="guides/net-metering-pakistan.html">net metering and net billing guide</a>.</li>
</ul>
</section>""".format(wa_num=WA_NUM).replace("<form_slot>", form)

    inner = inner + "<script>\n" + FORM_JS.replace("__WANUM__", WA_NUM) + "\n</script>"

    thanks_inner = """<header class="phead">
<h1>Request received</h1>
<p class="note">Thank you. ProChuno will pass your request to up to three certified installers that are currently listed in your city. They will contact you on WhatsApp.</p>
<p>If nobody has contacted you within two working days, message ProChuno on <a href="https://wa.me/{wa_num}" target="_blank" rel="noopener">WhatsApp</a> and we will follow up.</p>
<p>While you wait: get a rough system size from the <a href="solar-calculator.html">size calculator</a>, check what a payback looks like under net billing with the <a href="tools/solar-payback-calculator.html">payback calculator</a>, and read the <a href="guides/choose-solar-installer.html">guide to choosing a solar installer</a> before you compare quotes.</p>
<p><a class="btn" href="index.html">Back to ProChuno</a></p>
</header>""".format(wa_num=WA_NUM)

    return [
        {
            "fname": FNAME,
            "title": title,
            "desc": description,
            "inner": inner,
            "ld": _page_graph(site, canonical, "Get 3 written quotes", description),
            "extra": QUOTE_CSS,
        },
        {
            "fname": THANKS_FNAME,
            "title": "Request received | ProChuno",
            "desc": "Your solar quote request has been received.",
            "inner": thanks_inner,
            "ld": [],
            "extra": "",
            "robots": "noindex",
        },
    ]
