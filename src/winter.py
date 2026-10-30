"""Winter solar page generation for ProChuno.

Kept in its own module so build.py stays small. Nothing here fetches anything:
the PVGIS values come from the read-only src/winter-pvgis.json that was
supplied by the lead, and every money, heat and payback figure comes from user
input at runtime. There is no invented Pakistani smog, price, provider or
rating anywhere in this file.

The three generated pages are:
  - solar-water-heaters-pakistan.html
  - solar-panel-cleaning-pakistan.html
  - winter-solar-calculator.html

Call build_pages(ctx) from build.py; ctx carries the shared shell values.
"""

import datetime
import html
import json
import re

from winter_services import KNOWN_SERVICES

# Label the three calculator parts as modes, not ARIA tabs.
CALC_MODES = [
    ("generation", "1. Generation &amp; cleaning"),
    ("heating", "2. Daytime heating &amp; battery"),
    ("water", "3. Hot water &amp; payback"),
]

WINTER_MONTHS = [11, 12, 1]
WINTER_MONTH_LABELS = {11: "Nov", 12: "Dec", 1: "Jan"}

SOURCES = {
    "pvgis": ("JRC PVGIS 5.3 user manual",
              "https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-user-manual_en"),
    "soiling": ("NREL: scientists studying solar try solving a dusty problem",
                "https://www.nrel.gov/news/features/2021/scientists-studying-solar-try-solving-a-dusty-problem.html"),
    "heatpump": ("US DOE Building Technologies: heat pump water heaters",
                 "https://bsesc.energy.gov/energy-basics/hvac-heat-pump-water-heaters"),
    "nepra": ("NEPRA legal and regulatory documents",
              "https://nepra.org.pk/Legal.php"),
    "google": ("Google: AI features and your website",
               "https://developers.google.com/search/docs/fundamentals/ai-optimization-guide"),
}

RISK_NOTE = ("PVGIS is a long-term model, not a winter weather forecast and not a measurement of Punjab smog. "
             "The winter tilt is an illustrative geometry comparison (rounded latitude + 15&deg;), not an optimum "
             "or a roof structural recommendation. A qualified professional must check structure, connectors and "
             "wind loading before any mounting change.")

ENQUIRY_NOTE = ("Ask ProChuno whether a relevant supplier or technician is available. This does not book a service "
                "or imply that a listed installer provides it.")


def E(t):
    return html.escape(str("" if t is None else t), quote=True)


def _src(key, extra=""):
    label, url = SOURCES[key]
    tail = f" {extra}" if extra else ""
    return f'<p class="winter-source">Source: <a href="{url}" target="_blank" rel="noopener">{E(label)}</a>.{tail}</p>'


# --------------------------------------------------------------------------- data

def load_pvgis(path="src/winter-pvgis.json"):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def city_names(pvgis):
    return list(pvgis["cities"].keys())


def _series_compact(series):
    return {
        "slope": series["inputs"]["mounting_system"]["fixed"]["slope"]["value"],
        "request_url": series["request_url"],
        "months": [{"month": m["month"], "E_d": m["E_d"], "E_m": m["E_m"]} for m in series["months"]],
    }


def compact_data(pvgis, months=None):
    """Reduced JS data: only the month rows the page actually needs."""
    want = set(months) if months else None
    out = {"retrieved": pvgis.get("retrieved", ""), "source": pvgis.get("source", ""), "cities": {}}
    for name, c in pvgis["cities"].items():
        entry = {"latitude": c["latitude"], "longitude": c["longitude"], "standard": {}, "winter": {}}
        for tilt in ("standard", "winter"):
            s = _series_compact(c[tilt])
            if want is not None:
                by_month = {m["month"]: m for m in s["months"]}
                s["months"] = [by_month[m] for m in months if m in by_month]
            entry[tilt] = s
        out["cities"][name] = entry
    return out


def data_script(obj, elem_id):
    return ('<script type="application/json" id="' + elem_id + '">' +
            json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + '</script>')


def _sum_months(pvgis, city, tilt, months):
    by = {m["month"]: m for m in pvgis["cities"][city][tilt]["months"]}
    return sum(by[m]["E_m"] for m in months if m in by)


def _slope(pvgis, city, tilt):
    return pvgis["cities"][city][tilt]["inputs"]["mounting_system"]["fixed"]["slope"]["value"]


def _initials(pvgis, city):
    lat = pvgis["cities"][city]["latitude"]
    return {"lat": lat, "std": round(lat), "win": round(lat) + 15, "sum": round(lat) - 15}


# --------------------------------------------------------------------------- FAQ

WATER_FAQ = [
    ("How do I size a solar water heater for my home?",
     "Multiply the number of people by an assumed 40 litres each per day, then pick the nearest standard tank: "
     "150, 200 or 300 litres. Above 300 litres needs a custom design rather than a larger standard tank. Confirm "
     "with a site survey and your actual hot-water use."),
    ("Do evacuated tube collectors work on cloudy winter days?",
     "They still collect diffuse light, but output drops sharply in cloud and rain, so a backup element is normal. "
     "Freezing nights need frost protection or drain-back. PVGIS winter radiation is a long-term model, not a "
     "forecast, so treat any winter output figure as an average rather than a guarantee."),
    ("Is an instant electric water heater the same as a storage geyser?",
     "No. A storage geyser heats a tank slowly on a lower element, such as a two-kilowatt example. An instant heater "
     "raises water as it flows and can draw far more than two kilowatts, so check your wiring, breaker and inverter "
     "limit before treating the two as interchangeable."),
    ("How is the payback of a solar water heater calculated?",
     "Payback is the installed cost divided by annual savings minus annual maintenance. Savings come from the share "
     "of water heating you actually cover with solar, priced at your own electricity tariff or avoided gas spend. "
     "If savings do not exceed maintenance, payback is unavailable, not infinite."),
    ("Why does ProChuno not publish a solar water heater price?",
     "There is no substantiated current Pakistani price dataset we can stand behind, and prices move with import "
     "costs and model. The static tables therefore say a dated installed quote is required. Compare written quotes "
     "for the same tank size, collector type, backup element and warranty."),
]

CLEANING_FAQ = [
    ("Does dust really reduce solar output in Pakistan?",
     "Deposited dust and airborne smog both cut output, but they are different things. Soiling builds up on the "
     "glass and can be washed off; smog scatters light and cannot be washed away. We do not publish a Pakistani "
     "soiling percentage because no local measured dataset is available to us."),
    ("Should I wash my solar panels every week?",
     "No fixed interval suits every roof. Rain helps, but dusty spells, nearby fields or industry can leave a film "
     "that rain does not clear. Track your own output and clean when it drops, rather than treating days since "
     "washing as proof of a specific loss percentage."),
    ("Can a sprinkler be used to clean rooftop panels?",
     "A sprinkler request is something to ask a qualified installer about, not a recommendation we make. Water "
     "quality, drainage, roof load, electrical safety and hard-water spots all matter. Manufacturer instructions "
     "and a site check come first, especially near connectors and mounting structures."),
    ("Does tilting panels more in winter increase output?",
     "PVGIS models show that a steeper winter tilt can raise November to January output at several Pakistani "
     "cities, because the sun stays lower. It is an illustrative geometry comparison, not an optimum or a "
     "structural recommendation. Check mounting, wind load and roof condition with a qualified professional "
     "before changing tilt."),
    ("Who should clean or inspect my solar panels?",
     "Ask a qualified technician, and for connector, wiring or structural work insist on one. Manufacturer "
     "instructions govern the panel and mounting system. This page is a request to find out about cleaning or "
     "inspection; it is not a claim that ProChuno or every listed installer provides those services."),
]

CALC_FAQ = [
    ("How many units does a 5kW and 10kW solar system produce in winter in Pakistan?",
     "At Lahore's standard 32-degree tilt, the stored PVGIS model estimates 22.15 daily units for 5 kWp in December and 20.95 in January; 10 kWp doubles those figures. These long-term averages include 14 percent model system losses. Actual output varies with city, weather, shade and site condition."),
    ("How much does winter smog reduce solar panel output in Lahore and Punjab?",
     "There is no measured Punjab smog-loss percentage in this dataset. Airborne smog reduces incoming light, while deposited dirt adds a separate soiling loss. Washing removes deposited dirt, not airborne smog. Enter a measured or assumed percentage in the calculator; a 10 percent scenario is not a city statistic."),
    ("How should I compare electric heating with exporting solar power under net billing?",
     "It can be worthwhile when useful daytime heat replaces grid electricity or LPG spending worth more than the export credit you surrender. It is not always better: appliance demand, inverter limits, actual sunshine and your agreement matter. Compare your own costs and check the applicable NEPRA rules before deciding."),
    ("What is the best winter tilt angle in Lahore, Islamabad and Karachi?",
     "There is no universally best roof angle. Our illustrative winter scenarios use 47 degrees in Lahore, 49 in Islamabad and 40 in Karachi, compared with standard scenarios of 32, 34 and 25 degrees. These are latitude-based comparisons, not optimized designs. Ask a qualified professional to check mounting and wind loads."),
    ("Is a glass-tube solar geyser better than an electric geyser running on solar panels?",
     "An evacuated-tube collector heats water directly, while an electric geyser uses electricity generated by PV panels. The better choice depends on hot-water demand, installed cost, available solar energy and backup needs. Both need realistic cloudy-day planning. Compare tank capacity, warranties and written quotes; neither option wins for every household."),
]



def faq_html(faq, page_class="winter-faq"):
    return "\n".join(
        f'<details class="faq {page_class}"><summary>{E(q)}</summary>'
        f'<p class="aeo-summary">{E(a)}</p></details>' for q, a in faq)


def faq_ld(faq, canonical, ctx):
    return {
        "@type": "FAQPage",
        "@id": canonical + "#faq",
        "isPartOf": {"@id": canonical + "#webpage"},
        "url": canonical,
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq],
    }


# --------------------------------------------------------------------------- schema

def organization_node(ctx):
    site = ctx["site"]
    return {
        "@type": "Organization",
        "@id": site + "#organization",
        "name": "ProChuno",
        "url": site,
        "email": "info@prochuno.com",
        "telephone": "+923254967648",
        "description": "Independent directory of PPIB/AEDB-certified solar installers in Pakistan.",
    }


def _webpage(canonical, ctx, name, desc):
    return {
        "@type": "WebPage",
        "@id": canonical + "#webpage",
        "url": canonical,
        "name": name,
        "description": desc,
        "isPartOf": {"@id": ctx["site"]},
        "publisher": {"@id": ctx["site"] + "#organization"},
        "inLanguage": "en-PK",
    }


def _breadcrumb(canonical, ctx, name):
    return {
        "@type": "BreadcrumbList",
        "@id": canonical + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": ctx["site"]},
            {"@type": "ListItem", "position": 2, "name": name, "item": canonical},
        ],
    }


def _service(canonical, ctx, slug, name, desc):
    # Do not publish a Service entity for a category with no evidenced provider.
    # ProChuno remains the publisher/directory, never the claimed provider.
    if not ctx["winter_counts"].get(slug):
        return None
    return {
        "@type": "Service",
        "@id": canonical + "#service-" + slug,
        "name": name,
        "serviceType": name,
        "description": desc,
        "areaServed": {"@type": "Country", "name": "Pakistan"},
        "publisher": {"@id": ctx["site"] + "#organization"},
        "mainEntityOfPage": {"@id": canonical + "#webpage"},
    }


def _itemlist(canonical, name, items):
    return {
        "@type": "ItemList",
        "@id": canonical + "#itemlist",
        "name": name,
        "numberOfItems": len(items),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": it["name"], "description": it["description"]}
            for i, it in enumerate(items)
        ],
    }


def _graph(*nodes):
    return {"@context": "https://schema.org", "@graph": [node for node in nodes if node is not None]}


# --------------------------------------------------------------------------- tables

WATER_OPTIONS = [
    {"name": "Evacuated tube collector, 150 L", "capacity": "150 litres",
     "power": "Backup element: check model nameplate; 1.5 to 2 kW is an example only",
     "assumption": "Up to 3 people at 40 L/person/day",
     "limits": "Backup element for cloudy spells; freeze protection needed; cloud output is not guaranteed",
     "price": "Dated installed quote required"},
    {"name": "Evacuated tube collector, 200 L", "capacity": "200 litres",
     "power": "Backup element: check model nameplate; 1.5 to 2 kW is an example only",
     "assumption": "Up to 5 people at 40 L/person/day",
     "limits": "Backup element for cloudy spells; freeze protection needed; cloud output is not guaranteed",
     "price": "Dated installed quote required"},
    {"name": "Evacuated tube collector, 300 L", "capacity": "300 litres",
     "power": "Backup element: 2 to 3 kW example only; check nameplate",
     "assumption": "Up to 7 people at 40 L/person/day",
     "limits": "Larger roof area and weight; backup element; freeze protection needed",
     "price": "Dated installed quote required"},
    {"name": "Electric storage geyser", "capacity": "Model dependent; ask for specifications",
     "power": "2 kW element example only; check nameplate",
     "assumption": "Tank sized to the household; heats on grid or solar",
     "limits": "Works at night; running cost depends on your own tariff",
     "price": "Dated installed quote required"},
    {"name": "Electric instant heater", "capacity": "No storage tank",
     "power": "Often draws well above 2 kW; read the model nameplate",
     "assumption": "Sized to flow rate, not litres stored",
     "limits": "High concurrent load; may exceed a small inverter or breaker",
     "price": "Dated installed quote required"},
    {"name": "Heat pump water heater", "capacity": "Model dependent; ask for specifications",
     "power": "0.5 to 1.5 kW input example only; check nameplate",
     "assumption": "Works best in a warm, ventilated space",
     "limits": "Needs suitable space; less effective in cold outdoor air",
     "price": "Dated installed quote required"},
]


def water_table():
    head = ["System", "Capacity", "Example / nameplate power", "Sizing assumption", "Winter / cloud / backup limits", "Price"]
    rows = "".join(
        "<tr>" + "".join(f"<td>{E(o[k])}</td>" for k in
                         ("name", "capacity", "power", "assumption", "limits", "price")) + "</tr>"
        for o in WATER_OPTIONS)
    return (f'<div class="table-scroll" role="region" aria-label="Water heating options comparison" tabindex="0">'
            f'<table class="winter-table"><caption>Water heating options: what fits, and what limits each one</caption>'
            f'<thead><tr>' + "".join(f"<th scope=\"col\">{E(h)}</th>" for h in head) + "</tr></thead>"
            f"<tbody>{rows}</tbody></table></div>")


def cleaning_city_table(pvgis):
    cities = city_names(pvgis)
    head = ["City", "Latitude", "Standard tilt", "Winter tilt", "Summer tilt (heuristic)",
            "Nov\u2013Jan standard kWh/kWp", "Nov\u2013Jan winter kWh/kWp", "Measured local soiling loss (%)"]
    rows = []
    for c in cities:
        ini = _initials(pvgis, c)
        std = _sum_months(pvgis, c, "standard", WINTER_MONTHS)
        win = _sum_months(pvgis, c, "winter", WINTER_MONTHS)
        rows.append(
            f"<tr><th scope=\"row\">{E(c)}</th><td>{ini['lat']:.2f}</td>"
            f"<td>{ini['std']}&deg;</td><td>{ini['win']}&deg;</td>"
            f"<td>{ini['sum']}&deg; <span class=\"winter-tag\">heuristic</span></td>"
            f"<td>{std:.2f}</td><td>{win:.2f}</td><td>Not available</td></tr>")
    return (f'<div class="table-scroll" role="region" aria-label="City tilt scenarios and modeled winter yield" tabindex="0">'
            f'<table class="winter-table"><caption>City tilt scenarios (standard = rounded latitude, winter = latitude + 15&deg;) '
            f'and modeled PVGIS Nov\u2013Jan yield for 1 kWp</caption>'
            f'<thead><tr>' + "".join(f"<th scope=\"col\">{E(h)}</th>" for h in head) + "</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")


def cleaning_compare_table(pvgis):
    cities = ["Lahore", "Islamabad"]
    months = WINTER_MONTHS
    head = ["City", "Tilt"] + [WINTER_MONTH_LABELS[m] for m in months] + ["Nov\u2013Jan total"]
    rows = []
    for c in cities:
        for tilt in ("standard", "winter"):
            by = {m["month"]: m for m in pvgis["cities"][c][tilt]["months"]}
            kwhs = [by[m]["E_m"] * 10 for m in months]
            label = "Standard (rounded latitude)" if tilt == "standard" else "Winter (latitude + 15&deg;)"
            cells = "".join(f"<td>{v:,.1f}</td>" for v in kwhs)
            rows.append(f'<tr><th scope="row">{E(c)}</th><td>{label}</td>{cells}<td>{sum(kwhs):,.1f}</td></tr>')
    return (f'<div class="table-scroll" role="region" aria-label="10 kW Lahore and Islamabad November to January comparison" tabindex="0">'
            f'<table class="winter-table"><caption>10 kWp modeled PVGIS output, November to January, kWh</caption>'
            f'<thead><tr>' + "".join(f"<th scope=\"col\">{E(h)}</th>" for h in head) + "</tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")


# --------------------------------------------------------------------------- forms

def _num(fid, label, attrs, hint="", required=True, name=None):
    req = ' required' if required else ''
    nm = f' name="{E(name)}"' if name else ''
    h = f'<p class="hint">{hint}</p>' if hint else ''
    return (f'<div class="field"><label for="{fid}">{E(label)}</label>'
            f'<input id="{fid}" type="number" inputmode="decimal" autocomplete="off"{nm} '
            f'{attrs}{req}>{h}</div>')


def _select(fid, label, options, selected=None, hint="", name=None):
    nm = f' name="{E(name)}"' if name else ''
    opts = "".join(
        f'<option value="{E(v)}"' + (' selected' if v == selected else '') + f'>{E(t)}</option>'
        for v, t in options)
    h = f'<p class="hint">{hint}</p>' if hint else ''
    return (f'<div class="field"><label for="{fid}">{E(label)}</label>'
            f'<select id="{fid}"{nm}>{opts}</select>{h}</div>')


def _service_cards(cards):
    out = []
    for c in cards:
        out.append(
            f'<li class="winter-card"><h3>{E(c["name"])}</h3><p>{E(c["desc"])}</p>'
            f'<button type="button" class="btn wa" data-winter-ask="{E(c["name"])}" data-winter-message="{E(c["message"])}">'
            f'{c.get("icon", "")}Ask if available</button></li>')
    return f'<ul class="winter-cards">{"".join(out)}</ul>'


def enquiry_form(ctx, request_label):
    return f'''<form class="winter-enquiry" data-winter-enquiry data-wa="{E(ctx['wa_num'])}" data-request="{E(request_label)}">
<p class="winter-note">{ENQUIRY_NOTE}</p>
<div class="row">
<div class="field"><label for="we-city">Your city (optional)</label><input id="we-city" type="text" autocomplete="address-level2" placeholder="e.g. Lahore"></div>
<div class="field"><label for="we-size">System size in kW (optional, if known)</label><input id="we-size" type="number" min="0" step="0.1" inputmode="decimal" autocomplete="off" placeholder="e.g. 5"></div>
</div>
<p class="hint">Leave a field blank and the WhatsApp message asks you for it rather than guessing.</p>
<p class="err" id="we-err" role="alert" hidden></p>
<button type="button" class="btn wa" id="we-go">Ask about availability on WhatsApp</button>
</form>'''


def provider_note(ctx, service):
    """Visible availability based only on the website-evidence registry."""
    count = ctx["winter_counts"].get(service, 0)
    label = E(KNOWN_SERVICES[service].lower())
    if count:
        return (f'<p class="winter-note">{count} listed provider(s) have company-website evidence for '
                f'{label}. This confirms a website claim, not current PPIB certification. '
                'Check the certificate date on each listing and confirm service availability directly.</p>')
    return (f'<p class="winter-note">No provider for {label} has been verified in '
            'the ProChuno directory yet. The guide and calculator remain usable; contact a listed company '
            'directly to ask what it offers. ProChuno cannot promise a referral or quote.</p>')


def inventory_note(ctx):
    if any(ctx["winter_counts"].values()):
        return ""
    return ('<p class="winter-note">No winter-specific product or service provider has been verified '
            'in this directory yet. These planning tools do not imply supplier availability.</p>')


# --------------------------------------------------------------------------- widget / context sections

def home_widget_section(ctx):
    """Compact home winter section with a small generation widget."""
    p = ""
    links = (
        f'<ul class="winter-links">'
        f'<li><a href="{p}solar-water-heaters-pakistan.html">Solar water heaters in Pakistan</a></li>'
        f'<li><a href="{p}solar-panel-cleaning-pakistan.html">Solar panel cleaning and soiling</a></li>'
        f'<li><a href="{p}winter-solar-calculator.html">Winter solar calculator</a></li>'
        f'</ul>')
    city_opts = "".join(f'<option value="{E(c)}">{E(c)}</option>' for c in city_names(ctx["pvgis"]))
    return f'''<section class="block winter winter-home" id="winter" data-winter-widget data-wa="{E(ctx['wa_num'])}" aria-labelledby="winter-h">
<div class="head"><h2 id="winter-h">Winter solar in Pakistan</h2><a href="{p}winter-solar-calculator.html">Open the full calculator</a></div>
<p>Modeled PVGIS winter output, soiling as your own assumption, and what a tilted array can recover. A small estimate now; the three-part calculator adds heating, battery and hot-water payback.</p>
{inventory_note(ctx)}
{links}
<form class="winter-widget" id="winter-widget-form">
<div class="row">
<div class="field"><label for="wh-city">City (modeled)</label><select id="wh-city">{city_opts}</select></div>
<div class="field"><label for="wh-kwp">System size (kWp)</label><input id="wh-kwp" type="number" min="0.1" max="1000" step="0.1" inputmode="decimal" value="5" autocomplete="off"></div>
<div class="field"><label for="wh-soil">Additional soiling (%), an assumption</label><input id="wh-soil" type="number" min="0" max="100" step="1" inputmode="numeric" value="0" autocomplete="off"></div>
</div>
<button type="submit" class="btn">Estimate winter generation</button>
<p class="err" id="wh-err" role="alert" hidden></p>
<div class="result" id="wh-out" aria-live="polite" hidden></div>
<p class="winter-source">Source: modeled JRC PVGIS 5.3 ERA5 responses stored at build time; 1 kWp c-Si, 14% model system losses. Not a forecast or a smog measurement.</p>
</form>
{data_script(ctx["home_data"], "winter-home-data")}
{ctx["scripts"]}
</section>'''


def city_winter_section(ctx, city):
    """Contextual winter links below a city directory; no duplicated full guide."""
    modeled = city in ctx["pvgis"]["cities"]
    if modeled:
        lead = (f'{E(city)} is one of the seven cities with stored PVGIS winter data. '
                f'Open the calculator with {E(city)} selected.')
        calc = f'winter-solar-calculator.html#city={urllib_quote(city)}'
    else:
        lead = (f'{E(city)} is not one of the seven modeled PVGIS cities, so the winter tools will ask you for '
                f'city and system details rather than guess.')
        calc = 'winter-solar-calculator.html'
    return f'''<section class="block winter winter-city" id="winter">
<div class="head"><h2>Winter solar for {E(city)}</h2></div>
<p>{lead}</p>
<ul class="winter-links">
<li><a href="{calc}">Winter solar calculator for {E(city)}</a></li>
<li><a href="solar-water-heaters-pakistan.html#city={urllib_quote(city)}">Water-heater guide for {E(city)}</a></li>
<li><a href="solar-panel-cleaning-pakistan.html#city={urllib_quote(city)}">Panel-cleaning guide for {E(city)}</a></li>
</ul>
</section>'''


def urllib_quote(s):
    import urllib.parse
    return urllib.parse.quote(s)


# --------------------------------------------------------------------------- page: water heaters

def page_water(ctx):
    p = ctx["site_relative"]
    faq = WATER_FAQ
    canon = ctx["site"] + "solar-water-heaters-pakistan.html"
    title = "Solar water heaters in Pakistan: ETC sizing and costs | ProChuno"
    desc = ("Compare evacuated tube, electric storage, instant and heat-pump water heating for Pakistan. "
            "Sizing assumptions, winter and freeze limits, and why a dated installed quote is required.")
    services = [
        {"name": "Solar thermal sizing help",
         "desc": "Ask whether a supplier is available who can size a collector and tank from your household's daily hot-water use.",
         "message": "Is a solar water-heater supplier available to size my system?"},
        {"name": "Qualified connector and structure inspection",
         "desc": "For roof mounting, connectors and wiring, ask for a qualified technician and the manufacturer instructions.",
         "message": "Is a qualified technician available for solar thermal connectors and roof structure?"},
    ]
    inner = f'''<p class="crumb"><a href="index.html">Home</a> / Solar water heaters</p>
<header class="phead"><h1>Solar water heaters in Pakistan</h1>
<p class="note">Evacuated tube, electric and heat-pump water heating compared: what each needs, what it cannot promise, and why an installed quote is dated rather than a headline price.</p></header>
<section class="panel prose">
<p>Water heating is one of the largest winter loads in a Pakistani home. A solar thermal collector can carry much of it on sunny days, but it does not remove the need for a backup element, and it cannot store enough for a long cloudy spell. This page compares the common options, states the assumption behind sizing, and links to the calculator that turns your own numbers into a demand figure and a payback range.</p>
<h2>Options at a glance</h2>
{water_table()}
<h2>Sizing assumption</h2>
<p>We use an <strong>illustrative 40 litres per person per day</strong> for hot-water demand. It is an assumption, not a standard or a measurement. Households with large families, long showers or a washing machine may use more, and water-saving fittings may use less.</p>
<p>Demand above 300 litres is a reason to ask for a <strong>custom design</strong>, not to squeeze a larger tank. The number of bathrooms matters too, because simultaneous showers can exceed what one collector and tank can deliver at a comfortable temperature.</p>
<h2>What solar thermal cannot promise</h2>
<ul class="checks">
<li><strong>Cloud and rain:</strong> output falls sharply, and a backup element is normal.</li>
<li><strong>Freezing nights:</strong> some northern areas need frost protection or a drain-back system.</li>
<li><strong>Backup:</strong> an electric element keeps hot water available, but it uses grid electricity unless your PV covers it.</li>
<li><strong>Structure:</strong> a filled collector and tank add roof load. A qualified professional must check the mounting.</li>
</ul>
<p>Temperature lift and climate change how much useful heat you get. That is why the calculator asks you for a temperature rise instead of applying a hidden climate factor.</p>
{_src("heatpump")}
<p class="winter-note">Where we mention a heat-pump water heater, the source is a United States Department of Energy explainer. We do not present its performance figures as Pakistani measured data.</p>
<h2>Ask about solar water-heater availability</h2>
{provider_note(ctx, "thermal")}
{_service_cards(services)}
{enquiry_form(ctx, "Solar water heating")}
<h2>Questions about solar water heating</h2>
{faq_html(faq)}
<p><a class="btn" href="winter-solar-calculator.html#water">Open the hot-water and payback calculator</a>
<a class="btn ghost" href="index.html#installers">Browse general solar installers</a></p>
</section>
{ctx["scripts"]}'''
    ld = _graph(
        organization_node(ctx),
        _webpage(canon, ctx, title, desc),
        _breadcrumb(canon, ctx, "Solar water heaters"),
        faq_ld(faq, canon, ctx),
        _itemlist(canon, "Water heating options compared", [
            {"name": o["name"], "description": f'{o["capacity"]}; {o["assumption"]}'} for o in WATER_OPTIONS]),
        _service(canon, ctx, "thermal", "Solar thermal water heating",
                 "Descriptive category for solar thermal and water-heating enquiries. ProChuno is a directory and does not itself supply or install this service."),
    )
    return {"fname": "solar-water-heaters-pakistan.html", "title": title, "desc": desc, "inner": inner, "ld": [ld]}


# --------------------------------------------------------------------------- page: cleaning

def page_cleaning(ctx):
    faq = CLEANING_FAQ
    canon = ctx["site"] + "solar-panel-cleaning-pakistan.html"
    title = "Solar panel cleaning in Pakistan: dust, soiling and washing | ProChuno"
    desc = ("How dust and smog affect solar output in Pakistan, a city tilt scenario table, a 10 kW Lahore and "
            "Islamabad winter comparison, and how to ask about cleaning or a qualified inspection.")
    services = [
        {"name": "Panel cleaning",
         "desc": "Ask whether a cleaning service is available for deposited dust and soiling on the glass.",
         "message": "Is a solar panel cleaning service available in my city?"},
        {"name": "Qualified thermal and connector inspection",
         "desc": "For connectors, wiring, thermal hot-spots or structural checks, ask for a qualified technician.",
         "message": "I would like help finding a qualified solar inspection for connectors and thermal hot-spots."},
        {"name": "Monthly maintenance enquiry",
         "desc": "A recurring maintenance arrangement is a request to ask about; it is not a contract or a promise of a schedule.",
         "message": "I would like to ask about an ongoing monthly solar maintenance arrangement."},
        {"name": "Sprinkler suitability enquiry",
         "desc": "Whether a sprinkler suits your roof is a site-specific question, not a recommendation from us.",
         "message": "I would like to ask whether a sprinkler is suitable for cleaning my rooftop solar panels."},
    ]
    inner = f'''<p class="crumb"><a href="index.html">Home</a> / Solar panel cleaning</p>
<header class="phead"><h1>Solar panel cleaning in Pakistan</h1>
<p class="note">Dust and smog are not the same thing. This page separates what washing can recover from what it cannot, and shows stored PVGIS tilt scenarios rather than a smog percentage we do not measure.</p></header>
<section class="panel prose">
<p>Dust settles on the glass as <strong>deposited soiling</strong>. Airborne smog scatters and absorbs light before it reaches the panel. Washing can recover the deposited part; it cannot recover the light lost to smog. Days since washing are shown as context only, because they do not establish a loss percentage.</p>
<h2>City tilt scenarios and modeled winter yield</h2>
{cleaning_city_table(ctx["pvgis"])}
{_src("pvgis", "PVGIS returns long-term modeled averages, not measured city smog.")}
<p class="winter-note">The summer column is a clearly labelled heuristic (rounded latitude &minus; 15&deg;). We do not show a summer energy benefit for it, because no summer-tilt response is stored.</p>
<h2>10 kW November to January, Lahore and Islamabad</h2>
{cleaning_compare_table(ctx["pvgis"])}
<p class="hint">Assumptions: 10 kWp crystalline silicon, south-facing, two fixed tilts, 14% model system losses, PVGIS-ERA5. Rows scale linearly from the stored 1 kWp responses. These are model averages and not a guarantee for any single winter.</p>
<h2>Soiling: measured locally, not available to us</h2>
<p>We do not publish an observed smog or soiling percentage for any Pakistani city, because no measured local dataset has been supplied to us. The calculator instead asks for <strong>your</strong> additional soiling percentage as an assumption applied on top of the modeled baseline, defaulting to zero.</p>
{_src("soiling")}
<p class="winter-note">The NREL article above explains soiling research in general. It is not Pakistani measured data, and we do not attribute local figures to it.</p>
<h2>Safety and qualified work</h2>
<ul class="checks">
<li>Follow the panel and mounting manufacturer's instructions; they govern cleaning and inspection.</li>
<li>Use a qualified technician for connectors, wiring, thermal imaging or structural work.</li>
<li>A sprinkler request is a question to ask about, not a recommendation; water quality, drainage, roof load and hard-water spotting all matter.</li>
<li>Never work on a live array or walk on panels without the right training and equipment.</li>
</ul>
<h2>Ask about cleaning or inspection availability</h2>
{provider_note(ctx, "cleaning")}
{_service_cards(services)}
{enquiry_form(ctx, "Panel cleaning / inspection")}
<h2>Questions about solar cleaning</h2>
{faq_html(faq)}
<p><a class="btn" href="winter-solar-calculator.html#generation">Estimate cleaning recovery in the calculator</a>
<a class="btn ghost" href="index.html#installers">Browse general solar installers</a></p>
</section>
{ctx["scripts"]}'''
    ld = _graph(
        organization_node(ctx),
        _webpage(canon, ctx, title, desc),
        _breadcrumb(canon, ctx, "Solar panel cleaning"),
        faq_ld(faq, canon, ctx),
        _itemlist(canon, "Solar panel cleaning and inspection requests", [
            {"name": s["name"], "description": s["desc"]} for s in services]),
        _service(canon, ctx, "cleaning", "Solar panel cleaning",
                 "Descriptive category for solar panel cleaning enquiries. ProChuno is a directory and does not itself clean or inspect panels."),
    )
    return {"fname": "solar-panel-cleaning-pakistan.html", "title": title, "desc": desc, "inner": inner, "ld": [ld]}


# --------------------------------------------------------------------------- page: calculator

def page_calculator(ctx):
    faq = CALC_FAQ
    canon = ctx["site"] + "winter-solar-calculator.html"
    title = "Winter solar calculator for Pakistan: generation, heating, hot water | ProChuno"
    desc = ("Modeled PVGIS winter generation and cleaning recovery, a daytime heating and battery schedule, and "
            "hot-water sizing with payback. Your own inputs and tariffs; no invented prices or ratings.")
    pvgis_cities = city_names(ctx["pvgis"])
    city_opts = "".join(f'<option value="{E(c)}">{E(c)}</option>' for c in pvgis_cities)
    modes = "".join(
        f'<button type="button" class="winter-mode" data-winter-tab="{k}" '
        f'aria-expanded="{"true" if i == 0 else "false"}" aria-controls="wc-panel-{k}">{label}</button>'
        for i, (k, label) in enumerate(CALC_MODES))

    gen = f'''<div id="wc-panel-generation" class="winter-panel" data-winter-panel="generation" role="region" aria-label="Generation and cleaning recovery">
<form id="wc-form-generation" class="winter-form">
<div class="row">
{_select("wc-gen-tilt", "Tilt scenario", [("standard", "Standard (rounded latitude)"), ("winter", "Winter (latitude + 15°)")], selected="winter")}
{_num("wc-gen-soil", "Additional soiling (%)", 'min="0" max="100" step="1" value="0"')}
{_num("wc-gen-tariff", "Marginal import tariff (PKR/kWh)", 'min="0" step="0.01"', required=False)}

{_num("wc-gen-days", "Days since last wash (optional)", 'min="0" step="1"', required=False)}
</div>
<p class="hint winter-form-note">Soiling is your own assumption; days since washing do not determine it. Add your electricity tariff only if you want a PKR estimate.</p>
<div class="actions"><button type="submit" class="btn">Calculate generation</button></div>
<p class="err" id="wc-err-generation" role="alert" hidden></p>
</form>
<div class="result" id="wc-out-generation" aria-live="polite" hidden></div>
</div>'''

    heat = f'''<div id="wc-panel-heating" class="winter-panel" data-winter-panel="heating" role="region" aria-label="Daytime heating and battery">
<form id="wc-form-heating" class="winter-form">
<p class="hint">Scenario watts and hours are editable starting points, not standards. Enter the actual nameplate watts where you know them.</p>
<div class="table-scroll" role="region" aria-label="Editable appliance watts and hours" tabindex="0">
<table class="winter-table winter-appliances"><caption>Daytime appliances (10:00 to 15:00)</caption>
<thead><tr><th scope="col">Appliance</th><th scope="col">Watts (editable)</th><th scope="col">Hours (0 to 5)</th></tr></thead>
<tbody>
<tr><th scope="row">Air conditioner</th><td><input id="wc-h-ac-w" aria-label="Air conditioner watts" type="number" min="0" step="10" value="1100"></td><td><input id="wc-h-ac-h" aria-label="Air conditioner hours" type="number" min="0" max="5" step="0.5" value="0"></td></tr>
<tr><th scope="row">Storage geyser</th><td><input id="wc-h-geyser-w" aria-label="Storage geyser watts" type="number" min="0" step="10" value="2000"></td><td><input id="wc-h-geyser-h" aria-label="Storage geyser hours" type="number" min="0" max="5" step="0.5" value="0"></td></tr>
<tr><th scope="row">Induction cooker</th><td><input id="wc-h-induction-w" aria-label="Induction cooker watts" type="number" min="0" step="10" value="1500"></td><td><input id="wc-h-induction-h" aria-label="Induction cooker hours" type="number" min="0" max="5" step="0.5" value="0"></td></tr>
<tr><th scope="row">Room heater</th><td><input id="wc-h-heater-w" aria-label="Room heater watts" type="number" min="0" step="10" value="1200"></td><td><input id="wc-h-heater-h" aria-label="Room heater hours" type="number" min="0" max="5" step="0.5" value="0"></td></tr>
</tbody></table></div>
<div class="row">
{_num("wc-h-bg-w", "Continuous background load (W)", 'min="0" max="100000" step="10" value="0"', "Included in every half-hour slot and the inverter limit.")}
{_select("wc-h-type", "Inverter type", [("grid", "On-grid, no outage backup"), ("hybrid", "Hybrid with compatible battery")])}
{_num("wc-h-bg", "Additional background energy in 10:00 to 15:00 (kWh)", 'min="0" step="0.1" value="0"', "Other non-heating energy beyond the continuous watts. For the sample inverter check it is spread evenly over five hours.", required=False)}
{_num("wc-h-inv", "Inverter limit (kW)", 'min="0.1" step="0.1" value="5"', "Concurrent load in any slot must stay within this.")}
{_select("wc-h-genmode", "10:00 to 15:00 generation input", [("fraction", "A fraction of modeled daily energy"), ("measured", "My own measured energy")], selected="fraction")}
{_num("wc-h-fraction", "Window fraction of daily generation (%)", 'min="0" max="100" step="1"', "Enter your own fraction; no default is assumed.", required=False)}
{_num("wc-h-measured", "Measured 10:00 to 15:00 energy (kWh)", 'min="0" step="0.1"', "Use this instead of the fraction if you have it.", required=False)}
{_num("wc-h-evening-w", "Evening load (W)", 'min="0" step="10"', "For battery sizing.", required=False)}
{_num("wc-h-evening-h", "Evening hours", 'min="0" step="0.5"', "", required=False)}
{_num("wc-h-dod", "Battery depth of discharge (0 to 1)", 'min="0" max="1" step="0.01"', "Required for a nominal capacity.", required=False)}
{_num("wc-h-eff", "Battery round-trip efficiency (0 to 1)", 'min="0" max="1" step="0.01"', "", required=False)}
{_num("wc-h-lpg", "Monthly LPG spend you avoid (PKR)", 'min="0" step="1"', "Your own figure and scenario.", required=False)}
{_num("wc-h-grid", "Incremental grid cost (PKR/month)", 'min="0" step="1"', "", required=False)}
{_num("wc-h-self", "Self-consumed solar (kWh/month)", 'min="0" step="0.1"', "", required=False)}
{_num("wc-h-credit", "Export credit (PKR/kWh)", 'min="0" step="0.01"', "The value you give up by using a unit yourself.", required=False)}
</div>
<div class="actions"><button type="submit" class="btn">Check the schedule</button></div>
<p class="err" id="wc-err-heating" role="alert" hidden></p>
</form>
<div class="result" id="wc-out-heating" aria-live="polite" hidden></div>
</div>'''

    water = f'''<div id="wc-panel-water" class="winter-panel" data-winter-panel="water" role="region" aria-label="Hot water and payback">
<form id="wc-form-water" class="winter-form">
<div class="row">
{_select("wc-w-fuel", "Current water-heating fuel", [("electricity", "Grid electricity"), ("lpg", "LPG")])}
{_num("wc-w-people", "People in the household", 'min="1" max="100" step="1" value="4"')}
{_num("wc-w-liters", "Litres per person per day (assumption)", 'min="1" max="500" step="1" value="40"', "Illustrative 40 L/person/day. Edit it for your household.")}
{_num("wc-w-rise", "Temperature rise (°C)", 'min="0" max="100" step="1" value="40"', "Your own climate and target temperature; no hidden climate factor.")}
{_num("wc-w-frac", "Annual solar contribution (%)", 'min="0" max="100" step="1"', "The share of annual demand you expect solar to cover; required only for savings/payback.", required=False)}
{_num("wc-w-tariff", "Marginal electricity tariff (PKR/kWh)", 'min="0" step="0.01"', "Required for an electricity saving.", required=False)}
{_num("wc-w-lpg", "Annual LPG spend for water heating only (PKR)", 'min="0" step="1"', "Required for an LPG saving.", required=False)}
{_num("wc-w-costlo", "Installed cost, low quote (PKR)", 'min="0" step="1"', "A dated installed quote, not a market range.", required=False)}
{_num("wc-w-costhi", "Installed cost, high quote (PKR)", 'min="0" step="1"', "", required=False)}
{_num("wc-w-maint", "Annual maintenance (PKR)", 'min="0" step="1"', "", required=False)}
{_num("wc-w-baths", "Bathrooms (simultaneous-use constraint)", 'min="0" max="50" step="1" value="1"', "More bathrooms can mean simultaneous demand one tank cannot serve.", required=False)}
</div>
<label class="winter-check"><input type="checkbox" id="wc-w-freeze"> I have checked freeze protection and backup for my area</label>
<div class="actions"><button type="submit" class="btn">Estimate hot water and payback</button></div>
<p class="err" id="wc-err-water" role="alert" hidden></p>
</form>
<div class="result" id="wc-out-water" aria-live="polite" hidden></div>
</div>'''

    inner = f'''<p class="crumb"><a href="index.html">Home</a> / Winter solar calculator</p>
<header class="phead"><h1>Winter solar calculator for Pakistan</h1>
<p class="note">Three parts: generation and cleaning recovery, daytime heating and battery, and hot-water sizing with payback. Use your own tariffs, appliance loads and installed quotes to compare scenarios.</p></header>
{inventory_note(ctx)}
<section class="block winter" id="calculator" data-winter-calc data-wa="{E(ctx['wa_num'])}">
<div class="row winter-common">{_select("wc-gen-city", "Modeled city", [(c, c) for c in pvgis_cities], selected="Lahore")}
{_num("wc-gen-kwp", "System size (kWp)", 'min="0.1" max="1000" step="0.1" value="5"')}
</div>
<noscript><p>Calculations require JavaScript. The forms, guides, assumptions and answers are available below.</p></noscript>
<div class="winter-modes" role="group" aria-label="Choose one of the three calculator modes">{modes}</div>
{gen}
{heat}
{water}
<p class="winter-note">{RISK_NOTE}</p>
{data_script(ctx["calc_data"], "winter-calc-data")}
</section>
<section class="panel prose">
<h2>How to read the results</h2>
<p>The generation panel scales the stored PVGIS 1 kWp model by your system size. The soiling field is applied as an assumption on top; it is not an observed city figure. The heating panel packs your own requested hours into ten half-hour slots and reports whether they fit the inverter limit; it does not promise hourly PVGIS power. The water panel sizes to standard tanks up to 300 litres and asks for a custom design above that.</p>
{_src("nepra")}
<p class="winter-note">Grid connection, net-billing and export rules differ by agreement and date. Check the agreement and tariff on your own electricity bill. The calculator does not declare an optimum between heating, LPG and exports.</p>
<h2>Questions about the calculator</h2>
{faq_html(faq)}
{_src("pvgis")}
<p><a href="methodology.html">Sources and methodology</a></p>
</section>
{ctx["scripts"]}'''
    modes_items = [
        {"name": "Generation and cleaning recovery", "description": "Modeled PVGIS generation, additional soiling and cleaning/tilt deltas."},
        {"name": "Daytime heating and battery", "description": "Editable scenario watts and hours, hour-slot schedule, inverter cap check and battery sizing."},
        {"name": "Hot water and payback", "description": "Daily hot-water demand, ETC tank selection, annual saving and payback range."},
    ]
    ld = _graph(
        organization_node(ctx),
        _webpage(canon, ctx, title, desc),
        _breadcrumb(canon, ctx, "Winter solar calculator"),
        faq_ld(faq, canon, ctx),
        {"@type": "SoftwareApplication",
         "@id": canon + "#calculator",
         "name": "ProChuno winter solar calculator",
         "applicationCategory": "UtilitiesApplication",
         "operatingSystem": "Any",
         "url": canon,
         "isPartOf": {"@id": canon + "#webpage"},
         "publisher": {"@id": ctx["site"] + "#organization"},
         "description": "Three-part winter solar calculator: modeled PVGIS generation and cleaning recovery, daytime heating schedule and battery sizing, and hot-water sizing with payback."},
        _itemlist(canon, "Winter solar calculator modes", modes_items),
        _service(canon, ctx, "lithium", "Lithium battery storage",
                 "Descriptive category for battery storage enquiries. ProChuno is a directory and does not itself supply batteries."),
        _service(canon, ctx, "tilt", "Tilt and seasonal mounting adjustment",
                 "Descriptive category for tilt and mounting enquiries. ProChuno is a directory and does not itself adjust or certify mounting."),
    )
    return {"fname": "winter-solar-calculator.html", "title": title, "desc": desc, "inner": inner, "ld": [ld]}


def build_pages(ctx):
    return [page_water(ctx), page_cleaning(ctx), page_calculator(ctx)]
