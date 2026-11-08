"""Certificate check: tools/installer-certificate-check.html.

Answers "is this installer certified?" in two parts: a static guide to checking
a certificate yourself against PPIB's own lists, and a lookup over the records
already in src/data.json. The lookup is a registry record search as of the
last import, not real-time verification, and the page says so. It runs in the
browser over data embedded at build time; nothing is fetched or stored.

Call build_page(ctx) from build.py; ctx carries 'site', 'recs', 'today',
'data_date', 'fdate' and 'catlong'.
"""

import html
import json

FNAME = "tools/installer-certificate-check.html"
PPIB_PAGE = "https://www.ppib.gov.pk/?p=8139"
PPIB_FOLDER = "https://drive.google.com/drive/folders/14HJp92Ea7l4-GvaU9H7zsYyOotyq53ZO"
AEDB_REGS = "https://www.ppib.gov.pk/Netmetering/AEDB_Certification_Regulations_2021.pdf"

CSS = """<style>
.cc-search{display:grid;gap:8px;max-width:640px}
.cc-search input{box-sizing:border-box;width:100%;min-height:48px;font:inherit;padding:10px 12px;border:1px solid var(--line-strong);border-radius:var(--radius-card,10px);background:var(--surface);color:var(--ink)}
.cc-res{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:8px}
.cc-res li{padding:10px 12px;border:1px solid var(--line);border-radius:var(--radius-card,10px)}
.cc-res .st{font-weight:700}
.cc-res .ok{color:var(--ok,#1a7f37)}
.cc-res .lapsed{color:var(--bad,#b42318)}
.cc-res small{display:block;color:var(--muted)}
</style>"""

JS = r"""(function(){
var D=JSON.parse(document.getElementById('cc-data').textContent);
var q=document.getElementById('cc-q'),out=document.getElementById('cc-out'),msg=document.getElementById('cc-msg');
function norm(s){return String(s).toLowerCase().replace(/[^a-z0-9]/g,'');}
var idx=D.map(function(r){return norm(r[0])+'|'+norm(r[1]);});
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function run(){
  var t=norm(q.value);out.innerHTML='';
  if(t.length<3){msg.textContent='Type at least 3 letters of the company name, or part of the certificate number.';return;}
  var hits=[];for(var i=0;i<D.length&&hits.length<20;i++)if(idx[i].indexOf(t)>-1)hits.push(D[i]);
  msg.textContent=hits.length?(hits.length===20?'First 20 matches. Type more to narrow it down.':hits.length+(hits.length===1?' match.':' matches.')):'No record matches. That does not prove the company is uncertified: check PPIB’s own lists (below) and ask the company for its certificate.';
  out.innerHTML=hits.map(function(r){
    var ok=r[6]==='current';
    return '<li><a href="../installers/'+esc(r[5])+'.html"><strong>'+esc(r[0])+'</strong></a> <span class="st '+(ok?'ok':'lapsed')+'">'+(ok?'Valid to ':'Validity lapsed ')+esc(r[3])+'</span><small>'+esc(r[1])+' &middot; '+esc(r[2])+' &middot; '+esc(r[4])+'</small></li>';
  }).join('');
}
q.addEventListener('input',run);
})();"""


def build_page(ctx):
    site, recs, fdate = ctx["site"], ctx["recs"], ctx["fdate"]
    E = lambda s: html.escape(str(s), quote=True)
    canonical = site + FNAME
    data_date = fdate(ctx["data_date"].isoformat())
    today = fdate(ctx["today"].isoformat())
    rows = [[r["name"], r["cert"], r["cat"], fdate(r["valid"]) if r["valid"] else "not printed", r["city"], r["slug"], r["status"]]
            for r in sorted(recs, key=lambda r: r["name"].lower())]
    # "</" inside JSON would end the script element early.
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    ncur = sum(1 for r in recs if r["status"] == "current")
    cats = "".join(f"<li><strong>{c}</strong>: {E(t)}</li>" for c, t in ctx["catlong"].items())
    title = "Check a solar installer's PPIB/AEDB certificate | ProChuno"
    desc = (f"Is your solar installer certified? Search {len(recs)} PPIB/AEDB certificate records by company name "
            "or certificate number, and learn how to check a certificate yourself before you sign.")

    inner = f"""<p class="crumb"><a href="../index.html">Home</a> / Certificate check</p>
<header class="phead">
<h1>Is my solar installer certified? Check a PPIB/AEDB certificate</h1>
<p class="note">Search the certificate records on ProChuno, then confirm them yourself against PPIB's own lists. Takes two minutes and is worth doing before you pay a deposit.</p>
</header>
<div class="guide">
<section class="panel" aria-labelledby="cc-look-h">
<h2 id="cc-look-h">Search the records</h2>
<p class="hint">{len(recs)} records from the PPIB C-1, C-2 and C-3 lists imported on {data_date}; {ncur} have a printed validity date on or after {today}. This is a registry record lookup, not real-time verification: a certificate renewed after the last import shows here as lapsed until the next import.</p>
<div class="cc-search">
<label for="cc-q"><strong>Company name or certificate number</strong></label>
<input id="cc-q" type="search" autocomplete="off" placeholder="e.g. Hadron or CR/24/297">
</div>
<noscript><p class="hint"><strong>The search needs JavaScript.</strong> Without it, find the company on the <a href="../index.html#installers">home page directory</a> or its city page; every profile shows its certificate number, category, printed validity date and source list.</p></noscript>
<p class="hint" id="cc-msg" role="status" aria-live="polite"></p>
<ul class="cc-res" id="cc-out"></ul>
</section>

<section class="guide-answer" aria-labelledby="cc-answer-h">
<h2 id="cc-answer-h">The short answer</h2>
<p><strong>Ask the installer for its certificate number, then find that number on PPIB's published list of certified installers.</strong> Check three things on the list: the company name matches the name on your quote, the category covers your system size, and the printed validity date covers the date of your installation. If any of the three doesn't match, ask the company to explain in writing before you sign.</p>
</section>

<section class="panel prose" aria-labelledby="cc-how-h">
<h2 id="cc-how-h">How to check a certificate yourself</h2>
<ol>
<li><strong>Ask for the certificate number in writing.</strong> It looks like <code>CR/24/297/C-3</code>: the last part is the category. A company that can't or won't give it is a warning sign.</li>
<li><strong>Find it on PPIB's list.</strong> PPIB publishes the certified installers on its <a href="{PPIB_PAGE}" target="_blank" rel="noopener">net metering page</a>, as PDF lists in a <a href="{PPIB_FOLDER}" target="_blank" rel="noopener">shared folder</a>, one list per category. Search the PDF for the certificate number or the company name.</li>
<li><strong>Match the company, not just the brand.</strong> The certificate belongs to the company named on the list. If your quote or invoice is from a different name, ask how the two are related; a dealer can't borrow another company's certificate.</li>
<li><strong>Check the category against your system size.</strong> The category limits the system size the company is certified for:<ul>{cats}</ul></li>
<li><strong>Check the validity date.</strong> The list prints a validity date for each certificate. If it has passed, or will pass before your installation and paperwork are done, ask for proof of renewal. PPIB's lists update from time to time, so a renewal can appear on a newer list.</li>
<li><strong>Keep a copy.</strong> Save the certificate number and the list date with your quote. Your distribution company's application asks who installed the system.</li>
</ol>
</section>

<section class="panel prose" aria-labelledby="cc-why-h">
<h2 id="cc-why-h">Why it matters</h2>
<p>Rooftop systems that connect to the grid must be installed by an installer certified under the <a href="{AEDB_REGS}" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a>, and PPIB publishes the certified installers. A certificate is a registration, not a guarantee of good workmanship, so also compare written quotes and warranties: see <a href="../guides/choose-solar-installer.html">how to choose a solar installer</a> and the <a href="solar-quote-comparison.html">quote comparison worksheet</a>.</p>
</section>

<section class="panel" aria-labelledby="cc-faq-h">
<h2 id="cc-faq-h">Common questions</h2>
<details class="faq"><summary>The company says it's certified but I can't find it. What now?</summary><p>Ask for the certificate number and the date of the list it appears on, then search that list on PPIB's page. Names are often printed in full, for example with "(Private) Limited" or "(SMC-Pvt) Ltd", so search a short, distinctive part of the name or the certificate number.</p></details>
<details class="faq"><summary>ProChuno shows the certificate as lapsed. Is the company uncertified?</summary><p>Not necessarily. "Lapsed" means the validity date printed on the list ProChuno imported has passed. The company may have renewed since then. Ask it for the renewed certificate and check it on PPIB's latest list.</p></details>
<details class="faq"><summary>Does ProChuno verify or rate installers?</summary><p>No. ProChuno copies the certificate details from PPIB's lists and shows where each record came from. It doesn't certify installers, rate their work or endorse anyone. See <a href="../methodology.html">how this directory works</a>.</p></details>
</section>

<section class="guide-sources" aria-labelledby="cc-src-h">
<h2 id="cc-src-h">Sources</h2>
<ul class="srclist">
<li><a href="{PPIB_PAGE}" target="_blank" rel="noopener">PPIB net metering page</a> and its <a href="{PPIB_FOLDER}" target="_blank" rel="noopener">certified installer lists</a>.</li>
<li><a href="{AEDB_REGS}" target="_blank" rel="noopener">AEDB (Certification) Regulations, 2021</a>.</li>
<li>ProChuno records imported {data_date} from the PPIB C-1, C-2 and C-3 lists; each profile names its source list and page.</li>
</ul>
</section>
</div>
<script type="application/json" id="cc-data">{data}</script>
<script>
{JS}
</script>"""

    ld = [{
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": title, "description": desc,
             "inLanguage": "en-PK", "isPartOf": {"@id": site + "#website"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": site},
                {"@type": "ListItem", "position": 2, "name": "Certificate check", "item": canonical}]},
        ],
    }]
    return {"fname": FNAME, "title": title, "desc": desc, "inner": inner, "ld": ld, "extra": CSS}
