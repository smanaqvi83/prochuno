"""Net metering / net billing guide: guides/net-metering-pakistan.html.

Explains how rooftop solar export works in Pakistan since the NEPRA (Prosumer)
Regulations, 2026, and how to apply. Nobody owns monthly upkeep (plan D5), so
the page carries no current buy-back or tariff figures as facts of its own:
rupee figures appear only inside the dated, linked news timeline. REVIEWED is
the date the rules were last checked; past STALE_DAYS the page shows a warning.

Call build_page(ctx) from build.py; ctx carries 'site' and 'today'.
"""

import datetime

REVIEWED = datetime.date(2026, 10, 19)
STALE_DAYS = 90
FNAME = "guides/net-metering-pakistan.html"

NEPRA_LEGAL = "https://nepra.org.pk/Legal.php"
NEPRA_AMEND = "https://www.nepra.org.pk/Admission%20Notices/2026/02%20Feb/Notification_Amendment_Prosumer%20Regs-Final.pdf"
LESCO = "https://www.lesco.gov.pk/NetMetering/NetMetering.asp"
KE = "https://ke.com.pk/customer-services/net-metering"

# (date, what happened in our words, publication, url). Dates are publication dates.
TIMELINE = [
    ("2026-02-10", "NEPRA notified the Prosumer Regulations, 2026, replacing the 2015 net-metering rules. New prosumers move to net billing on five-year agreements; exported units are bought at the national average energy purchase price (reported as about Rs 10–11 per unit, against about Rs 26 under old contracts), while imported units are billed at the normal tariff. New systems are capped at the sanctioned load, and DISCOs stop accepting applications once a transformer reaches 80% of its capacity.",
     "Dawn", "https://www.dawn.com/news/1972203"),
    ("2026-02-17", "After public criticism, NEPRA published a draft amendment so that consumers with a valid net-metering agreement keep the old rate and billing mechanism until that agreement expires, deemed effective from 9 February 2026.",
     "Business Recorder", "https://www.brecorder.com/news/40407655/nepra-grants-protection-to-existing-prosumers"),
    ("2026-04-23", "NEPRA introduced a processing fee of Rs 1,000 per kW for new applications and required its concurrence for systems of every size.",
     "Profit", "https://profit.pakistantoday.com.pk/2026/04/23/nepra-ends-free-solar-setup-imposes-rs1000-kw-fee-for-all-consumers-in-major-policy-shift"),
    ("2026-08-06", "NEPRA amended the rules so that systems up to 25 kW no longer need its prior approval; the local distribution company (DISCO) approves them.",
     "Minute Mirror", "https://minutemirror.com.pk/25kw-solar-users-exempt-from-nepra-approval-606910/"),
]


def _fdate(d):
    return f"{d.day} {d.strftime('%b %Y')}"


def build_page(ctx):
    site, today = ctx["site"], ctx["today"]
    canonical = site + FNAME
    title = "Net metering and net billing in Pakistan (2026 guide) | ProChuno"
    description = ("How rooftop solar net billing works in Pakistan under NEPRA's Prosumer Regulations 2026, "
                   "how it differs from net metering, what it means for system size, and how to apply through your DISCO.")
    stale = ""
    if (today - REVIEWED).days > STALE_DAYS:
        stale = (f'<p class="worksheet-caveat" role="note"><strong>Check before you rely on this.</strong> '
                 f'These rules were last checked on {_fdate(REVIEWED)}, more than {STALE_DAYS} days ago, and they change often. '
                 f'Confirm the current terms with your electricity distribution company.</p>')
    timeline = "".join(
        f'<li><time datetime="{d}">{_fdate(datetime.date.fromisoformat(d))}</time> &middot; {text} '
        f'<a href="{url}" target="_blank" rel="noopener">{pub}</a></li>'
        for d, text, pub, url in TIMELINE)
    last_d, last_text, last_pub, last_url = TIMELINE[-1]
    latest = (f'<p class="note"><strong>Latest change we have recorded</strong> '
              f'(<time datetime="{last_d}">{_fdate(datetime.date.fromisoformat(last_d))}</time>): {last_text} '
              f'<a href="{last_url}" target="_blank" rel="noopener">{last_pub}</a>. '
              f'<a href="#n-time-h">See all 2026 changes</a>.</p>')
    inner = f"""<p class="crumb"><a href="/">Home</a> / Net metering and net billing</p>
<header class="phead">
<h1>Net metering and net billing in Pakistan</h1>
<p class="note">How selling rooftop solar power to the grid works since NEPRA&rsquo;s 2026 rules, what it means for the size of your system, and how to apply. Rules last checked <time datetime="{REVIEWED.isoformat()}">{_fdate(REVIEWED)}</time>.</p>
{latest}
</header>
<div class="guide">
<section class="guide-answer" aria-labelledby="n-answer-h">
<h2 id="n-answer-h">The short answer</h2>
{stale}
<p>Since 9 February 2026, new rooftop solar connections fall under the NEPRA (Prosumer) Regulations, 2026, which use <strong>net billing</strong> instead of unit-for-unit <strong>net metering</strong>. Units you export are bought at a buy-back rate that is much lower than the price you pay for units you import. So a new system pays for itself mainly through the power you use yourself during the day, not through exports.</p>
<p>If you already have a net-metering agreement, NEPRA proposed in February 2026 that you keep your old terms until the agreement expires. Check the expiry date on your agreement and confirm your terms with your electricity distribution company (DISCO).</p>
<p class="worksheet-caveat" role="note">This page explains the rules in plain words; it is not legal advice. Rates, fees and procedures change by notification, so your DISCO and NEPRA&rsquo;s published regulations are the final word.</p>
</section>

<section aria-labelledby="n-diff-h">
<h2 id="n-diff-h">Net metering vs net billing</h2>
<div class="table-scroll" role="region" aria-label="Net metering compared with net billing" tabindex="0">
<table class="guide-table">
<caption>How the two schemes treat your solar units</caption>
<thead><tr><th scope="col"></th><th scope="col">Net metering (2015 rules)</th><th scope="col">Net billing (2026 rules)</th></tr></thead>
<tbody>
<tr><th scope="row">Exported units</th><td>Set off one-for-one against imported units</td><td>Bought by the DISCO at a regulated buy-back rate</td></tr>
<tr><th scope="row">Imported units</th><td>Net units billed at your tariff</td><td>All imported units billed at your normal tariff</td></tr>
<tr><th scope="row">Who is on it</th><td>Agreements made before 9 Feb 2026, until they expire</td><td>New connections from 9 Feb 2026, and renewals</td></tr>
<tr><th scope="row">Agreement term</th><td>Seven years</td><td>Five years, renewable</td></tr>
<tr><th scope="row">Best way to benefit</th><td>Export as much as possible</td><td>Use as much of your own solar power as possible</td></tr>
</tbody>
</table>
</div>
</section>

<section aria-labelledby="n-size-h">
<h2 id="n-size-h">What net billing means for your system size</h2>
<p>Under net metering, a bigger system that covered your whole monthly bill made sense, because every exported unit cancelled an imported one. Under net billing, surplus exports earn much less than imported units cost, so oversizing pays back slowly.</p>
<ul class="checks">
<li><strong>Size for daytime use.</strong> Look at what runs while the sun is up (air conditioners, pumps, office or shop load) and size the system for that.</li>
<li><strong>Shift load into the day.</strong> Run washing machines, water pumps and ironing in daylight hours.</li>
<li><strong>Consider a battery carefully.</strong> A battery stores daytime surplus for the evening instead of exporting it cheaply, but it adds a large cost. Compare quotes with and without one.</li>
<li><strong>Know your limits.</strong> New systems are capped at your sanctioned load, and a DISCO can refuse new applications on a transformer that already carries a lot of solar.</li>
</ul>
<p>The <a href="../solar-calculator.html">solar size calculator</a> sizes a system to offset your monthly units. Under net billing, treat that as an upper limit and ask installers for a design matched to your daytime use. To see what that does to a payback in rupees, use the <a href="../tools/solar-payback-calculator.html">solar payback calculator</a>.</p>
</section>

<section aria-labelledby="n-apply-h">
<h2 id="n-apply-h">How to apply</h2>
<p>Your installer usually prepares and submits the application for you. The steps below are the usual sequence; your DISCO&rsquo;s own page and forms are the final word.</p>
<ol class="checks">
<li><strong>Choose an AEDB-certified installer.</strong> Grid-connected rooftop systems must be installed by an installer certified under the AEDB (Certification) Regulations, 2021. Check the certificate on their <a href="/#installers">ProChuno profile</a> and confirm it with PPIB.</li>
<li><strong>Check your sanctioned load and transformer.</strong> Ask the DISCO whether your sanctioned load allows the system size you want and whether your transformer is still open to new solar connections.</li>
<li><strong>Submit the application to your DISCO.</strong> It is commonly asked to include the application form, a copy of your CNIC, a recent paid electricity bill, the installer&rsquo;s certificate, equipment datasheets and a wiring diagram.</li>
<li><strong>Pay the fees.</strong> A processing fee per kW was reported in April 2026 (see the timeline below), and the consumer pays for the meter and any connection work. Ask the installer which fees are already in the quote.</li>
<li><strong>Inspection and meter.</strong> After technical review, the DISCO inspects the system and installs a bidirectional (two-way) meter.</li>
<li><strong>Sign the agreement.</strong> Keep a copy with its start and expiry dates; your terms depend on them.</li>
</ol>
<p>Official pages: <a href="{LESCO}" target="_blank" rel="noopener">LESCO net metering</a> (Lahore) &middot; <a href="{KE}" target="_blank" rel="noopener">K-Electric net metering</a> (Karachi) &middot; for other cities, your DISCO&rsquo;s website or customer service centre.</p>
</section>

<section aria-labelledby="n-existing-h">
<h2 id="n-existing-h">If you already have net metering</h2>
<ul class="checks">
<li>Find the start and expiry dates on your net-metering agreement.</li>
<li>Check how your bill shows exported and imported units, and raise any change in billing with your DISCO in writing.</li>
<li>Before adding panels, replacing the inverter or changing your sanctioned load, ask the DISCO whether the change moves you to the new rules.</li>
</ul>
</section>

<section aria-labelledby="n-ask-h">
<h2 id="n-ask-h">Questions to ask your installer</h2>
<ul class="checks">
<li>Is the system sized for my daytime use or for my whole monthly bill, and why?</li>
<li>Who prepares and submits the net-billing application, and which fees are included in the quote?</li>
<li>Does my sanctioned load allow this size, and has anyone checked my transformer?</li>
<li>How long did recent applications take with my DISCO?</li>
<li>What happens to my payback if the buy-back rate changes?</li>
</ul>
<p>Compare the answers with the <a href="choose-solar-installer.html">guide to choosing a solar installer</a>, the <a href="../tools/solar-quote-comparison.html">quote comparison worksheet</a> and current <a href="solar-system-prices-pakistan.html">solar prices</a>.</p>
</section>

<section aria-labelledby="n-time-h">
<h2 id="n-time-h">What changed in 2026</h2>
<p>Reported changes, newest last, with the original report. Figures are as reported on that date and may since have changed.</p>
<ul class="checks">{timeline}</ul>
</section>

<section class="guide-sources" aria-labelledby="n-sources-h">
<h2 id="n-sources-h">Sources</h2>
<ul class="srclist">
<li><a href="{NEPRA_LEGAL}" target="_blank" rel="noopener">NEPRA legal and regulatory documents</a>, where NEPRA publishes its regulations and amendments.</li>
<li><a href="{NEPRA_AMEND}" target="_blank" rel="noopener">NEPRA draft amendment to the Prosumer Regulations, 2026</a> on existing net-metering agreements.</li>
<li>News reports linked in the timeline above.</li>
</ul>
<p class="note">ProChuno is an independent directory, not a legal adviser, and does not apply for net billing on anyone&rsquo;s behalf.</p>
</section>
</div>"""
    ld = [{
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": "Net metering and net billing in Pakistan",
        "url": canonical,
        "dateModified": REVIEWED.isoformat(),
    }, {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "ProChuno", "item": site},
            {"@type": "ListItem", "position": 2, "name": "Net metering and net billing in Pakistan", "item": canonical},
        ],
    }]
    return {"fname": FNAME, "title": title, "desc": description, "inner": inner, "ld": ld}
