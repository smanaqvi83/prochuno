import json, html, re, os, datetime, urllib.parse, shutil, hashlib
from collections import Counter, OrderedDict
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT/'src'))
from data_consts import *

SITE = 'https://prochuno.com/'
PKT = datetime.timezone(datetime.timedelta(hours=5))  # Pakistan time, no daylight saving
TODAY = datetime.datetime.now(PKT).date()  # build date in Pakistan: decides Valid / Lapsed
DATA_DATE = datetime.date(2026, 12, 1)  # when the registry data was last imported
OUT = 'prochuno-site'
recs = json.load(open('src/data.json'))

# --- Certificate status: the one place the Valid/Lapsed rule lives -------------------------
# A record has one of two states, decided only by the validity date printed on the PPIB list:
#   'current'    -> shown as "Valid"   (printed date is on or after the day the site is built)
#   'historical' -> shown as "Lapsed"  (printed date has passed)
# The site is rebuilt every night (.github/workflows/daily-rebuild.yml), so a certificate
# flips to Lapsed the day after its date. City pages use the same rule with a grace period
# (PAGE_GRACE_DAYS, below) only to decide whether a city keeps its page.
# Separately, a record can come from an older PPIB list than the newest one for its category;
# on_latest_list() is False for those and pages say so.
STATUS_LABEL = {'current': 'Valid', 'historical': 'Lapsed'}
def cert_status(valid, on=TODAY):
    """'current' while the printed validity date is on or after `on`, else 'historical'."""
    return 'current' if valid and datetime.date.fromisoformat(valid) >= on else 'historical'
for _r in recs:
    _r['status'] = cert_status(_r['valid'])
    # UAN lines (0xx-111-xxx-xxx) are not in the imported 'nums'; a company whose only number
    # is a UAN would otherwise get no Call button.
    if not _r['nums']: _r['nums'] = re.findall(r'\b0\d{2}-111-\d{3}-\d{3}\b', _r['phone'])
LATEST_LIST = {}
for _r in recs:
    LATEST_LIST[_r['cat']] = max(LATEST_LIST.get(_r['cat'], ''), _r['listdate'])
def on_latest_list(r):
    """True when the record comes from the newest PPIB list we have for its category."""
    return r['listdate'] == LATEST_LIST[r['cat']]
def old_list_chip(r):
    return '' if on_latest_list(r) else f'<span class="chip" title="Listed on PPIB\u2019s {fdate(r["listdate"])} list, not on the newest {r["cat"]} list ({fdate(LATEST_LIST[r["cat"]])})">Not on the latest PPIB list</span>'
REV = json.load(open('src/reviews.json'))
CSS = open('src/site.css').read()
NEWS = open('src/news.html').read()
GJS = open('src/google-rating.js').read()
HELPER_JS = open('src/helper.js.html').read()
PREVIEW_JS = open('src/preview.js.html').read()
THEME_JS = open('src/theme.js').read()
# Home-only compact directory script (city pages keep the inline JS below).
HOME_DIR_JS = open('src/home-directory.js').read()
HOME_JS = '<script>\n' + HOME_DIR_JS + '\n</script>'
HOME_INITIAL = 12  # cards server-rendered on the home page

# Winter solar scope. Evidence-gated service tags live in their own registry,
# separate from PPIB source data; the strict validator raises on anything that
# is not a known slug, service, ISO date and matching https company domain.
# The validator file is named with a hyphen (src/winter-services.py), so it is
# loaded explicitly and registered before winter.py imports it.
import importlib.util as _ilu
_wsvc_spec = _ilu.spec_from_file_location('winter_services', str(ROOT / 'src' / 'winter-services.py'))
winter_services = _ilu.module_from_spec(_wsvc_spec)
sys.modules['winter_services'] = winter_services
_wsvc_spec.loader.exec_module(winter_services)
import winter
import formcfg
import solar_tools
import prices
import net_metering
import quote_desk
import payback
import cert_check
import installer_stats
import dha_lahore
import indexnow
WINTER_PVGIS = winter.load_pvgis()
WSVC_EVIDENCE = winter_services.load()
WSVC = winter_services.validate(WSVC_EVIDENCE, recs)
WSVC_LABELS = winter_services.KNOWN_SERVICES
WINTER_COUNTS = {key: sum(key in tags for tags in WSVC.values()) for key in WSVC_LABELS}
WINTER_ASSETS = {}
for _name in ('winter-solar','winter-solar-ui','winter-widget'):
    _bytes = pathlib.Path(f'src/{_name}.js').read_bytes()
    WINTER_ASSETS[_name] = (f'{_name}-{hashlib.sha256(_bytes).hexdigest()[:16]}.js', _bytes)
def winter_scripts(*names):
    return '\n'.join(f'<script src="/assets/{WINTER_ASSETS[n][0]}" defer></script>' for n in names)
WINTER_SCRIPT_SRC = {'calc': winter_scripts('winter-solar','winter-solar-ui'),
                     'widget': winter_scripts('winter-solar','winter-widget')}
WINTER_CALC_DATA = winter.compact_data(WINTER_PVGIS)
WINTER_HOME_DATA = winter.compact_data(WINTER_PVGIS, winter.WINTER_MONTHS)

E = lambda t: html.escape(str(t or ''), quote=True)
MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def fdate(iso):
    if not iso: return ''
    d = datetime.date.fromisoformat(iso); return f'{d.day} {MONTHS[d.month-1]} {d.year}'
LBL = {'residential':'Home rooftop','commercial':'Shop & office','industrial':'Factory','agri':'Tubewell / agri','batteries':'Batteries','netmetering':'Net metering paperwork','maintenance':'Maintenance','financing':'Installments / financing'}
CATTXT = {'C-1':'Any size, incl. above 500 kW','C-2':'Up to 500 kW','C-3':'Up to 250 kW'}
CATLONG = {'C-1':'Any size, including above 500 kW (factories and large sites)','C-2':'Up to 500 kW (homes, shops and most offices)','C-3':'Up to 250 kW (homes, shops and small businesses)'}
def rstats(sl):
    r = REV.get(sl, [])
    return (round(sum(x['rating'] for x in r)/len(r), 1), len(r)) if r else (0, 0)
def maps(r): return 'https://www.google.com/maps/search/?api=1&query=' + urllib.parse.quote(f"{r['name']}, {r['addr']}")
def wa(r): return f"https://wa.me/{r['wa']}?text=" + urllib.parse.quote("Assalam o Alaikum, I found your company on ProChuno.com and would like a quote for a solar system.")
def tel(n): return 'tel:+92' + re.sub(r'\D', '', n)[1:]
def host(u): return re.sub(r'^https?://(www\.)?', '', u).split('/')[0]
def source_line(r):
    s = f"{r['list'].replace('PPIB/AEDB','PPIB')}, {fdate(r['listdate'])}"
    if r['page']: s += f", page {r['page']}"
    return s
def status_tip(r):
    return (f"Valid: the validity date printed on the PPIB certified list is {fdate(TODAY.isoformat())} or later." if r['status'] == 'current'
            else "Lapsed: the validity date printed on the PPIB list has passed. Many companies renew, so ask the company for its current certificate.")
def status_badge(r):
    return (f'<span class="stwrap"><span class="status {r["status"]}">{status_txt(r)}</span>'
            f'<button type="button" class="info" aria-label="What does {STATUS_LABEL[r["status"]]} mean?" aria-expanded="false">i</button>'
            f'<span class="tip" role="tooltip">{status_tip(r)}</span></span>')
INFO_JS = """<script>
document.addEventListener('click',function(e){var b=e.target.closest('.info');document.querySelectorAll('.stwrap.open').forEach(function(w){if(!b||w!==b.parentNode){w.classList.remove('open');w.querySelector('.info').setAttribute('aria-expanded','false')}});if(!b)return;var w=b.parentNode,t=w.classList.toggle('open'),tp=w.querySelector('.tip');b.setAttribute('aria-expanded',t);tp.classList.remove('r');if(t&&tp.getBoundingClientRect().right>innerWidth-8)tp.classList.add('r')});
document.addEventListener('keydown',function(e){if(e.key==='Escape')document.querySelectorAll('.stwrap.open').forEach(function(w){w.classList.remove('open')})});
</script>"""
def status_txt(r):
    return f"Valid to {fdate(r['valid'])}" if r['status'] == 'current' else f"Validity lapsed {fdate(r['valid'])}"

LOGO = '<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" class="lg-bg"/><circle class="lg-sun" cx="16" cy="16" r="6.5"/><path class="lg-ray" d="M16 4.5v3M16 24.5v3M4.5 16h3M24.5 16h3M7.9 7.9l2.1 2.1M22 22l2.1 2.1M7.9 24.1l2.1-2.1M22 10l2.1-2.1" stroke-width="2" stroke-linecap="round"/></svg>'
ICON_SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><symbol id="ic-wa" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2l-.4-.3Z"/></symbol><symbol id="ic-call" viewBox="0 0 24 24"><path d="M6.6 10.8a15.2 15.2 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1L6.6 10.8Z" fill="currentColor"/></symbol><symbol id="ic-pin" viewBox="0 0 24 24"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21Z" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="9.5" r="2.5" fill="currentColor"/></symbol></svg>'
WAICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><use href="#ic-wa"/></svg>'
PHONE_DISP = '+92 325 4967648'
PHONE_TEL = 'tel:+923254967648'
WA_NUM = '923254967648'
PPIB_FOLDER = 'https://drive.google.com/drive/folders/14HJp92Ea7l4-GvaU9H7zsYyOotyq53ZO'
ANALYTICS = '<script src="/assets/analytics.js" defer></script>'
ICON = '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%279%27 fill=%27%230D1821%27/%3E%3Ccircle cx=%2716%27 cy=%2716%27 r=%277%27 fill=%27%23E8ECF1%27/%3E%3C/svg%3E">\n<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">'
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">'
RESET = '<style>:root{box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style>'

cities = Counter(r['city'] for r in recs)
cur_c = Counter(r['city'] for r in recs if r['status'] == 'current')
N, NCUR = len(recs), sum(1 for r in recs if r['status'] == 'current')
NHIST = N - NCUR
NSVC = sum(1 for r in recs if r['svc'])
def cslug(c): return 'solar-installers-' + re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')
def city_anchor(c): return 'city-' + re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')
# City pages only where a lead can be served: at least 3 installers with a validity date still
# ahead (the quote desk sends each request to up to three). Installers elsewhere stay in the
# directory and keep their profiles; their old city URLs redirect to the home page.
# Most certificates expire on 30 June, so pages count an installer as valid for PAGE_GRACE_DAYS
# after its printed date; otherwise several cities would lose their pages on the same day.
# Cards and counts on the page still show the true Valid/Lapsed status.
# ponytail: based on certificate dates only; switch to Search Console demand once there is data.
PAGE_MIN_VALID = 3
PAGE_GRACE_DAYS = 90
_page_cutoff = TODAY - datetime.timedelta(days=PAGE_GRACE_DAYS)
page_valid = Counter(r['city'] for r in recs if cert_status(r['valid'], _page_cutoff) == 'current')
page_cities = [c for c, _ in cities.most_common() if page_valid.get(c, 0) >= PAGE_MIN_VALID]
def city_href(p, c):
    return f'{p}{cslug(c)}.html' if c in page_cities else '/#installers'

def helper(p, city=''):
    cities_sorted = [c for c, _ in cities.most_common()]
    copts = ''.join(f'<button type="button" data-v="{E(c)}">{E(c)}</button>' for c in cities_sorted[:11]) + '<button type="button" data-v="Other city">Other city</button>'
    return f"""<button type="button" class="hlp-launch" id="hlp-launch" aria-controls="hlp" aria-expanded="false"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="5" fill="currentColor"/><path d="M12 1.5v3M12 19.5v3M1.5 12h3M19.5 12h3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>Get matched with installers</button>
<section class="hlp" id="hlp" role="dialog" aria-labelledby="hlp-h" hidden data-city="{E(city)}" data-base="{p}">
<div class="hlp-top"><div><h2 id="hlp-h">Let us help you</h2><p>Four quick questions and we’ll take it from there.</p></div><button type="button" class="hlp-x" id="hlp-x" aria-label="Close">×</button>
<div class="hlp-steps" aria-hidden="true"><i></i><i></i><i></i><i></i></div></div>
<div class="hlp-body">
<div class="hlp-q" data-k="need"><h3>What do you need solar for?</h3><div class="hlp-opts"><button type="button" data-v="Home rooftop">Home rooftop</button><button type="button" data-v="Shop or office">Shop or office</button><button type="button" data-v="Factory or large site">Factory or large site</button><button type="button" data-v="Tubewell or farm">Tubewell or farm</button><button type="button" data-v="Batteries for an existing system">Batteries for an existing system</button><button type="button" data-v="Not sure yet">Not sure yet</button></div></div>
<div class="hlp-q" data-k="city" hidden><h3>Which city is the site in?</h3><div class="hlp-opts">{copts}</div></div>
<div class="hlp-q" data-k="size" hidden><h3>Roughly what size system?</h3><div class="hlp-opts"><button type="button" data-v="Up to 5 kW">Up to 5 kW</button><button type="button" data-v="5 to 15 kW">5 to 15 kW</button><button type="button" data-v="15 to 250 kW">15 to 250 kW</button><button type="button" data-v="Above 250 kW">Above 250 kW</button><button type="button" data-v="Not sure, please advise">Not sure, please advise</button></div><p class="hlp-tip">A typical house uses 5 to 10 kW.</p></div>
<div class="hlp-q" data-k="when" hidden><h3>When do you want it installed?</h3><div class="hlp-opts"><button type="button" data-v="This month">This month</button><button type="button" data-v="In 1 to 3 months">In 1 to 3 months</button><button type="button" data-v="Just comparing prices">Just comparing prices</button></div></div>
<div class="hlp-done" hidden><h3>Here’s what we have</h3><dl class="hlp-sum"></dl>
<a class="btn wa hlp-wa" id="hlp-wa" href="https://wa.me/{WA_NUM}" target="_blank" rel="noopener">{WAICON}Continue on WhatsApp</a>
<a class="btn ghost" id="hlp-browse" href="/#installers">Browse installers</a>
<p class="hlp-alt">Or call ProChuno on <a href="{PHONE_TEL}">{PHONE_DISP}</a></p>
<button type="button" class="hlp-reset" id="hlp-reset">Start over</button></div>
<button type="button" class="hlp-back" id="hlp-back" hidden>Back</button>
</div>
</section>"""

def nav(p):
    return f'''<nav class="topbar" aria-label="Main">
  <a class="brand" href="/" aria-label="ProChuno home">{LOGO}<span class="brand-txt"><span>Pro<b>Chuno</b></span><small class="brand-sub">Choose a Pro, <span lang="ur" dir="rtl">پرو چُنو</span></small></span></a>
  <div class="nav"><a href="/#installers">Installers</a><a href="/#cities">Cities</a><details class="navmenu"><summary>Guides &amp; tools</summary><div class="navmenu-panel"><div><p class="navmenu-h">Calculators</p><a href="{p}solar-calculator.html">Size calculator</a><a href="{p}tools/solar-payback-calculator.html">Payback calculator</a><a href="{p}get-quotes.html">Get 3 quotes</a></div><div><p class="navmenu-h">Guides</p><a href="{p}guides/solar-system-prices-pakistan.html">Solar prices</a><a href="{p}guides/net-metering-pakistan.html">Net metering</a><a href="{p}{dha_lahore.FNAME}">DHA Lahore installers</a><a href="{p}tools/installer-certificate-check.html">Check a certificate</a><a href="{p}methodology.html">How this directory works</a></div><a class="navmenu-cta" href="{p}get-quotes.html"><strong>Get quotes from certified installers</strong><span>Compare up to three written quotes. Free for homeowners.</span></a></div></details><a href="/#news">News</a><a href="/#faq">FAQ</a></div>
  <button class="themetoggle" id="themetoggle" type="button" aria-label="Switch colour theme" title="Light or dark. Follows your system setting until you choose."><svg class="i-moon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20.3 14.6A8.6 8.6 0 0 1 9.4 3.7a8.6 8.6 0 1 0 10.9 10.9Z" fill="currentColor"/></svg><svg class="i-sun" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><path d="M12 2.2v2.5M12 19.3v2.5M2.2 12h2.5M19.3 12h2.5M5.1 5.1l1.8 1.8M17.1 17.1l1.8 1.8M5.1 18.9l1.8-1.8M17.1 6.9l1.8-1.8" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg></button>
  <a class="topcall" href="https://wa.me/{WA_NUM}" target="_blank" rel="noopener" aria-label="WhatsApp ProChuno on {PHONE_DISP}">{WAICON}<span>{PHONE_DISP}</span></a>
  <a class="btn primary" href="https://wa.me/{WA_NUM}?text=Assalam%20o%20Alaikum%2C%20I%20want%20to%20list%20my%20solar%20company%20on%20ProChuno." target="_blank" rel="noopener">Get listed</a>
</nav>'''
def footer(p):
    return f'''<footer>
  <p><strong>Where this data comes from.</strong> Company names, addresses, phone numbers, certificate numbers, validity dates and coverage areas come from the Private Power and Infrastructure Board (PPIB) lists of installers certified under the AEDB (Certification) Regulations, 2021: categories C-1, C-2 and C-3 (all dated 25 November 2026). Each listing shows its own source. “Valid” means the validity date printed on the list is on or after {fdate(TODAY.isoformat())}; “Lapsed” means that date has passed. Always confirm certification with the company or PPIB before you sign.</p>
  <p>Service tags come from each company’s own website, checked in October 2026. News items are short summaries written for this site, with a link to the original report.</p>
  <p>Inclusion is not an endorsement. Always compare at least three written quotes. To correct a listing or ask about being listed, email <a href="mailto:info@prochuno.com">info@prochuno.com</a>.</p>
  <p class="flinks"><a href="{p}get-quotes.html">Get 3 quotes</a>
    <a href="{p}tools/solar-payback-calculator.html">Payback calculator</a>
    <a href="{p}tools/installer-certificate-check.html">Certificate check</a>
    <a href="{p}methodology.html">How this directory works</a>
    <a href="{p}installers/index.html">All installers</a>
    <a href="{p}{installer_stats.FNAME}">Installer numbers</a>
    <a href="{p}about.html">About</a>
    <a href="{p}guides/solar-system-prices-pakistan.html">Solar prices</a>
    <a href="{p}guides/net-metering-pakistan.html">Net metering</a>
    <a href="{p}{dha_lahore.FNAME}">DHA Lahore installers</a>
    <a href="{p}claude-connector.html">Use in Claude</a>
    <a href="{p}privacy.html">Privacy</a>
    <a href="mailto:info@prochuno.com">info@prochuno.com</a>
    Call or WhatsApp <a href="{PHONE_TEL}">{PHONE_DISP}</a></p>
  <p>© 2026 ProChuno, prochuno.com</p>
</footer>
{INFO_JS}'''

PHONE_IC = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#ic-call"/></svg>'
PIN_IC = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#ic-pin"/></svg>'

def card(r, p):
    avg, cnt = rstats(r['slug'])
    hay = ' '.join([r['name'], r['addr'], r['city'], r['cert'], r['email'], r['phone'], r['area']]).lower()
    nums = ', '.join(f'<a href="{tel(n)}">{E(n)}</a>' for n in r['nums']) or E(r['phone']) or '<i>Not provided</i>'
    svc = ''
    if r['svc']:
        svc = '<div class="svc">' + ''.join(f'<span>{E(LBL[x])}</span>' for x in r['svc']) + f'<small>from {E(host(r["web"]))}</small></div>'
    # Winter evidence tags are rendered only when the registry has a real,
    # domain-matched source. They do not imply current PPIB certification.
    wtags = WSVC.get(r['slug'], [])
    wsvc = ''
    if wtags:
        wsvc = ('<div class="svc wsvc">' + ''.join(
            f'<button type="button" class="wsvc-badge" data-wsvc="{E(k)}" '
            f'aria-label="Filter listings with website evidence for {E(WSVC_LABELS[k])}">{E(WSVC_LABELS[k])}</button>'
            for k in wtags) + '</div>')
    rated = f'<p class="rated"><b>★ {avg}</b> <span>{cnt} review{"s" if cnt>1 else ""} on ProChuno</span></p>' if cnt else ''
    acts = ''
    if r['nums']: acts += f'<a class="btn call" href="{tel(r["nums"][0])}">{PHONE_IC}Call</a>'
    if r['wa']: acts += f'<a class="btn wa" href="{wa(r)}" target="_blank" rel="noopener">{WAICON}WhatsApp</a>'
    return f'''<li class="card" data-slug="{r['slug']}" data-city="{E(r['city'])}" data-status="{r['status']}" data-cat="{r['cat']}" data-svc="{' '.join(r['svc'])}" data-wsvc="{' '.join(wtags)}" data-valid="{r['valid']}"{f' data-rating="{avg}" data-reviews="{cnt}"' if cnt else ''} data-hay="{E(hay)}">
<div class="card-top">
<label class="cmp"><input type="checkbox" class="cmpbox" value="{r['slug']}" aria-label="Compare {E(r['name'])}">Compare</label>
<div class="title"><h3><a href="{p}installers/{r['slug']}.html">{E(r['name'])}</a></h3>{status_badge(r)}</div>
<p class="place">{E(r['city'])}, {E(r['province'])}</p>
<div class="chips"><span class="chip cat-{r['cat'].lower()}"><b>{r['cat']}</b>, {CATTXT[r['cat']][0].lower()+CATTXT[r['cat']][1:]}</span><span class="chip">Certificate <b>{E(r['cert'])}</b></span>{'' if r['tech']=='Solar' else f'<span class="chip">{E(r["tech"])}</span>'}{old_list_chip(r)}<span class="src">Source: {E(source_line(r))}</span></div>
{rated}{svc}{wsvc}
</div>
<div class="actions">{acts}<a class="btn ghost" href="{maps(r)}" target="_blank" rel="noopener">{PIN_IC}Reviews on Google</a></div>
<div class="card-foot"><details class="more"><summary>Address, contact &amp; source details</summary>
<dl class="dl">
<div><dt>Registered address</dt><dd>{E(r['addr'])}</dd></div>
<div><dt>Phone</dt><dd>{nums}</dd></div>
<div><dt>Email</dt><dd>{f'<a href="mailto:{E(r["email"])}">{E(r["email"])}</a>' if r['email'] else '<i>Not provided</i>'}</dd></div>
{f'<div><dt>Website</dt><dd><a href="{E(r["web"])}" target="_blank" rel="noopener nofollow">{E(host(r["web"]))}</a></dd></div>' if r['web'] else ''}
<div><dt>Listed coverage area (service, not address)</dt><dd>{E(r['area']) if r['area'] else '<i>Not shown on this list</i>'}</dd></div>
<div><dt>Source</dt><dd>{E(source_line(r))}</dd></div>
</dl></details>
<div class="cardlinks"><a href="{p}installers/{r['slug']}.html">View full profile</a></div></div>
</li>'''

def sortkey(r): return (0 if r['status']=='current' else 1, 0 if r['svc'] else 1, r['name'].lower())

def card_meta(r):
    """Filter/sort metadata for one record, matching the data-* attributes of card()."""
    avg, cnt = rstats(r['slug'])
    hay = ' '.join([r['name'], r['addr'], r['city'], r['cert'], r['email'], r['phone'], r['area']]).lower()
    return {'slug': r['slug'], 'name': r['name'], 'city': r['city'], 'status': r['status'],
            'cat': r['cat'], 'svc': list(r['svc']), 'wsvc': list(WSVC.get(r['slug'], [])), 'valid': r['valid'],
            'rating': avg, 'reviews': cnt, 'hay': hay}

def any_reviews(rs):
    """True when at least one record has an approved review, computed from REV via rstats()."""
    return any(rstats(r['slug'])[1] for r in rs)

def city_options(only=None):
    out = [f'<option value="">All cities ({N})</option>'] if not only else []
    for prov, cs in PROV.items():
        have = [c for c in cs if cities.get(c)]
        if not have: continue
        out.append(f'<optgroup label="{E(prov)} ({len(have)} cit{"ies" if len(have)>1 else "y"})">' + ''.join(f'<option value="{E(c)}">{E(c)} ({cities[c]})</option>' for c in have) + '</optgroup>')
    return '\n'.join(out)

def rail(city=None, has_review=False):
    cityfield = '' if city else f'''<div class="field"><label for="city">City</label><select id="city">{city_options()}</select></div>'''
    svcopts = ''.join(f'<option value="{k}">{E(v)}</option>' for k, v in LBL.items())
    available_winter = {key for r in recs if (not city or r['city'] == city)
                        for key in WSVC.get(r['slug'], [])}
    wsvcopts = ''.join(f'<option value="{k}">{E(v)}</option>' for k, v in WSVC_LABELS.items()
                        if k in available_winter)
    winter_group = f'<optgroup label="Winter services (website evidence)">{wsvcopts}</optgroup>' if wsvcopts else ''
    winter_source_note = ('<p class="hint">Winter tags come from company websites. Check each listing’s '
                          'certificate date and confirm availability with the company.</p>' if wsvcopts else '')
    winter_place = f'in {E(city)}' if city else 'in this directory'
    winter_empty = ('' if wsvcopts else f'<p class="hint" id="winter-inventory-note">No winter-specific service providers are verified {winter_place} yet. '
                    '<a href="solar-water-heaters-pakistan.html">Read the winter solar guides</a> or ask a listed company directly about availability.</p>')
    # The rating controls stay disabled unless an approved review exists anywhere
    # in the set, so the home page never advertises an empty review filter.
    mropts = '<option value="0">Any rating</option><option value="4">4★ and up</option><option value="4.5">4.5★ and up</option>'
    mrattr = '' if has_review else ' disabled'
    mrhide = '' if has_review else ' hidden'
    return f'''<aside class="rail" id="filters" aria-label="Filters" tabindex="-1">
<h2>Filter installers</h2>
{cityfield}
<div class="field"><span class="lbl" id="st-l">Status</span><div class="seg" role="group" aria-labelledby="st-l" id="status"><button type="button" data-v="" aria-pressed="true">All</button><button type="button" data-v="current" aria-pressed="false">Valid</button><button type="button" data-v="historical" aria-pressed="false">Lapsed</button></div>
<p class="hint">Valid means the validity date printed on the PPIB list hasn’t passed. Lapsed means it has, so ask for the renewed certificate.</p></div>
<div class="field"><label for="size">System size</label><select id="size"><option value="">Any size</option><option value="250">Up to 250 kW</option><option value="500">251 to 500 kW</option><option value="big">Above 500 kW</option></select>
<p class="hint">Based on the printed installer category. Up to 250 kW: C-1, C-2 or C-3. 251 to 500 kW: C-1 or C-2. Above 500 kW: C-1 only.</p></div>
<div class="field"><label for="svc">Service</label><select id="svc"><option value="">Any service</option>{svcopts}{winter_group}</select>
<p class="hint" id="svc-note" hidden>Only includes installers whose own website we have checked ({NSVC} so far).</p>
<p class="hint" id="svc-winter-note" hidden>No confirmed providers for this precise winter service in this directory yet. We do not reassign an existing maintenance or battery tag to it.</p>{winter_source_note}{winter_empty}</div>
<div class="field"{mrhide}><label for="minrating">Rating</label><select id="minrating"{mrattr}>{mropts}</select></div>
<button type="button" class="reset" id="reset">Reset filters</button>
<button type="button" class="btn rail-done" id="rail-done">Show results</button>
</aside>'''

JS = r'''
<script>
(function(){
  const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
  const list=$('#list'), cards=$$('#list .card');
  const q=$('#q'), city=$('#city'), size=$('#size'), svc=$('#svc'), minr=$('#minrating'), sortSel=$('#sort'), count=$('#count'), empty=$('#empty'), note=$('#svc-note'), winterNote=$('#svc-winter-note');
  const WINTER=['thermal','cleaning','lithium','tilt'], isWinter=k=>WINTER.includes(k);
  const stBtns=$$('#status button'); let status='';
  if(cards.some(c=>c.dataset.rating)){minr.disabled=false;minr.closest('.field').hidden=false;if(!sortSel.querySelector('option[value="rating"]'))sortSel.add(new Option('Highest rated','rating'));}
  const sizeOk={'':()=>true,'250':c=>true,'500':c=>c!=='C-3','big':c=>c==='C-1'};
  function apply(){
    const terms=q.value.toLowerCase().trim().split(/\s+/).filter(Boolean), cv=city?city.value:'', sv=svc.value, mr=parseFloat(minr.value||0), sz=size.value;
    note.hidden=!sv||isWinter(sv); if(winterNote) winterNote.hidden=!isWinter(sv)||cards.some(c=>(c.dataset.wsvc||'').split(' ').includes(sv)); let n=0;
    for(const c of cards){
      const ok=(!cv||c.dataset.city===cv)&&(!status||c.dataset.status===status)&&sizeOk[sz](c.dataset.cat)
        &&(!sv||(isWinter(sv)?(c.dataset.wsvc||'').split(' ').includes(sv):c.dataset.svc.split(' ').includes(sv)))&&(!mr||parseFloat(c.dataset.rating||0)>=mr)&&terms.every(t=>c.dataset.hay.includes(t));
      c.hidden=!ok; if(ok) n++;
    }
    empty.hidden=n>0;
    count.textContent=`${n} installer${n===1?'':'s'}`+(cv?` in ${cv}`:'');
    // Hiding cards shrinks the page and the browser clamps the scroll to the bottom (news/footer): bring the results back into view.
    const rs=$('.results'); if(rs&&rs.getBoundingClientRect().bottom<120) rs.scrollIntoView({block:'start',behavior:'instant'});
  }
  function sortCards(){
    const by=sortSel.value, nm=c=>c.querySelector('h3').textContent;
    const rank=c=>(c.dataset.status==='current'?0:2)+(c.dataset.svc?0:1);
    const cmp={
      recommended:(a,b)=>rank(a)-rank(b)||nm(a).localeCompare(nm(b)),
      az:(a,b)=>nm(a).localeCompare(nm(b)),
      valid:(a,b)=>(b.dataset.valid||'').localeCompare(a.dataset.valid||'')||nm(a).localeCompare(nm(b)),
      rating:(a,b)=>(parseFloat(b.dataset.rating||0)-parseFloat(a.dataset.rating||0))||(parseInt(b.dataset.reviews||0)-parseInt(a.dataset.reviews||0))||rank(a)-rank(b)
    }[by];
    [...cards].sort(cmp).forEach(c=>list.append(c));
  }
  stBtns.forEach(b=>b.addEventListener('click',()=>{status=b.dataset.v;stBtns.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));apply();}));
  [q,size,svc,minr].forEach(el=>el.addEventListener(el===q?'input':'change',apply));
  // Evidence badges exist only when the registry has a real source. Clicking
  // one applies its precise winter service filter.
  list.addEventListener('click',e=>{const b=e.target.closest('.wsvc-badge');if(!b)return;svc.value=b.dataset.wsvc||'';apply();});
  if(city) city.addEventListener('change',()=>{apply();try{localStorage.setItem('city',city.value)}catch(e){}});
  sortSel.addEventListener('change',sortCards);
  $('#reset').addEventListener('click',()=>{q.value='';if(city)city.value='';size.value='';svc.value='';minr.value='0';status='';stBtns.forEach((x,i)=>x.setAttribute('aria-pressed',String(i===0)));apply();});
  if(city){let saved='';try{saved=localStorage.getItem('city')||''}catch(e){} if(saved&&[...city.options].some(o=>o.value===saved)) city.value=saved;}
  sortCards(); apply();
  const fin=$('#finder'); if(fin){ const fc=$('#fcity'); if(fc&&city) fc.value=city.value;
    if(fc&&city) fc.addEventListener('change',()=>{city.value=fc.value;city.dispatchEvent(new Event('change'));});
    fin.addEventListener('submit',e=>{e.preventDefault(); if(fc&&city) city.value=fc.value; apply(); $('#installers .results').scrollIntoView();}); }
  // compare up to three
  const bar=$('#cmpbar'), dlg=$('#cmpdlg'), boxes=$$('.cmpbox');
  function chosen(){return boxes.filter(b=>b.checked);}
  function refresh(){const c=chosen();bar.hidden=c.length===0;$('#cmpn').textContent=`${c.length} of 3 selected`;$('#cmpgo').disabled=c.length<2;boxes.forEach(b=>{if(!b.checked)b.disabled=c.length>=3;});}
  boxes.forEach(b=>b.addEventListener('change',refresh));
  $('#cmpclear').addEventListener('click',()=>{boxes.forEach(b=>{b.checked=false;b.disabled=false});refresh();});
  $('#cmpgo').addEventListener('click',()=>{
    const cs=chosen().map(b=>b.closest('.card'));
    const get=(c,sel)=>{const el=c.querySelector(sel);return el?el.innerHTML:'—'};
    const dd=(c,label)=>{const d=[...c.querySelectorAll('.dl div')].find(x=>x.querySelector('dt').textContent.startsWith(label));return d?d.querySelector('dd').innerHTML:'—'};
    const chip=(c,word)=>{const ch=[...c.querySelectorAll('.chip')].find(x=>x.textContent.startsWith(word));return ch?ch.querySelector('b').innerHTML:'—'};
    const rows=[['Status',c=>get(c,'.status')],['Category',c=>c.querySelector('.chip').textContent],['Certificate',c=>chip(c,'Certificate')],['City',c=>get(c,'.place')],
      ['Coverage area',c=>dd(c,'Listed coverage')],['Services',c=>c.querySelector('.svc')?[...c.querySelectorAll('.svc span')].map(s=>s.textContent).join(', '):'Not confirmed yet'],
      ['Rating',c=>c.querySelector('.rated')?c.querySelector('.rated').innerHTML:'No reviews yet'],['Phone',c=>dd(c,'Phone')],['Address',c=>dd(c,'Registered')],['Source',c=>dd(c,'Source')],
      ['',c=>c.querySelector('.actions').innerHTML]];
    $('#cmpbody').innerHTML='<table class="cmpt"><thead><tr><th></th>'+cs.map(c=>'<td>'+c.querySelector('h3').innerHTML+'</td>').join('')+'</tr></thead><tbody>'+rows.map(([l,f])=>'<tr><th>'+l+'</th>'+cs.map(c=>'<td>'+f(c)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
    dlg.showModal();
  });
  $('#cmpclose').addEventListener('click',()=>dlg.close());
  refresh();
  // latest news strip
  const items=$$('#news-list .news-item').slice(0,3), out=$('#latest-list');
  if(items.length&&out){const newest=items[0].querySelector('time')?.getAttribute('datetime');
    for(const it of items){const li=document.createElement('li'),t=it.querySelector('time'),a=it.querySelector('h3 a'),s=it.querySelector('.src');
      if(t&&t.getAttribute('datetime')===newest){const b=document.createElement('span');b.className='badge-new';b.textContent='New';li.append(b);}
      if(t)li.append(t.cloneNode(true)); if(a)li.append(a.cloneNode(true)); if(s){const p=document.createElement('p');p.className='src';p.textContent=s.textContent;li.append(p);} out.append(li);}
    $('#latest').hidden=false;}
})();
</script>'''

def quick_chips(home, rs, city=None):
    """One-tap filters under the search bar. Each sets an existing rail control, so the
    list filters through the same code as the sidebar."""
    btn = lambda attrs, label: f'<button type="button" class="qchip" {attrs} aria-pressed="false">{label}</button>'
    top = [c for c in ('Lahore', 'Karachi', 'Islamabad') if cities.get(c)] if home else []
    chips = [btn(f'data-city="{E(c)}"', f'{E(c)} <span class="n">({cities[c]})</span>') for c in top]
    nv = sum(1 for r in rs if r['status'] == 'current')
    if nv: chips.append(btn('data-status="current"', f'Valid certificates only <span class="n">({nv})</span>'))
    if city == 'Lahore': chips.append(f'<a class="qchip" href="{dha_lahore.FNAME}">DHA list</a>')
    if not chips: return ''
    return f'<div class="quick" role="group" aria-label="Quick filters"><span class="quick-l">Popular:</span>{"".join(chips)}</div>'

QUICK_JS = """<script>(function(){var g=document.querySelector('.quick');if(!g)return;
function el(id){return document.getElementById(id);}
function set(sel,v){var s=el(sel);if(!s)return;s.value=v;s.dispatchEvent(new Event('change'));var f=el('fcity');if(sel==='city'&&f)f.value=v;}
function sync(){var c=el('city'),z=el('size'),st=document.querySelector('#status [aria-pressed=true]');
g.querySelectorAll('.qchip').forEach(function(b){var on=b.dataset.city?(c&&c.value===b.dataset.city):b.dataset.size?(z&&z.value===b.dataset.size):(st&&st.dataset.v===b.dataset.status);b.setAttribute('aria-pressed',String(!!on));});}
g.addEventListener('click',function(e){var b=e.target.closest('.qchip');if(!b)return;var on=b.getAttribute('aria-pressed')==='true';
if(b.dataset.city)set('city',on?'':b.dataset.city);
else if(b.dataset.size)set('size',on?'':b.dataset.size);
else{var t=document.querySelector('#status button[data-v="'+(on?'':b.dataset.status)+'"]');if(t)t.click();}
sync();var r=document.querySelector('#installers .results');if(r)r.scrollIntoView({block:'start'});});
['change','click'].forEach(function(t){document.addEventListener(t,function(){setTimeout(sync,0);});});sync();})();</script>"""

def finder(city=None):
    sel = '' if city else f'<select id="fcity" aria-label="City">{city_options()}</select>'
    return f'''<form class="finder" id="finder" role="search"><div class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="q" type="search" placeholder="Company, area, phone or certificate" aria-label="Search installers" autocomplete="off"></div>{sel}<button class="btn primary" type="submit">Find installers</button></form>'''

# Phones and tablets (<980px): results come first and the filter panel opens from the
# "Filters" button (a disclosure: aria-expanded/aria-controls). Without JS the panel
# simply stays open, as before. Desktop keeps the sticky sidebar.
FILTER_TOGGLE_JS = """<script>(function(){var d=document.querySelector('#installers .dir'),b=document.getElementById('tofilters'),r=document.getElementById('filters'),k=document.getElementById('rail-done'),res=document.querySelector('#installers .results');if(!d||!b||!r||!res)return;d.classList.add('collapsible');
function act(){var n=0;['q','city','size','svc'].forEach(function(id){var e=document.getElementById(id);if(e&&e.value)n++;});var m=document.getElementById('minrating');if(m&&+m.value)n++;var st=r.querySelector('#status [aria-pressed=true]');if(st&&st.dataset.v)n++;return n;}
function label(){var o=d.classList.contains('open'),n=act();b.textContent=o?'Hide filters':(n?'Filters ('+n+')':'Filters');}
function set(o){d.classList.toggle('open',o);b.setAttribute('aria-expanded',String(o));label();}
['input','change','click'].forEach(function(t){r.addEventListener(t,function(){setTimeout(label,0);});});label();
b.addEventListener('click',function(){var o=!d.classList.contains('open');set(o);if(o){r.scrollIntoView({block:'start'});r.focus({preventScroll:true});}});
if(k)k.addEventListener('click',function(){set(false);res.scrollIntoView({block:'start'});b.focus({preventScroll:true});});})();</script>"""

def directory(rs, p, city=None):
    rs = sorted(rs, key=sortkey)
    return f'''<section class="block" id="installers" aria-labelledby="inst-h">
<div class="head"><h2 id="inst-h">{'All solar installers in ' + E(city) if city else 'Solar installers'}</h2></div>
<div class="dir">
{rail(city)}
<div class="results">
<div class="resbar"><p class="count" id="count" aria-live="polite">{len(rs)} installers</p><div class="sort"><label for="sort">Sort by</label><select id="sort"><option value="recommended">Recommended</option><option value="valid">Latest validity date</option><option value="az">Name A–Z</option>{'<option value="rating">Highest rated</option>' if any_reviews(rs) else ''}</select></div><button type="button" class="btn ghost tofilters" id="tofilters" aria-controls="filters" aria-expanded="false">Filters</button></div>
<ul class="list" id="list">
{chr(10).join(card(r, p) for r in rs)}
</ul>
<p class="empty" id="empty" hidden>No installers match. Try a shorter search, or reset the filters.</p>
</div>
</div>
</section>
{FILTER_TOGGLE_JS}
{QUICK_JS}
<div class="cmpbar" id="cmpbar" hidden><span id="cmpn">0 of 3 selected</span><button type="button" class="btn" id="cmpgo" disabled>Compare side by side</button><button type="button" class="btn ghost" id="cmpclear">Clear</button></div>
<dialog class="cmpdlg" id="cmpdlg" aria-labelledby="cmp-h"><div class="dlg-h"><h2 id="cmp-h">Compare installers</h2><button type="button" class="btn ghost" id="cmpclose">Close</button></div><div class="dlg-b" id="cmpbody"></div></dialog>'''

def home_directory(rs, p, json_name):
    """Home-only directory: server-render the first HOME_INITIAL recommended cards.

    The rest of the records arrive lazily from the content-hashed payload named
    on the section by home_directory_data()/the build script below. City pages
    keep using directory() untouched.
    """
    srt = sorted(rs, key=sortkey)
    initial = srt[:HOME_INITIAL]
    has_review = any_reviews(rs)
    rating_opt = '<option value="rating">Highest rated</option>' if has_review else ''
    return f'''<section class="block" id="installers" aria-labelledby="inst-h" data-total="{len(srt)}" data-initial="{HOME_INITIAL}" data-src="assets/{E(json_name)}" data-has-review="{1 if has_review else 0}">
<div class="head"><h2 id="inst-h">Solar installers</h2></div>
<div class="dir">
{rail(None, has_review=has_review)}
<div class="results">
<div class="resbar"><p class="count" id="count" aria-live="polite">Showing {len(initial)} of {len(srt)} installers, recommended first</p><div class="sort"><label for="sort">Sort by</label><select id="sort"><option value="recommended">Recommended</option><option value="valid">Latest validity date</option><option value="az">Name, A to Z</option>{rating_opt}</select></div><button type="button" class="btn ghost tofilters" id="tofilters" aria-controls="filters" aria-expanded="false">Filters</button></div>
<div class="dir-status" id="dir-status" role="status" aria-live="polite"></div>
<ul class="list" id="list" aria-busy="false">
{chr(10).join(card(r, p) for r in initial)}
</ul>
<p class="empty" id="empty" hidden>No installers match. Try a shorter search, or reset the filters.</p>
<button type="button" class="btn ghost showmore" id="showmore" aria-controls="list" hidden>Show more installers</button>
</div>
</div>
</section>
{FILTER_TOGGLE_JS}
{QUICK_JS}
<div class="cmpbar" id="cmpbar" hidden><span id="cmpn" aria-live="polite">0 of 3 selected</span><button type="button" class="btn" id="cmpgo" disabled>Compare side by side</button><button type="button" class="btn ghost" id="cmpclear">Clear</button></div>
<dialog class="cmpdlg" id="cmpdlg" aria-labelledby="cmp-h"><div class="dlg-h"><h2 id="cmp-h">Compare installers</h2><button type="button" class="btn ghost" id="cmpclose">Close</button></div><div class="dlg-b" id="cmpbody"></div></dialog>'''

def home_directory_data(rs):
    """Every record's escaped card HTML plus filter/sort metadata, recommended-first."""
    srt = sorted(rs, key=sortkey)
    return {'total': len(srt), 'initial': HOME_INITIAL, 'generated': DATA_DATE.isoformat(),
            'records': [dict(card_meta(r), html=card(r, '')) for r in srt]}

def cities_section(p, exclude=None):
    out = []
    for prov, cs in PROV.items():
        have = [c for c in cs if c in page_cities and c != exclude]
        if not have: continue
        out.append(f'<div><h3>{E(prov)}</h3><ul class="citytiles">' + ''.join(f'<li><a href="{p}{cslug(c)}.html"><b>{E(c)}</b><span>{cities[c]} listed{", " + str(cur_c[c]) + " valid" if cur_c.get(c) else ""}</span></a></li>' for c in have) + '</ul></div>')
    return f'<section class="block" id="cities" aria-labelledby="cities-h"><div class="head"><h2 id="cities-h">Browse by city</h2><a href="{p}installers/index.html">All {len(cities)} cities ({N})</a></div><p class="hint">“Valid” = the validity date printed on the PPIB certified list is {fdate(TODAY.isoformat())} or later. The rest are lapsed: many renew, so ask for the current certificate.</p><div class="prov">{"".join(out)}</div></section>'

def latest_and_news():
    return ('<section class="block" id="latest" aria-labelledby="latest-h" hidden><div class="head"><h2 id="latest-h">Latest solar news</h2><a href="#news">All news</a></div><ol class="latest" id="latest-list"></ol></section>',
            f'<section class="block" id="news" aria-labelledby="news-h"><div class="head"><h2 id="news-h">Solar news for Pakistan</h2></div>\n  {NEWS}\n</section>')

FAQ = [
 ("How do I check if a solar installer in Pakistan is certified?", "Installers who connect rooftop systems to the grid must be certified under the AEDB (Certification) Regulations, 2021. PPIB publishes the certified lists for categories C-1, C-2 and C-3. Every listing here shows its certificate number, the validity date printed on the list, and which list and page it came from, so you can check it yourself."),
 ("What is the difference between C-1, C-2 and C-3 installers?", "C-1 installers can take systems of any size, including above 500 kW for factories and large sites. C-2 installers are certified for systems up to 500 kW. C-3 installers are certified for systems up to 250 kW, which covers most homes and shops."),
 ("What do “Valid” and “Lapsed” mean?", f"Valid means the validity date printed on the PPIB list is on or after {fdate(TODAY.isoformat())}. Lapsed means that date has passed. Many companies renew, so a lapsed listing isn’t necessarily uncertified; ask the company for its current certificate before you sign."),
 ("Is net metering still available in Pakistan in 2026?", "Not for new connections. NEPRA’s Prosumer Regulations 2026 moved new rooftop users to net billing from 9 February 2026. Exported units are bought at a regulated buy-back rate that is much lower than the price of units you import, so a new system pays back mainly through the power you use yourself. NEPRA proposed that consumers with valid net metering agreements keep their terms until those agreements expire. ProChuno’s net metering guide explains the rules and how to apply; confirm current rates with your distribution company."),
 ("How many quotes should I get before choosing a solar installer?", "Get at least three written quotes. Compare panel and inverter brands, warranty terms, who handles the distribution company paperwork, and after-sales service, not only the price. You can tick Compare on up to three listings to see them side by side."),
 ("How many certified solar installers are listed here?", f"{N} listings across {len(cities)} cities, of which {NCUR} have a validity date still ahead. The largest cities are " + ', '.join(f'{c} ({n})' for c, n in cities.most_common(4)) + '.'),
]

def head(title, desc, canon, ld, extra=''):
    return f'''<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{canon}">
{ICON}
<meta property="og:type" content="website">
<meta property="og:site_name" content="ProChuno">
<meta property="og:url" content="{canon}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:locale" content="en_PK">
<meta property="og:image" content="https://prochuno.com/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://prochuno.com/assets/og.png">
<meta name="theme-color" content="#F7F9FC">
<script>
{THEME_JS}
</script>
{FONTS}
{''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)}
<style>
{CSS}
</style>{extra}'''

def standalone(inner_head, body):
    return f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n{RESET}\n{inner_head}\n{ANALYTICS}\n</head>\n<body>\n{ICON_SPRITE if 'href="#ic-' in body else ''}{body}\n</body>\n</html>\n'

def tiles_html(rs):
    n = len(rs); cur = sum(1 for r in rs if r['status']=='current'); cs = len(set(r['city'] for r in rs)); sv = sum(1 for r in rs if r['svc'])
    return f'''<ul class="tiles">
<li><b>{cur}</b><span>Valid certificates</span><small>validity date on or after {fdate(TODAY.isoformat())}</small></li>
<li><b>{n-cur}</b><span>Lapsed certificates</span><small>printed validity date has passed</small></li>
<li><b>{cs}</b><span>{'Cities with listings' if cs>1 else 'City'}</span><small>across Pakistan</small></li>
<li><b>{sv}</b><span>Services confirmed</span><small>from the company’s own website</small></li>
</ul>'''

def methodology_html(p, full=False):
    hn = 'h2' if not full else 'h2'
    return f'''<div class="method">
<div><{hn}>Methodology</{hn}>
<p>Listings are imported from PPIB’s published lists of installers certified under the AEDB (Certification) Regulations, 2021, categories C-1, C-2 and C-3. Each record keeps the company name, certificate number, validity date, technology, coverage area, registered address, phone numbers and email exactly as printed. Fax numbers are left out.</p>
<p>The city comes from the registered address only, so a company with branches appears under its head office city. The coverage area is the region the certificate is valid for, not an office address.</p>
<p>“Valid” means the validity date printed on the list is on or after {fdate(TODAY.isoformat())}. “Lapsed” means it has passed; many companies renew, so a lapsed listing is not proof that a company is uncertified. Always ask for the current certificate before you sign.</p>
<p>Service tags are added only when a company’s own website lists the service, and the website is linked. ProChuno doesn’t rate installers itself or approve workmanship. Customer reviews are checked before they appear, and the Google button opens the company’s own Google listing.</p>
<p>Lists checked: C-1, C-2 and C-3 lists dated 25 Nov 2026, imported on {fdate(DATA_DATE.isoformat())}. A few companies that are not on the current lists keep the earlier list they came from as their source. Company websites checked in October 2026.</p>
</div>
<div><{hn}>Sources</{hn}>
<ul class="srclist">
<li><a href="{PPIB_FOLDER}" target="_blank" rel="noopener">PPIB certified installer lists</a>, C-3 list dated 25 Nov 2026 ({sum(1 for r in recs if r['cat']=='C-3')} listings)</li>
<li><a href="{PPIB_FOLDER}" target="_blank" rel="noopener">PPIB certified installer lists</a>, C-1 list dated 25 Nov 2026 ({sum(1 for r in recs if r['cat']=='C-1')} listings)</li>
<li><a href="{PPIB_FOLDER}" target="_blank" rel="noopener">PPIB certified installer lists</a>, C-2 list dated 25 Nov 2026 ({sum(1 for r in recs if r['cat']=='C-2')} listings)</li>
<li><a href="https://www.ppib.gov.pk/Netmetering/AEDB_Certification_Regulations_2021.pdf" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a>, for what C-1, C-2 and C-3 allow</li>
<li>Company websites, for service tags ({NSVC} companies so far)</li>
</ul>
<p class="note">Spotted a mistake? Email <a href="mailto:info@prochuno.com">info@prochuno.com</a> or WhatsApp <a href="https://wa.me/{WA_NUM}" target="_blank" rel="noopener">{PHONE_DISP}</a> with the company name and the correct detail.</p>
</div>
</div>'''

SUNLOAD_SVG = '''<svg class="sunload" viewBox="0 0 200 150" aria-hidden="true" focusable="false">
<g class="sl-sun"><g class="sl-rays" stroke="var(--color-accent)" stroke-width="3" stroke-linecap="round"><path d="M100 14v8M100 78v8M64 50h-8M144 50h-8M74.5 24.5l-5.7-5.7M131.2 81.2l-5.7-5.7M125.5 24.5l5.7-5.7M68.8 81.2l5.7-5.7"/></g><circle cx="100" cy="50" r="15" fill="var(--color-accent)"/></g>
<g class="sl-beams" stroke="var(--color-accent)" stroke-width="2.5" stroke-linecap="round" fill="none"><path d="M88 70l-8 18M100 72v16M112 70l8 18"/></g>
<path d="M62 90h76l14 27H48z" fill="var(--color-ink)"/>
<path d="M85 90l-6 27M113 90l6 27M55 103.5h90" stroke="var(--color-paper)" stroke-width="1.5" fill="none"/>
<rect x="50" y="127" width="100" height="14" rx="3" fill="none" stroke="var(--color-ink)" stroke-width="2.5"/>
<rect class="sl-fill" x="54" y="131" width="92" height="6" rx="1.5" fill="var(--cap-ink)"/>
</svg>'''
SPLASH = ('<div id="splash" role="status" aria-label="Loading ProChuno">' + SUNLOAD_SVG + '<p class="splash-t">ProChuno</p></div>'
  '<script>(function(){try{if(sessionStorage.getItem("pc-splash")||matchMedia("(prefers-reduced-motion:reduce)").matches)return;sessionStorage.setItem("pc-splash","1")}catch(e){return}var d=document.documentElement,t=Date.now();d.classList.add("splash-on");function off(){d.classList.remove("splash-on")}function done(){setTimeout(off,Math.max(0,900-(Date.now()-t)))}if(document.readyState==="complete")done();else addEventListener("load",done);setTimeout(off,1600)})();</script>'
  '<template id="sunload-tpl">' + SUNLOAD_SVG.replace('class="sunload"','class="sunload sm"') + '</template>')

def home_body(p='', home_json=''):
    latest, news = latest_and_news()
    faq = '\n'.join(f'<details class="faq"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in FAQ)
    return f'''{SPLASH}<div class="wrap">
{nav(p)}
<header class="hero">
  <h1>Find solar companies and installers in Pakistan</h1>
  <p class="lede">Compare <a href="#installers">{N} solar companies on PPIB’s certified installer lists</a> across {len(cities)} cities. Check certificate validity and contact installers directly.</p>
  {finder()}
  <p class="factline"><svg class="ok-ic" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><circle cx="8" cy="8" r="8"/><path d="m4.6 8.2 2.2 2.2 4.6-4.8" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span><b>{NCUR}</b> with a certificate date still valid · data checked {fdate(DATA_DATE.isoformat())}.<span class="fl-more"> For the rest the printed date has passed; many renew, so confirm the current certificate before you book.</span></span></p>
  {quick_chips(True, recs)}
</header>
<main>
{home_directory(recs, p, home_json)}
{latest}
{winter.home_widget_section(WINTER_CTX)}
{cities_section(p)}
{news}
<section class="block" id="faq" aria-labelledby="faq-h"><h2 id="faq-h">Common questions</h2>
{faq}
</section>
<section class="block" id="method" aria-label="How this directory works">
{methodology_html(p)}
</section>
</main>
{footer(p)}
</div>
{HOME_JS}
{helper(p)}
{HELPER_JS}'''

def home_ld():
    return [{"@context":"https://schema.org","@type":"Organization","@id":SITE+"#organization","name":"ProChuno","alternateName":["Pro Chuno","پرو چنو"],"url":SITE,"logo":SITE+"assets/logo.png","email":"info@prochuno.com","telephone":"+923254967648","contactPoint":{"@type":"ContactPoint","telephone":"+923254967648","contactType":"customer support","areaServed":"PK","availableLanguage":["en","ur"]},"areaServed":"PK","description":"Independent directory of PPIB/AEDB-certified solar installers in Pakistan."},
            {"@context":"https://schema.org","@type":"WebSite","@id":SITE+"#website","name":"ProChuno","alternateName":["Pro Chuno","پرو چنو","Pakistan Solar Installers"],"url":SITE,"description":"Directory of PPIB/AEDB-certified solar installers in Pakistan."},
            {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in FAQ]},
            # The installers rendered on the page, pointing at their profiles (which carry the LocalBusiness markup).
            {"@context":"https://schema.org","@type":"ItemList","name":"Certified solar installers in Pakistan","numberOfItems":HOME_INITIAL,"itemListElement":[{"@type":"ListItem","position":i+1,"url":f"{SITE}installers/{r['slug']}.html","name":r['name']} for i,r in enumerate(sorted(recs,key=sortkey)[:HOME_INITIAL])]}]

HOME_TITLE = 'Solar Companies & Installers in Pakistan | ProChuno Directory'
HOME_DESC = f'Find solar companies and installers in {len(cities)} Pakistani cities. Compare {N} PPIB/AEDB certified-list records, certificate dates and contact details, then call or WhatsApp directly.'

# Electricity company (DISCO) per city page, with the official page checked on 3 Nov 2026.
# kind: 'page' = its own net-metering / net-billing page; 'site' = official website only
# (no net-metering page found); None = no official page could be reached, so no link.
# Add or change a link only after opening it and confirming it is the company's own site.
UTILITY = {
    'Lahore': ('LESCO', 'https://www.lesco.gov.pk/NetMetering/NetMetering.asp', 'page'),
    'Karachi': ('K-Electric', 'https://ke.com.pk/new-connections/net-metering/', 'page'),
    'Islamabad': ('IESCO', 'https://www.iesco.com.pk/', 'site'),
    'Rawalpindi': ('IESCO', 'https://www.iesco.com.pk/', 'site'),
    'Peshawar': ('PESCO', None, None),
    'Multan': ('MEPCO', 'https://mepco.com.pk/sop-disco-net-metering/', 'page'),
    'Rahim Yar Khan': ('MEPCO', 'https://mepco.com.pk/sop-disco-net-metering/', 'page'),
    'Faisalabad': ('FESCO', 'https://www.fesco.com.pk/net_metering', 'page'),
    'Gujranwala': ('GEPCO', 'https://www.gepco.com.pk/NetMetering.aspx', 'page'),
    'Hyderabad': ('HESCO', 'https://www.hesco.gov.pk/net_metering.asp', 'page'),
    'Quetta': ('QESCO', 'http://qesco.com.pk/Netmeating.aspx', 'page'),
    'Bahawalpur': ('MEPCO', 'https://mepco.com.pk/sop-disco-net-metering/', 'page'),
    'Nowshera': ('PESCO', None, None),
}
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

def city_yield(c):
    """PVGIS long-term output for 1 kW in this city, from the stored winter data (None if not modeled)."""
    v = WINTER_PVGIS['cities'].get(c)
    if not v: return None
    s = v['standard']; e = [m['E_m'] for m in s['months']]
    return dict(tilt=s['inputs']['mounting_system']['fixed']['slope']['value'], year=round(sum(e)),
                dec=round(e[11]), jun=round(e[5]), low=MONTHS[min(range(12), key=lambda i: e[i])],
                y0=s['inputs']['meteo_data']['year_min'], y1=s['inputs']['meteo_data']['year_max'])

def city_guide(c, rs):
    if c not in UTILITY: return ''
    co, link, kind = UTILITY[c]
    nv = sum(1 for r in rs if r['status'] == 'current')
    cats = Counter(r['cat'] for r in rs)
    svc = sum(1 for r in rs if r['svc'])
    catline = ', '.join(f'{cats[k]} in {k} ({CATTXT[k][0].lower()+CATTXT[k][1:]})' for k in ('C-1','C-2','C-3') if cats[k])
    if kind == 'page':
        where = f'<a href="{E(link)}" target="_blank" rel="noopener">{E(co)}’s official net-metering page</a>'
        where_txt = f"{co}’s official net-metering page"
    elif kind == 'site':
        where = f'<a href="{E(link)}" target="_blank" rel="noopener">{E(co)}’s official website</a> or your local {E(co)} customer service centre'
        where_txt = f"{co}’s official website or your local {co} customer service centre"
    else:
        where = f'your local {E(co)} customer service centre'
        where_txt = where
    y = city_yield(c)
    faq = [
        (f"How many solar companies are there in {c}?", f"{len(rs)} {'company' if len(rs)==1 else 'companies'} with a registered office in {c} {'is' if len(rs)==1 else 'are'} on the PPIB certified installer lists: {catline}. " + (f"{nv} have a validity date still ahead." if nv else "Their printed validity dates have passed; many renew, so ask for the current certificate.")),
        (f"Which electricity company handles net billing in {c}?", f"{co} supplies {c}. Rooftop systems connected to the grid apply through {co}; check {where_txt} for the current forms and terms, because new connections moved from net metering to net billing in February 2026."),
        (f"Which solar company in {c} is the best?", f"ProChuno doesn’t rank companies by workmanship. Shortlist three that suit your system size, confirm each one’s current certificate, and compare written quotes for the same size and backup."),
        (f"Do I need a certified installer for net billing in {c}?", f"Grid-connected rooftop systems must be installed by an AEDB-certified installer, and the application goes to {co}. Ask the installer for its current certificate before you sign."),
    ]
    if y:
        faq.insert(1, (f"How much electricity does a 10 kW solar system produce in {c}?",
            f"About {y['year']*10:,} units a year, or roughly {round(y['year']*10/12):,} a month on average, for panels facing south at {y['tilt']}°, on PVGIS long-term averages for {c} ({y['y0']}–{y['y1']}). "
            f"December comes out at about {y['dec']*10:,} units, close to June’s {y['jun']*10:,}, partly because heat lowers panel output and monsoon cloud cuts sunshine; the lowest month is {y['low']}. "
            f"These are modeled figures: smog, dust, shade and wiring losses lower real output."))
    out = f'''<p>Each kilowatt of panels in {E(c)} produces about <strong>{y['year']:,} units a year</strong> (PVGIS long-term average, south-facing at {y['tilt']}°), so a 10 kW system averages about {round(y['year']*10/12):,} units a month. Output in December is close to June’s; the lowest month is {y['low']}. Modeled, not measured: smog, dust and shade lower real output. <a href="winter-solar-calculator.html#city={urllib.parse.quote(c)}">See the month-by-month figures</a>.</p>''' if y else ''
    src = (' Output figures: <a href="https://re.jrc.ec.europa.eu/pvg_tools/en/" target="_blank" rel="noopener">PVGIS 5.3</a>, '
           'European Commission Joint Research Centre, 1 kW crystalline silicon with 14% system loss.') if y else ''
    return f'''<section class="block" id="guide" aria-labelledby="guide-h"><div class="head"><h2 id="guide-h">Choosing a solar company in {E(c)}</h2></div>
<p>{len(rs)} companies on the PPIB lists have their <strong>registered office</strong> in {E(c)}. Companies based elsewhere may also work here, and a company listed here may not have a branch near you, so ask about their {E(c)} team and site visits.{f' {svc} of them have services confirmed from their own website.' if svc else ''}</p>
<p><strong>Electricity company:</strong> {E(co)}. Net-billing applications for {E(c)} go to {E(co)}; check {where} for the current forms and terms.</p>
{f'<p><strong>DHA Lahore:</strong> DHA keeps its own list of approved solar companies. See <a href="{dha_lahore.FNAME}">DHA Lahore approved solar companies and their PPIB certificates</a>.</p>' if c == 'Lahore' else ''}
{out}
<ol class="checks">
<li>Use the size calculator to get a rough system size from your bill: <a href="solar-calculator.html">solar size calculator</a>.</li>
<li>Filter this list by category and validity, and tick Compare on up to three companies.</li>
<li>Ask each for its current AEDB certificate, a site survey and a written quote for the same size and backup.</li>
<li>Check current net-billing terms and the application process with {where}, and read <a href="guides/net-metering-pakistan.html">how net billing works</a>.</li>
</ol>
{''.join(f'<details class="faq"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)}
<p class="hint">Electricity-company pages checked 3 Nov 2026.{src}</p>
</section>'''

def quote_cta(c):
    return (f'<section class="panel qcta" aria-labelledby="cta-q-h"><p><strong id="cta-q-h">Get three written quotes in {E(c)}.</strong> '
            f'Send your bill details once; up to three installers listed for {E(c)} contact you. Free, and nobody is ranked.</p>'
            f'<a class="btn primary" href="get-quotes.html">Request 3 written quotes</a></section>')

def city_page(c):
    rs = [r for r in recs if r['city'] == c]
    latest, news = latest_and_news()
    url = f'{SITE}{cslug(c)}.html'
    nv = sum(1 for r in rs if r['status'] == 'current')
    title = f'Solar Companies in {c}: {nv} with Valid Certificates | ProChuno' if nv else f'Solar Companies & Installers in {c} | {len(rs)} listed | ProChuno'
    desc = (f'{len(rs)} solar companies in {c} from official PPIB/AEDB lists, {nv} with valid certificates. Check the certificate, call or WhatsApp, or get 3 free quotes.' if nv and len(rs) > 1 else f'{len(rs)} solar {"company" if len(rs)==1 else "companies"} and {"installer" if len(rs)==1 else "installers"} in {c} from PPIB/AEDB certified lists{", " + str(nv) + " with a validity date still ahead" if nv else ""}. Certificate, validity date, address, phone and WhatsApp for each; contact them directly.')
    body = f'''<div class="wrap">
{nav('')}
<p class="crumb"><a href="/">Home</a> / {E(CITY2PROV.get(c,''))} / {E(c)}</p>
<header class="hero">
  <h1>Solar companies and installers in {E(c)}</h1>
  <p class="lede"><a href="#installers">{len(rs)} solar installer{'s' if len(rs)>1 else ''} in {E(c)}</a> from PPIB’s certified installer lists. Compare certificates and validity dates, then call or WhatsApp them directly.</p>
  {finder(city=c)}
  <p class="factline"><svg class="ok-ic" viewBox="0 0 16 16" aria-hidden="true" focusable="false"><circle cx="8" cy="8" r="8"/><path d="m4.6 8.2 2.2 2.2 4.6-4.8" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span>{f'<b>{nv}</b> with a certificate date still valid · data checked' if nv else 'Data checked'} {fdate(DATA_DATE.isoformat())}.<span class="fl-more"> {'For the rest' if nv else 'For these listings'} the printed date has passed; many renew, so ask for the current certificate.</span></span></p>
  {quick_chips(False, rs, c)}
</header>
<main>
{quote_cta(c)}
{directory(rs, '', c)}
{winter.city_winter_section(WINTER_CTX, c)}
{city_guide(c, rs)}
{latest}
{cities_section('', exclude=c)}
{news}
</main>
{footer('')}
</div>
{JS}
{helper('', c)}
{HELPER_JS}'''
    ld = [{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"ProChuno","item":SITE},{"@type":"ListItem","position":2,"name":f"Solar installers in {c}","item":url}]},
          {"@context":"https://schema.org","@type":"ItemList","name":f"Certified solar installers in {c}","numberOfItems":len(rs),"itemListElement":[{"@type":"ListItem","position":i+1,"url":f"{SITE}installers/{r['slug']}.html","name":r['name']} for i,r in enumerate(sorted(rs,key=sortkey))]}]
    return standalone(head(title, desc, url, ld), body)

DHA_META, _dha_rows = dha_lahore.load(recs)
DHA_SLUGS = {x['slug'] for _, _, x in _dha_rows if x}
def profile(r, others):
    name, c = r['name'], r['city']
    # Built here, not nested in the page f-string: Netlify runs Python 3.11, which rejects
    # an f-string nested inside another that uses the same quote character.
    city_link = f'<a href="../{cslug(c)}.html">{E(c)}</a>' if c in page_cities else f'<a href="index.html#{city_anchor(c)}">{E(c)}</a>'
    see_all = f'<a href="../{cslug(c)}.html">See all in {E(c)}</a>' if c in page_cities else (f'<a href="index.html#{city_anchor(c)}">See all in {E(c)}</a>' if others else '')
    url = f"{SITE}installers/{r['slug']}.html"
    avg, cnt = rstats(r['slug'])
    hist = r['status'] == 'historical'
    nums = ', '.join(f'<a href="{tel(n)}">{E(n)}</a>' for n in r['nums']) or E(r['phone']) or 'Not provided'
    faq = [(f"Is {name} a certified solar installer?", f"{name} is on the {r['list']} published by PPIB ({fdate(r['listdate'])}), with certificate {r['cert']} in category {r['cat']}. " + (f"The validity date printed on the list is {fdate(r['valid'])}, which has passed, so ask the company for its renewed certificate before you sign." if hist else f"The validity date printed on the list is {fdate(r['valid'])}.")),
           (f"What size of solar system can {name} install?", f"Category {r['cat']}: {CATLONG[r['cat']]}."),
           (f"Where is {name} located?", r['addr'] + (f" The list shows its coverage area as {r['area']}." if r['area'] else '')),
           (f"How do I contact {name}?", f"Phone: {r['phone'] or 'not provided'}." + (f" Email: {r['email']}." if r['email'] else ''))]
    if r['svc']: faq.append((f"What services does {name} offer?", "According to its own website: " + ', '.join(LBL[x] for x in r['svc']) + "."))
    svc = (f'<section class="panel"><h2>Services</h2><div class="svc" style="grid-column:auto">' + ''.join(f'<span>{E(LBL[x])}</span>' for x in r['svc']) + f'</div><p class="note">Listed on the company’s own website, <a href="{E(r["web"])}" target="_blank" rel="noopener nofollow">{E(host(r["web"]))}</a>, checked October 2026.</p></section>') if r['svc'] else \
          f'<section class="panel"><h2>Services</h2><p class="note">We haven’t confirmed this company’s services yet. Ask them directly, or, if this is your company, <a href="mailto:info@prochuno.com?subject={urllib.parse.quote("Update listing: "+name)}">send us your services</a>.</p></section>'
    winter_evidence = WSVC_EVIDENCE.get(r['slug'], [])
    winter_svc = ('<section class="panel"><h2>Winter-relevant services</h2>'
                  '<p class="note">These services are advertised on the company’s website. '
                  'This is not proof of current PPIB certification or appointment availability.</p><ul>'
                  + ''.join(f'<li>{E(WSVC_LABELS[row["service"]])}: '
                            f'<a href="{E(row["source_url"])}" target="_blank" rel="noopener nofollow">company source</a> '
                            f'(checked {E(fdate(row["checked_on"]))})</li>' for row in winter_evidence)
                  + '</ul></section>') if winter_evidence else ''
    if cnt:
        revs = f'<p class="rated" style="grid-column:auto"><b>★ {avg} out of 5</b> <span>{cnt} review{"s" if cnt>1 else ""}</span></p>' + ''.join(f'<div class="rv"><p class="rv-h"><b>{"★"*int(x["rating"])}{"☆"*(5-int(x["rating"]))}</b> {E(x["name"])} · <span class="note">{E(x.get("date",""))}</span></p><p>{E(x["text"])}</p></div>' for x in REV[r['slug']])
    else:
        revs = f'<p class="note">No reviews on ProChuno yet. Used {E(name)}? Your review helps others choose.</p>'
    ld = [{"@context":"https://schema.org","@type":"LocalBusiness","name":name,"url":url,"telephone":r['phone'],**({"email":r['email']} if r['email'] else {}),
           "address":{"@type":"PostalAddress","streetAddress":r['addr'],"addressLocality":c,"addressCountry":"PK"},"areaServed":r['area'] or c,"knowsAbout":"Solar PV installation",
           **({"aggregateRating":{"@type":"AggregateRating","ratingValue":avg,"reviewCount":cnt,"bestRating":5,"worstRating":1}} if cnt else {})},
          {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"ProChuno","item":SITE},*([{"@type":"ListItem","position":2,"name":f"Solar installers in {c}","item":f"{SITE}{cslug(c)}.html"}] if c in page_cities else []),{"@type":"ListItem","position":3 if c in page_cities else 2,"name":name,"item":url}]},
          {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faq]}]
    title = next(t for t in (f'{name}, {c} | Solar installer ({r["cat"]}) | ProChuno', f'{name}, {c} | Solar installer | ProChuno', f'{name}, {c} | ProChuno', f'{name} | ProChuno') if len(t) <= 60 or t.endswith(f'{name} | ProChuno'))
    _st = 'certificate valid' if r['status'] == 'current' else 'validity date passed'
    desc = next(d for d in (f'{name}, {c}: PPIB/AEDB certified solar installer ({r["cat"]}), {_st}. Certificate {r["cert"]}, address, phone and WhatsApp.', f'{name}, {c}: PPIB/AEDB solar installer ({r["cat"]}), {_st}. Address, phone and WhatsApp.', f'{name}, {c}: PPIB/AEDB solar installer, {_st}. Phone and WhatsApp.') if len(d) <= 158 or d.endswith('Phone and WhatsApp.'))
    sim = ''.join(f'<li><a href="{o["slug"]}.html"><b>{E(o["name"])}</b><span>{o["cat"]}, {STATUS_LABEL[o["status"]].lower()}</span></a></li>' for o in others)
    acts = (f'<a class="btn call" href="{tel(r["nums"][0])}">{PHONE_IC}Call</a>' if r['nums'] else '') + (f'<a class="btn wa" href="{wa(r)}" target="_blank" rel="noopener">{WAICON}WhatsApp</a>' if r['wa'] else '') + f'<a class="btn ghost" href="{maps(r)}" target="_blank" rel="noopener">{PIN_IC}Reviews and map on Google</a>'
    body = f'''<div class="wrap">
{nav('../')}
<p class="crumb"><a href="/">Home</a> / {city_link} / {E(name)}</p>
<main>
<header class="phead">
  <div class="badges">{status_badge(r)}<span class="chip cat-{r['cat'].lower()}"><b>{r['cat']}</b>, {CATTXT[r['cat']][0].lower()+CATTXT[r['cat']][1:]}</span>{'' if r['tech']=='Solar' else f'<span class="chip">{E(r["tech"])}</span>'}{'<span class="chip">Services confirmed</span>' if r['svc'] else ''}{old_list_chip(r)}</div>
  <h1>{E(name)}</h1>
  <p class="note">{E(r['addr'])}</p>
  {f'<p class="rated" style="grid-column:auto"><b>★ {avg}</b> <span>{cnt} review{"s" if cnt>1 else ""} on ProChuno</span></p>' if cnt else ''}
  <div class="gbadge" id="g-rating" data-q="{E(name)}, {E(r['addr'])}" data-name="{E(name)}" hidden></div>
  <div class="pactions">{acts}</div>
</header>
<div class="playout">
<div class="stack">
<section class="panel"><h2>Key facts</h2>
<dl class="facts">
<div><dt>Company</dt><dd>{E(name)}</dd></div>
<div><dt>City</dt><dd>{city_link}, {E(CITY2PROV.get(c,''))}</dd></div>
<div><dt>Registered address</dt><dd>{E(r['addr'])}</dd></div>
<div><dt>Phone</dt><dd>{nums}</dd></div>
<div><dt>Email</dt><dd>{f'<a href="mailto:{E(r["email"])}">{E(r["email"])}</a>' if r['email'] else 'Not provided'}</dd></div>
{f'<div><dt>Website</dt><dd><a href="{E(r["web"])}" target="_blank" rel="noopener nofollow">{E(host(r["web"]))}</a></dd></div>' if r['web'] else ''}
<div><dt>Certificate</dt><dd>{E(r['cert'])} <a href="../tools/installer-certificate-check.html">How to check it on PPIB's list</a></dd></div>
<div><dt>Category</dt><dd>{r['cat']}: {CATLONG[r['cat']]}</dd></div>
<div><dt>Validity date (on list)</dt><dd>{fdate(r['valid'])}{'' if not hist else ', lapsed'}</dd></div>
<div><dt>Technology</dt><dd>{E(r['tech'])}</dd></div>
<div><dt>Listed coverage area</dt><dd>{E(r['area']) or 'Not shown on this list'}</dd></div>
<div><dt>Source</dt><dd>{E(source_line(r))}</dd></div>
{f'<div><dt>DHA Lahore</dt><dd>Named on DHA Lahore&rsquo;s approved solar companies list (to {fdate(DHA_META["list_date"])}). <a href="../{dha_lahore.FNAME}">See the DHA Lahore list</a></dd></div>' if r['slug'] in DHA_SLUGS else ''}
</dl>
{f'<p class="warnbox">The validity date printed on the PPIB list ({fdate(r["valid"])}) has passed. The company may have renewed. Ask for its current AEDB certificate, or check with PPIB, before you sign.</p>' if hist else ''}{'' if on_latest_list(r) else f'<p class="warnbox">This company is on PPIB’s {fdate(r["listdate"])} list but not on the newest {r["cat"]} list ({fdate(LATEST_LIST[r["cat"]])}). Ask the company for its current AEDB certificate, or check with PPIB, before you sign.</p>'}
</section>
{svc}
{winter_svc}
<section class="panel"><h2>Is this your company?</h2><p class="note">Add this link to your website so customers can see your certificate details. It says you are listed on ProChuno; it is not a certification or endorsement.</p><textarea class="badgecode" readonly rows="2" aria-label="Link code for your website" onfocus="this.select()">&lt;a href="{url}"&gt;{E(name)} on ProChuno: certificate and contact details&lt;/a&gt;</textarea><p class="note">To update your details, email <a href="mailto:info@prochuno.com?subject={urllib.parse.quote("Update listing: "+name)}">info@prochuno.com</a>.</p></section>
<section class="panel"><h2>Questions about {E(name)}</h2>
{''.join(f'<details class="faq"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q,a in faq)}
</section>
</div>
<aside class="stack">
<section class="panel"><h2>Reviews</h2>
{revs}
{formcfg.form_open('review', 'class="review"', '../thanks.html', SITE+'thanks.html', 'New review: '+name)}
<input type="hidden" name="company" value="{E(name)}"><input type="hidden" name="slug" value="{r['slug']}">
<p class="hidden-field"><label>Leave empty <input name="bot-field"></label></p>
<fieldset style="border:0;padding:0;margin:0"><legend class="note">Your rating</legend>
<div class="stars">{''.join(f'<input type="radio" id="r{i}" name="rating" value="{i}" required><label for="r{i}" title="{i} star{"s" if i>1 else ""}">★</label>' for i in range(5,0,-1))}</div></fieldset>
<input type="text" id="rv-name" name="name" placeholder="Your name" required aria-label="Your name">
<input type="text" id="rv-phone" name="phone" placeholder="Phone (private, for verification)" aria-label="Phone, kept private">
<textarea id="rv-text" name="review" rows="4" placeholder="What did they install, and how was the work?" required aria-label="Your review"></textarea>
<button class="btn" type="submit">Submit review</button>
<p class="note" id="formmsg">We check every review before it appears.</p>
</form>
</section>
<section class="panel"><h2>Is this your company?</h2>
<p class="note">Add your services, photos, hours and a description, or correct a detail.</p>
<a class="btn ghost" href="mailto:info@prochuno.com?subject={urllib.parse.quote('Claim listing: '+name)}">Claim this listing</a>
<p class="note"><a href="mailto:info@prochuno.com?subject={urllib.parse.quote('Report a problem: '+name)}">Report a problem with this listing</a></p>
</section>
</aside>
</div>
{f'<section class="block"><div class="head"><h2>Other solar installers in {E(c)}</h2>{see_all}</div><ul class="citytiles simlist">{sim}</ul></section>' if sim else ''}
</main>
{footer('../')}
</div>
<script>
(function(){{const f=document.querySelector('form.review'); if(!f) return;
 const live=/prochuno\\.com$|netlify\\.app$|workers\\.dev$/.test(location.hostname);
 f.addEventListener('submit',e=>{{ if(!live){{e.preventDefault(); document.getElementById('formmsg').textContent='Reviews open once the site is live on prochuno.com.';}} }});
}})();
</script>
<script src="../assets/google-rating.js" defer></script>
{helper('../', c)}
{HELPER_JS}'''
    return standalone(head(title, desc, url, ld), body)

# ---------- write everything
# Shared context for the winter solar module. The home widget gets only the
# reduced Nov-Dec-Jan view; the calculator page gets the full stored series.
WINTER_BASE = {'site': SITE, 'site_relative': '', 'wa_num': WA_NUM, 'pvgis': WINTER_PVGIS,
               'winter_counts': WINTER_COUNTS}
WINTER_CTX = dict(WINTER_BASE, home_data=WINTER_HOME_DATA, calc_data=WINTER_CALC_DATA,
                  scripts=WINTER_SCRIPT_SRC['widget'])
WINTER_PAGE_CTX = dict(WINTER_BASE, home_data=WINTER_HOME_DATA, calc_data=WINTER_CALC_DATA,
                       scripts=WINTER_SCRIPT_SRC['calc'])
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(f'{OUT}/installers'); os.makedirs(f'{OUT}/assets')
# Full home directory for the lazy fetch. Netlify caches /assets/* for seven
# days, so the payload name carries a hash of its own bytes and the home page
# references that exact name (no unversioned fallback). The hash covers all
# records' escaped card HTML plus dates, status and review metadata, so any
# content change produces a new URL.
home_payload = json.dumps(home_directory_data(recs), ensure_ascii=False, separators=(',', ':')).encode('utf-8')
home_sha = hashlib.sha256(home_payload).hexdigest()[:16]
home_json = f'home-installers-{home_sha}.json'
with open(f'{OUT}/assets/{home_json}', 'wb') as fh:
    fh.write(home_payload)
hb = home_body('', home_json)
# artifact page (skeleton added at publish) and standalone index
if os.environ.get('ARTIFACT'): open('page.html', 'w').write(head(HOME_TITLE, HOME_DESC, SITE, home_ld()) + '\n' + hb + '\n' + PREVIEW_JS + '\n')
open(f'{OUT}/index.html', 'w').write(standalone(head(HOME_TITLE, HOME_DESC, SITE, home_ld()), hb))
for c in page_cities:
    open(f'{OUT}/{cslug(c)}.html', 'w').write(city_page(c))
# Cities without a page (fewer than PAGE_MIN_VALID valid installers) send their URL home.
open(f'{OUT}/_redirects', 'w').write(''.join(f'/{cslug(c)}.html / 301\n' for c in sorted(cities) if c not in page_cities))
byc = {}
for r in recs: byc.setdefault(r['city'], []).append(r)
for c, lst in byc.items():
    lst = sorted(lst, key=sortkey)
    for i, r in enumerate(lst):
        others = [lst[(i+k) % len(lst)] for k in range(1, min(7, len(lst)))]
        open(f"{OUT}/installers/{r['slug']}.html", 'w').write(profile(r, others))
open(f'{OUT}/assets/google-rating.js', 'w').write(GJS)
for _filename, _content in WINTER_ASSETS.values():
    pathlib.Path(OUT, 'assets', _filename).write_bytes(_content)
for f in os.listdir('static'): shutil.copy(f'static/{f}', f'{OUT}/assets/{f}')
def simple_page(fname, title, desc, inner, ld=[] ,robots='index, follow', extra=''):
    prefix = '../' * fname.count('/')
    pathlib.Path(OUT, fname).parent.mkdir(parents=True, exist_ok=True)
    body = f'<div class="wrap">{nav(prefix)}<main class="doc">{inner}</main>{footer(prefix)}</div>'
    open(f'{OUT}/{fname}', 'w').write(standalone(head(title, desc, SITE+fname, ld, extra).replace('index, follow', robots), body))
def all_installers_html():
    jump = ' · '.join(f'<a href="#{city_anchor(c)}">{E(c)} ({cities[c]})</a>' for c in sorted(cities))
    groups = list(PROV.items())
    extra_cities = sorted(set(cities) - set(CITY2PROV))
    if extra_cities:
        groups.append(('Other cities', extra_cities))
    sections = []
    for prov, cs in groups:
        have = [c for c in cs if byc.get(c)]
        if not have:
            continue
        p_id = 'prov-' + re.sub(r'[^a-z0-9]+', '-', prov.lower()).strip('-')
        city_blocks = []
        for c in have:
            lst = sorted(byc[c], key=sortkey)
            nv = cur_c.get(c, 0)
            cnt = f'{len(lst)} listed' + (f', {nv} valid' if nv else ', 0 valid')
            ch = f'<a href="../{cslug(c)}.html">{E(c)}</a>' if c in page_cities else E(c)
            items = ''.join(
                f'<li><a href="{r["slug"]}.html"><b>{E(r["name"])}</b>'
                f'<span>{r["cat"]}, {STATUS_LABEL[r["status"]].lower()} ({fdate(r["valid"])})</span></a></li>'
                for r in lst
            )
            city_blocks.append(f'<div id="{city_anchor(c)}"><h3>{ch} <span>({cnt})</span></h3><ul class="citytiles simlist">{items}</ul></div>')
        sections.append(f'<section class="block" aria-labelledby="{p_id}"><div class="head"><h2 id="{p_id}">{E(prov)}</h2></div><div class="prov">{"".join(city_blocks)}</div></section>')
    return (f'<p class="crumb"><a href="/">Home</a> / All installers by city</p>'
            f'<header class="phead"><h1>All certified solar installers by city</h1>'
            f'<p class="note">{N} companies across {len(cities)} cities from PPIB’s certified installer lists, grouped by registered office city ({NCUR} with a certificate date on or after {fdate(TODAY.isoformat())}). Valid certificates appear first; a lapsed printed date does not prove a company has not renewed.</p></header>'
            f'<nav class="panel prose" aria-label="Jump to city"><p><strong>Cities A to Z:</strong> {jump}</p></nav>'
            + ''.join(sections))

simple_page('installers/index.html', 'All Certified Solar Installers in Pakistan | ProChuno',
  f'All {N} PPIB/AEDB certified-list solar installers across {len(cities)} Pakistani cities, grouped by city with category and certificate validity ({NCUR} valid).',
  all_installers_html(),
  [{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"ProChuno","item":SITE},{"@type":"ListItem","position":2,"name":"All installers by city","item":SITE+"installers/index.html"}]}])
simple_page('methodology.html','How ProChuno works | Methodology and sources','How ProChuno builds its directory of certified solar installers in Pakistan: sources, checks, validity status and how to report a mistake.',
  f'<p class="crumb"><a href="/">Home</a> / How this directory works</p><header class="phead"><h1>How this directory works</h1><p class="note">Where every listing comes from, what “Valid” and “Lapsed” mean, and how to correct a detail.</p></header>{methodology_html("", True)}',
  [{"@context":"https://schema.org","@type":"Dataset","name":"ProChuno directory of certified solar installers in Pakistan","description":f"{N} solar installer listings from PPIB certified installer lists (C-1, C-2, C-3), with certificate number, validity date, coverage area, registered address and contact details.","url":SITE+"methodology.html","creator":{"@type":"Organization","name":"ProChuno","url":SITE},"isBasedOn":PPIB_FOLDER,"spatialCoverage":"Pakistan","dateModified":DATA_DATE.isoformat(),"license":"https://prochuno.com/methodology.html"}])
simple_page('privacy.html','Privacy | ProChuno','How ProChuno handles visitor data, analytics and reviews.',
  '<p class="crumb"><a href="/">Home</a> / Privacy</p><header class="phead"><h1>Privacy</h1></header><div class="panel prose"><p>ProChuno is a free directory. You can search and contact installers without creating an account.</p><p><strong>Analytics.</strong> We use Google Analytics and Microsoft Clarity to understand which pages and filters people use, so we can improve the site. They collect information such as pages visited, device type, approximate location and how the page is used. Clarity masks text you type into forms. We don’t sell this data.</p><p><strong>Claude connector.</strong> Questions sent to the <a href="claude-connector.html">ProChuno connector</a> at prochuno.com/mcp are answered from the public directory data and are not stored by ProChuno. Cloudflare, which hosts the site, processes these requests like any other page request.</p><p><strong>Reviews.</strong> If you submit a review, we store your name, rating, comment and optional phone number. Only your name, rating and comment are published, after we check the review. Your phone number is used only to verify the review.</p><p><strong>Contacting installers.</strong> Call and WhatsApp buttons open your phone or WhatsApp directly. ProChuno doesn’t see those conversations.</p><p><strong>Quote requests.</strong> If you use the quote desk, we store the details you submit (city, system size, monthly units, roof type, timeline, your name, your WhatsApp number and any notes) and share them with up to three installers listed for your city so they can contact you. We do not sell your details and we do not add you to a marketing list. Ask us to delete a request by emailing <a href="mailto:info@prochuno.com">info@prochuno.com</a>.</p><p><strong>Questions or removal requests.</strong> Email <a href="mailto:info@prochuno.com">info@prochuno.com</a> or call or WhatsApp +92 325 4967648.</p></div>')
ABOUT_BODY = f"""<p class="crumb"><a href="/">Home</a> / About</p>
<header class="phead"><h1>About ProChuno</h1><p class="note">Who runs this directory, why it exists and how it stays independent.</p></header>
<div class="panel prose">
<h2>Who runs it</h2>
<p>ProChuno is run by Syed, a software engineer based in Lahore. It is an independent project: it isn’t owned by an installer, a panel or inverter brand, or a government body.</p>
<h2>Why it exists</h2>
<p>Rooftop systems that connect to the grid must be installed by an AEDB-certified installer. PPIB publishes the certified installers as long PDF lists that are hard to search on a phone, and a certificate’s validity date can pass without a buyer noticing.</p>
<p>ProChuno turns those lists into a directory you can search by city. Every listing shows its certificate number, category, the validity date printed on the list, and which list and page it came from, so you can check it yourself before you sign.</p>
<h2>How it stays independent</h2>
<ul>
<li>No installer pays to be listed or for its position. Listings are ordered by certificate status, then by whether the company’s own website was checked for its services, then by name.</li>
<li>If paid options are added in future, they will be clearly labelled, and certificate details will stay exactly as printed on the PPIB list.</li>
<li>ProChuno doesn’t certify installers, rate their workmanship or endorse anyone. Reviews appear only after they are checked.</li>
<li>Guides and price pages link to their sources, with dates, so you can read the original.</li>
</ul>
<p>The full process is on <a href="methodology.html">How this directory works</a>.</p>
<h2>Contact and corrections</h2>
<p>Spotted a mistake, renewed a certificate, or want a listing corrected? Email <a href="mailto:info@prochuno.com">info@prochuno.com</a> or call or WhatsApp <a href="{PHONE_TEL}">{PHONE_DISP}</a> with the company name and the correct detail.</p>
</div>"""
simple_page('about.html','About ProChuno | Who runs this solar installer directory',
  'Who runs ProChuno, why it lists PPIB/AEDB-certified solar installers in Pakistan, and how it stays independent of installers and brands.',
  ABOUT_BODY,
  [{"@context":"https://schema.org","@type":"AboutPage","name":"About ProChuno","url":SITE+"about.html",
    "about":{"@id":SITE+"#organization"},
    "mainEntity":{"@type":"Organization","@id":SITE+"#organization","name":"ProChuno","url":SITE,
                  "founder":{"@type":"Person","name":"Syed","jobTitle":"Software engineer","homeLocation":{"@type":"Place","name":"Lahore, Pakistan"}}}}])
CALC_JS = open('src/calc.js').read()
CALC_CITIES = json.dumps({c: {"n": cities[c], "v": cur_c.get(c, 0), "u": city_href('', c)} for c in sorted(cities, key=lambda c: (-cities[c], c))}, ensure_ascii=False)
CALC_BODY = """<p class="crumb"><a href="/">Home</a> / Solar size calculator</p>
<header class="phead"><h1>How big a solar system do I need?</h1><p class="note">A rough size from your electricity bill. It is an estimate, not a design or a quote: an installer confirms it with a site survey.</p></header>
<section class="panel calc" aria-labelledby="calc-h"><h2 id="calc-h">Your numbers</h2>
<form id="calc" novalidate>
<div class="row">
<div class="field"><label for="c-city">Your city</label><select id="c-city"></select></div>
<div class="field"><label for="c-units">Units used per month (kWh)</label><input id="c-units" type="number" inputmode="numeric" min="50" max="20000" step="1" placeholder="e.g. 1000" autocomplete="off"></div>
</div>
<p class="hint">Find “Units consumed” on your electricity bill. Use the average of your last 6 to 12 bills; summer months are higher because of air conditioners.</p>
<div class="field"><label for="c-type">What do you want?</label><select id="c-type"><option value="grid">Grid-tied system with net metering</option><option value="hybrid">Hybrid system with battery backup</option></select></div>
<div class="actions"><button class="btn" type="submit">Estimate size</button></div>
<p class="err" id="c-err" role="alert" hidden>Enter your monthly units as a number between 50 and 20,000.</p>
</form>
<div class="result" id="c-out" aria-live="polite" hidden>
<p class="bigkw" id="c-kw"></p>
<p id="c-why"></p>
<p id="c-hyb" hidden>A hybrid system also needs a battery and inverter sized to the appliances you want to run during outages. This estimate covers the panels only, so tell each installer which appliances those are.</p>
<p id="c-roof"></p>
<p id="c-inst"></p>
<div class="actions"><a class="btn" id="c-list" href="/#installers">See valid installers</a><a class="btn ghost" href="tools/solar-payback-calculator.html">Will it pay back?</a><button type="button" class="btn wa" id="c-wa">__WAICON__Send to ProChuno on WhatsApp</button></div>
<p class="hint">Net-metering and net-billing terms change. Ask the installer and your electricity distribution company what applies to you today, and read <a href="guides/net-metering-pakistan.html">how net billing affects system size</a>.</p>
</div></section>
<section class="panel" aria-labelledby="chk-h"><h2 id="chk-h">Before you sign with an installer</h2>
<ul class="checks">
<li>Check the certificate and validity date on the installer’s ProChuno profile, then confirm it with the company or PPIB.</li>
<li>Get at least three written quotes for the same size and the same backup, so you can compare them.</li>
<li>Ask for the panel and inverter brand and model, and the warranty on each, in writing.</li>
<li>Ask who applies for net metering with your distribution company, and what terms apply today.</li>
<li>Ask for a site survey before you pay, and don’t pay the full amount in advance.</li>
</ul>
<p class="hint">Next: check <a href="guides/solar-system-prices-pakistan.html">current solar panel and battery prices</a>, <a href="tools/solar-quote-comparison.html">compare written quotes side by side</a> or read the <a href="guides/choose-solar-installer.html">guide to choosing a solar installer</a>.</p>
</section>
<script>
__CALC_JS__
(function(){
  const C=__CITIES__, WA='__WA__', $=id=>document.getElementById(id);
  const city=$('c-city'), units=$('c-units'), type=$('c-type'), out=$('c-out'), err=$('c-err');
  Object.keys(C).forEach(c=>city.add(new Option(c,c)));
  try{const sv=localStorage.getItem('city'); if(sv&&C[sv]) city.value=sv; else city.value='Lahore';}catch(e){city.value='Lahore'}
  const ev=(n,p)=>{try{window.gtag&&gtag('event',n,p)}catch(e){}};
  let last=null;
  $('calc').addEventListener('submit',e=>{
    e.preventDefault();
    const u=Number(units.value), r=solarSize(u);
    err.hidden=!!r; out.hidden=!r; if(!r){last=null; return;}
    const c=city.value, d=C[c], hyb=type.value==='hybrid', kw=r.lo===r.hi?`${r.lo}`:`${r.lo}–${r.hi}`;
    last={c,u,kw,hyb};
    $('c-kw').textContent=`Roughly ${kw} kW of solar panels`;
    $('c-why').textContent=`This offsets about ${u.toLocaleString('en')} units a month, assuming 1 kW of panels makes about 120 to 135 units a month. Your roof direction, tilt, dust and shading change that.`;
    $('c-hyb').hidden=!hyb;
    $('c-roof').textContent=`That needs roughly ${r.roofLo.toLocaleString('en')} to ${r.roofHi.toLocaleString('en')} sq ft of shade-free roof (about 80 to 100 sq ft per kW).`;
    $('c-inst').textContent=`${c} has ${d.n} installers on the PPIB lists, ${d.v} with a validity date still ahead. “Valid” means the validity date on the list has not passed; always confirm the certificate.`;
    const a=$('c-list'); a.href=d.u+'#installers'; a.textContent=`See installers in ${c}`;
    ev('calc_complete',{city:c,kw_band:r.hi<5?'under-5':r.hi<=10?'5-10':r.hi<=20?'10-20':'over-20',backup:hyb?'hybrid':'grid'});
    out.scrollIntoView({block:'nearest'});
  });
  $('c-wa').addEventListener('click',()=>{
    if(!last) return;
    const m=`Assalam o Alaikum, I used the ProChuno size calculator. City: ${last.c}. Monthly units: ${last.u}. Estimated size: ${last.kw} kW (${last.hyb?'hybrid with battery backup':'grid-tied with net metering'}). I would like quotes from valid installers.`;
    ev('calc_whatsapp_click',{city:last.c});
    window.open('https://wa.me/'+WA+'?text='+encodeURIComponent(m),'_blank','noopener');
  });
})();
</script>"""
CALC_BODY = CALC_BODY.replace('__CALC_JS__', CALC_JS).replace('__CITIES__', CALC_CITIES).replace('__WA__', WA_NUM).replace('__WAICON__', WAICON)
simple_page('solar-calculator.html', 'Solar system size calculator for Pakistan | ProChuno',
  'Enter your monthly electricity units to get a rough solar system size in kW, see the valid installers in your city, and check what to ask before you sign. An estimate only.',
  CALC_BODY,
  [{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"ProChuno","item":SITE},{"@type":"ListItem","position":2,"name":"Solar size calculator","item":SITE+"solar-calculator.html"}]}])
# Public docs for the MCP endpoint in worker.js (the Claude directory needs a public docs page).
# Tool names and behaviour must match TOOLS in worker.js; src/mcp.check.mjs checks the endpoint itself.
CONNECTOR_BODY = f"""<p class="crumb"><a href="/">Home</a> / Use ProChuno in Claude</p>
<header class="phead"><h1>Use ProChuno in Claude</h1><p class="note">Ask Claude about certified solar installers in Pakistan and get answers from the same PPIB lists this site shows.</p></header>
<div class="panel prose">
<h2>Connect</h2>
<p>In Claude, open Settings, then Connectors, choose <em>Add custom connector</em> and paste this URL:</p>
<p><code>https://prochuno.com/mcp</code></p>
<p>No account or sign-in is needed. The connector is read-only: it cannot change anything, send messages or contact installers for you.</p>
<h2>What it can do</h2>
<p><strong>search_installers</strong> finds installers on the PPIB/AEDB certified lists by city, company name or certificate number, optionally by category (C-1, C-2, C-3). Each result has the certificate number, category, validity date, Valid or Lapsed status, phone numbers and a link to the installer’s ProChuno profile. Lapsed certificates are left out unless you ask for them.</p>
<p><strong>estimate_solar_size</strong> gives a rough system size in kW and the clear roof area needed, from the electricity units (kWh) on your monthly bill. It uses the same formula as the <a href="solar-calculator.html">solar size calculator</a> and gives no prices.</p>
<h2>Example questions</h2>
<ul>
<li>Which certified solar installers in Lahore have a valid certificate?</li>
<li>Is certificate CR/25/173/C-2 still valid?</li>
<li>My bill shows 600 units a month. What size system do I need, and who can install it in Multan?</li>
</ul>
<h2>What it won’t do</h2>
<p>ProChuno does not rate, rank or recommend installers, and the connector returns no ratings or prices. Being listed is not an endorsement: always confirm certification with the company or PPIB and compare at least three written quotes. See <a href="methodology.html">how this directory works</a>.</p>
<h2>Privacy and support</h2>
<p>Questions sent to the connector are answered from the public directory data. ProChuno does not store them. See the <a href="privacy.html">privacy page</a>. For problems or corrections, email <a href="mailto:info@prochuno.com">info@prochuno.com</a>.</p>
</div>"""
simple_page('claude-connector.html', 'Use ProChuno in Claude | Solar installer connector',
  'Connect ProChuno to Claude to search PPIB/AEDB certified solar installers in Pakistan and estimate system size. Free, read-only, no sign-in.',
  CONNECTOR_BODY,
  [{"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"ProChuno","item":SITE},{"@type":"ListItem","position":2,"name":"Use ProChuno in Claude","item":SITE+"claude-connector.html"}]}])
# Winter solar pages (dedicated calculator plus the two guides). Static tables,
# forms and FAQs; JS only enhances the calculations.
for _wp in winter.build_pages(WINTER_PAGE_CTX):
    simple_page(_wp['fname'], _wp['title'], _wp['desc'], _wp['inner'], _wp['ld'])
# Free solar tools and durable guide. The worksheet is browser-only; the guide
# is evergreen and links only to references already used by the directory.
for _sp in solar_tools.build_pages({'site': SITE}):
    simple_page(_sp['fname'], _sp['title'], _sp['desc'], _sp['inner'], _sp['ld'], extra=_sp.get('extra', ''))
# Prices guide: figures only from dated, linked reports in src/prices.json;
# stale rows drop out automatically (see src/prices.py).
_pp = prices.build_page({'site': SITE, 'today': TODAY})
simple_page(_pp['fname'], _pp['title'], _pp['desc'], _pp['inner'], _pp['ld'], extra=solar_tools.SOLAR_CSS)
_nm = net_metering.build_page({'site': SITE, 'today': TODAY})
simple_page(_nm['fname'], _nm['title'], _nm['desc'], _nm['inner'], _nm['ld'], extra=solar_tools.SOLAR_CSS)
# Quote desk (Netlify Forms, no backend) and the browser-only payback
# calculator. Neither page carries rupee figures of its own: the buy-back
# rate is a dated, linked report and the rest is entered by the visitor.
for _pd in quote_desk.build_pages({'site': SITE, 'today': TODAY, 'cities': [c for c, _ in cities.most_common()]}):
    simple_page(_pd['fname'], _pd['title'], _pd['desc'], _pd['inner'], _pd['ld'],
                robots=_pd.get('robots', 'index, follow'), extra=_pd.get('extra', ''))
_pb = payback.build_page({'site': SITE, 'today': TODAY})
simple_page(_pb['fname'], _pb['title'], _pb['desc'], _pb['inner'], _pb['ld'], extra=_pb['extra'])
_cc = cert_check.build_page({'site': SITE, 'recs': recs, 'today': TODAY, 'data_date': DATA_DATE, 'fdate': fdate, 'catlong': CATLONG})
simple_page(_cc['fname'], _cc['title'], _cc['desc'], _cc['inner'], _cc['ld'], extra=_cc['extra'])
# Registry statistics: every figure computed from recs with the site's own Valid/Lapsed rule.
_st = installer_stats.build_page({'site': SITE, 'recs': recs, 'today': TODAY, 'data_date': DATA_DATE, 'fdate': fdate,
    'latest_list': LATEST_LIST, 'ppib_folder': PPIB_FOLDER,
    'city_url': lambda c: f'{cslug(c)}.html' if c in page_cities else f'installers/index.html#{city_anchor(c)}'})
simple_page(_st['fname'], _st['title'], _st['desc'], _st['inner'], _st['ld'], extra=solar_tools.SOLAR_CSS)
# DHA Lahore's own approved list (src/dha-lahore.json) next to each company's PPIB record.
_dha = dha_lahore.build_page({'site': SITE, 'recs': recs, 'today': TODAY, 'fdate': fdate, 'ppib_folder': PPIB_FOLDER})
simple_page(_dha['fname'], _dha['title'], _dha['desc'], _dha['inner'], _dha['ld'], extra=solar_tools.SOLAR_CSS)
simple_page('404.html','Page not found | ProChuno','This page doesn’t exist.',
  '<header class="phead"><h1>Page not found</h1><p class="note">The page may have moved. Search all installers from the home page, or pick a city.</p><p><a class="btn" href="/">Go to the home page</a></p></header>', robots='noindex')
thanks_body = f'<div class="wrap">{nav("")}<main><header class="phead"><h1>Thank you for your review</h1><p class="note">We check every review before it appears on the company’s page, usually within a few days.</p><p><a class="btn" href="/">Back to ProChuno</a></p></header></main>{footer("")}</div>'
open(f'{OUT}/thanks.html', 'w').write(standalone(head('Thank you | ProChuno', 'Thanks for your review.', SITE+'thanks.html', []).replace('index, follow', 'noindex'), thanks_body))
# IndexNow key file and deployed-commit marker (read by src/indexnow.py after deploy).
open(f'{OUT}/{indexnow.KEY}.txt', 'w').write(indexnow.KEY)
# Response headers for Cloudflare (and Netlify, which also reads _headers); same rules as netlify.toml.
open(f'{OUT}/_headers', 'w').write('/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: DENY\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n/assets/*\n  Cache-Control: public, max-age=604800\n')
# Data for the MCP endpoint (worker.js, /mcp): the same PPIB fields the pages show, nothing else.
# Valid/Lapsed is not stored here; the Worker computes it from `valid` on each request.
open(f'{OUT}/mcp-data.json', 'w').write(json.dumps({
    'generated': DATA_DATE.isoformat(),
    'city_pages': {c: SITE + cslug(c) + '.html' for c in page_cities},
    'installers': [{'name': r['name'], 'slug': r['slug'], 'city': r['city'], 'province': r['province'], 'cat': r['cat'],
                    'cert': r['cert'], 'valid': r['valid'], 'area': r['area'], 'nums': r['nums'], 'web': r['web'],
                    'svc': [LBL.get(s, s) for s in r['svc']], 'latest': on_latest_list(r)} for r in recs],
}, ensure_ascii=False, separators=(',', ':')))
open(f'{OUT}/version.txt', 'w').write((os.environ.get('COMMIT_REF') or os.environ.get('WORKERS_CI_COMMIT_SHA') or 'local') + '\n')
open(f'{OUT}/robots.txt', 'w').write('User-agent: *\nAllow: /\nDisallow: /thanks.html\nDisallow: /thanks-quote.html\n\n# AI and answer engines are welcome to read and cite this directory\nUser-agent: GPTBot\nAllow: /\nUser-agent: OAI-SearchBot\nAllow: /\nUser-agent: ChatGPT-User\nAllow: /\nUser-agent: ClaudeBot\nAllow: /\nUser-agent: Claude-SearchBot\nAllow: /\nUser-agent: PerplexityBot\nAllow: /\nUser-agent: Google-Extended\nAllow: /\nUser-agent: Bingbot\nAllow: /\n\nSitemap: https://prochuno.com/sitemap.xml\n')
top = '\n'.join(f'- [Solar installers in {c}]({SITE}{cslug(c)}.html): {cities[c]} listings' for c in page_cities)
open(f'{OUT}/llms.txt', 'w').write(f'''# ProChuno

> ProChuno is an independent directory of solar installers in Pakistan certified under the AEDB (Certification) Regulations, 2021. It lists {N} installers in {len(cities)} cities, built from the PPIB certified installer lists (categories C-1, C-2 and C-3). Each listing shows the certificate number, the validity date printed on the list, the coverage area, the registered address, phone and WhatsApp, and the exact source list and page.

Key facts:
- C-1 installers may install systems of any size, C-2 up to 500 kW, C-3 up to 250 kW.
- "Valid" means the validity date on the PPIB list is on or after {fdate(TODAY.isoformat())}; "Lapsed" means it has passed. {NCUR} listings are valid.
- Service tags come only from each company's own website. ProChuno does not rate installers itself.
- Registry data imported {fdate(DATA_DATE.isoformat())}; site rebuilt {fdate(TODAY.isoformat())}. Contact: info@prochuno.com, phone and WhatsApp +92 325 4967648

## Main pages
- [Home: search and compare all installers]({SITE})
- [All certified solar installers by city: plain HTML index of all {N} records across {len(cities)} cities]({SITE}installers/index.html)
- [How this directory works: methodology and sources]({SITE}methodology.html)
- [About ProChuno: who runs it and how it stays independent]({SITE}about.html)
- [Solar system size calculator: rough kW from monthly electricity units]({SITE}solar-calculator.html)
- [Use ProChuno in Claude: read-only MCP connector at https://prochuno.com/mcp, no sign-in]({SITE}claude-connector.html)
- [Solar quote comparison worksheet: browser-only side-by-side comparison]({SITE}tools/solar-quote-comparison.html)
- [Choosing a solar installer in Pakistan: quote, warranty, certificate and payment checklist]({SITE}guides/choose-solar-installer.html)
- [Solar prices in Pakistan: dated per-watt panel and per-kWh battery ranges from linked reports]({SITE}{prices.FNAME})
- [Net metering and net billing in Pakistan: NEPRA Prosumer Regulations 2026 and how to apply]({SITE}{net_metering.FNAME})
- [Solar quotes from certified installers: one request, up to three listed installers]({SITE}{quote_desk.FNAME})
- [Solar payback calculator: net billing compared with net metering, browser-only arithmetic]({SITE}{payback.FNAME})
- [Installer certificate check: search PPIB/AEDB certificate records by company name or certificate number, and how to verify on PPIB's lists]({SITE}{cert_check.FNAME})
- [Certified solar installers in Pakistan, in numbers: counts by status, category, province and city from the PPIB lists]({SITE}{installer_stats.FNAME})
- [DHA Lahore approved solar companies: DHA's own list with each company's PPIB certificate category and validity date]({SITE}{dha_lahore.FNAME})

## Winter solar
- [Winter solar calculator: modeled generation, heating, battery and hot-water payback]({SITE}winter-solar-calculator.html)
- [Solar water heaters in Pakistan: ETC sizing and limits]({SITE}solar-water-heaters-pakistan.html)
- [Solar panel cleaning in Pakistan: dust, soiling and washing]({SITE}solar-panel-cleaning-pakistan.html)

## Cities
{top}

## Installer profiles
Each installer has a profile at {SITE}installers/<company-name>.html, listed in {SITE}sitemap.xml
''')
WINTER_URLS = ['winter-solar-calculator.html', 'solar-water-heaters-pakistan.html', 'solar-panel-cleaning-pakistan.html']
SOLAR_URLS = ['tools/solar-quote-comparison.html', 'guides/choose-solar-installer.html', prices.FNAME, net_metering.FNAME, quote_desk.FNAME, payback.FNAME, cert_check.FNAME, installer_stats.FNAME, dha_lahore.FNAME]
urls = [SITE, SITE+'installers/index.html', SITE+'methodology.html', SITE+'about.html', SITE+'privacy.html', SITE+'solar-calculator.html', SITE+'claude-connector.html'] + [SITE+u for u in SOLAR_URLS] + [SITE+u for u in WINTER_URLS] + [f'{SITE}{cslug(c)}.html' for c in page_cities] + [f"{SITE}installers/{r['slug']}.html" for r in recs]
open(f'{OUT}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
print('records', N, 'current', NCUR, 'cities', len(cities), 'city pages', len(page_cities), 'urls', len(urls))
