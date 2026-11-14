# ProChuno traffic plan (20 October 2026)

A standalone brief for any agent or person working on getting traffic to prochuno.com. Read `CLAUDE.md` (site rules) and `SEO-AEO-GEO-PLAN.md` (governing SEO plan and approval table) before acting. This file does not approve anything by itself. The approval status of each workstream is stated below, and only Syed changes it.

---

## 1. Where things stand

**Live site:** 576 installer profiles, 33 city pages, the size calculator, the quote comparison worksheet, the choose-an-installer guide, the solar prices guide (`/guides/solar-system-prices-pakistan.html`), the net metering / net billing guide (`/guides/net-metering-pakistan.html`) and 3 winter pages. 620 URLs in the sitemap.

**Indexing**
- **Google:** the Search Console Page indexing report (last updated 12 Oct) shows 8 indexed and 4 not indexed. URL Inspection shows more pages indexed than that, including Rawalpindi and Faisalabad.
- **Manual requests made 19 Oct:** prices guide, net-metering guide, home, Lahore, Karachi and Islamabad.
- **Bing / Yandex:** IndexNow runs automatically after every deploy. A full submission of all 620 URLs succeeded on 19 Oct.

**Search Console, last 28 days (data through 17 Oct, so before the two new guides):** 160 impressions, 3 clicks, average position 14.2.

| Query | Position |
|---|---|
| solar companies in karachi | 93 |
| solar panel distributors in karachi | 93 |
| solar company rawalpindi | 84 |
| solar companies in faisalabad | 75 |
| growatt inverter service center lahore | 56 |
| solar near me / solar panel dealers near me | 11 |
| solar setup near me | 8 |

| Page | Impressions | Position |
|---|---|---|
| Home | 94 | 8.2 |
| Karachi | 38 | 24.2 |
| Lahore | 27 | 14.8 |
| Multan | 22 | 7.0 |

**Diagnosis:** people search for exactly what ProChuno offers, and Google already connects the site to those searches. For the valuable city searches, though, it ranks on page 9–10, where nobody looks. The page targeting is right. What's missing is trust: the domain is about two weeks old and almost no other site links to it. **The main lever now is links and mentions from other sites, not more pages.**

---

## 2. Workstream A: installer outreach (D7)

**Status: approved by Syed, 14 Nov 2026 (`SEO-AEO-GEO-PLAN.md` §2, D7).** Counts below are from 20 Oct; as of 14 Nov the data has 798 records, 332 with an unexpired validity date. Agents may prepare lists and drafts. Only Syed sends messages, from his own accounts.

**Why:** installers are the people most likely to link to ProChuno, through their own profile. Each link from a real company website or Facebook page builds the trust the site lacks. Replies also bring corrected details and certificate renewals, and later on, conversations about paid placement.

**Who to contact, from `src/data.json`**
- 571 of 576 records have an email address, and 549 have WhatsApp.
- 105 records have an unexpired validity date. 102 of them have WhatsApp: Karachi 29, Lahore 21, Islamabad 12, Rawalpindi 7, Faisalabad 6, Multan 6.
- 38 records have a website on file. All 38 have a printed validity date that has passed, so the message offers to update a renewed certificate.
- **Order:**
  1. Valid-certificate installers in Lahore, Karachi and Islamabad.
  2. The 38 with websites, since they can add a link immediately.
  3. Everyone else, by city size.

**Channel and pace**
- **Email first,** from info@prochuno.com. Send in batches of **20–30 a day**. Use plain text, one recipient per email (never CC/BCC lists), and a personal greeting with the company name. A new domain sending hundreds of identical emails in one day lands in spam.
- **WhatsApp second,** only for valid-certificate installers who don't reply to email. Send at most **15–20 a day**, each one sent by hand. Bulk identical WhatsApp messages from a new number get the number banned. It's the business number on the site, so it must not be risked.

**Rules (non-negotiable)**
- A listing never requires a link, and ranking order never depends on one. Say so if asked.
- Never imply ProChuno certifies, verifies or endorses anyone. ProChuno shows the PPIB list record.
- No paid-placement pitch in the first message. If an installer asks about it, reply that options are coming and note their interest.
- Correct details only from evidence the installer sends, such as a renewed certificate. `src/data.json` changes follow `CLAUDE.md`.
- Stop messaging anyone who asks you to stop.

**Email template (fill the placeholders per company)**

> **Subject:** {Company} is listed on ProChuno
>
> Assalam o Alaikum,
>
> ProChuno (prochuno.com) is a free, independent directory of solar installers on PPIB's certified installer lists. {Company} is listed here:
> {profile URL}
>
> The page shows your certificate number, category and the validity date printed on the PPIB list ({validity date}), plus your phone and WhatsApp so customers can contact you directly. There is no charge and nothing to sign up for.
>
> Two optional things:
> 1. If a detail is wrong or out of date, for example a renewed certificate, reply with the correct details and we will update the page.
> 2. If you have a website or Facebook page, you are welcome to link to your profile. The link code is on the page under "Is this your company?".
>
> Regards,
> Syed
> ProChuno · info@prochuno.com · WhatsApp +92 325 4967648

For records whose printed validity date has passed, replace point 1 with: "The validity date on the PPIB list we have has passed. If you have renewed, send us the new certificate and we will show the new date."

**WhatsApp template (Roman Urdu, one company at a time)**

> Assalam o Alaikum. ProChuno.com par aap ki company {Company} PPIB certified installers ki free list mein shamil hai: {profile URL}
> Agar koi detail ghalat ya purani ho to bata dein, hum theek kar dein ge. Shukriya. Syed, ProChuno

**Tracking sheet (outside the repo; it holds contact history)**

Columns: company, slug, city, certificate status, email, WhatsApp, channel, sent date, replied (Y/N), reply summary, details corrected (Y/N), link added (URL), interested in paid placement (Y/N), do-not-contact (Y/N).

**Success measure after 2 weeks:**
- reply rate of at least 10%,
- at least 5 installers linking to their profile,
- at least 3 corrected or renewed records.

---

## 3. Workstream B: Facebook groups and forums

**Status:** Syed posts from his own accounts. Agents draft posts. This needs no site change, so it isn't blocked by any plan decision.

**Why:** most solar buyers in Pakistan ask questions in Facebook groups, WhatsApp groups and YouTube comments before they ever search Google. One useful answer in a large group can bring more visitors in a day than the site gets from Google in a month. Some of those people share the link elsewhere, which helps search rankings indirectly.

**How to do it without being treated as spam**
1. **Join 5–8 active groups.** Search Facebook for terms like "solar Pakistan", "solar Lahore", "solar Karachi" and "net metering Pakistan". Pick groups with daily posts and real questions. Agents must not invent group names; Syed picks the groups.
2. **Read each group's rules.** Many ban links or self-promotion. Where links are banned, answer without one and leave it at that.
3. **Mostly answer questions; sometimes post.** Aim for about 4 helpful comments for every 1 post of your own. The best moments to link are when someone asks:
   - "What is the panel rate today?" → link the prices guide.
   - "Is net metering still available?" or "Should I go hybrid?" → link the net-metering guide.
   - "Which installer in X?" → link the city page, never a single company.
   - "Is this quote fair?" → link the quote worksheet.
4. **The answer must stand on its own** in the comment, with the link as "details and sources here". A comment that's only a link gets deleted.
5. **Don't post the same text in several groups on the same day.** Facebook flags it as spam. Rewrite it for each group and space posts at least a day apart.
6. **Tag links so you can measure them:** `?utm_source=facebook&utm_medium=group&utm_campaign=prices` (or `netmetering`, `city`, `worksheet`). GA4 is already on the site, and the pages' canonical tags keep these tagged URLs out of Google's index.

**Other places, with the same rules:** Reddit (r/pakistan, r/lahore, r/karachi), where self-promotion is strict, so only answer existing questions; and the comment sections of Pakistani solar YouTube videos that discuss prices or net billing.

**Post template: prices (fill in from the live prices page on the day you post)**

> Panel rates people are quoting this month, from published market reports (dated and linked):
> • A-grade panels: about Rs {low}–{high} per watt
> • Lithium batteries: about Rs {low}–{high} per kWh installed
> These are starting points. The final price is negotiated and depends on brand, grade, quantity and city. Always get 2–3 written quotes for the same size.
> Sources and details: https://prochuno.com/guides/solar-system-prices-pakistan.html?utm_source=facebook&utm_medium=group&utm_campaign=prices

**Post template: net billing**

> Since February 2026, new solar connections are on net billing, not net metering. Exported units are bought at a much lower rate than you pay for imported units. So size the system for your daytime use, not your whole bill, and think carefully about whether a battery is worth it.
> Plain-language explainer with NEPRA and news sources: https://prochuno.com/guides/net-metering-pakistan.html?utm_source=facebook&utm_medium=group&utm_campaign=netmetering

**Agent task each week:** after the Monday price update, draft one new prices post and one answer template based on the latest figures and news, then hand them to Syed. Don't reuse last week's wording.

**Success measure after 2 weeks:**
- at least 100 GA4 sessions with `utm_source=facebook`,
- at least 1 WhatsApp contact traced to those sessions.

---

## 4. Workstream C: indexing upkeep

- **IndexNow (Bing, Yandex):** automatic, no action needed. If an "IndexNow" run in GitHub Actions fails, check that the deploy went live.
- **Google:** the daily limit is about 10 URL Inspection requests. Request only new or substantially changed pages. Next candidates:
  - solar-installers-multan.html
  - solar-installers-peshawar.html
  - solar-installers-quetta.html
  - solar-calculator.html
  - guides/choose-solar-installer.html (only if it's still "unknown to Google")
- **Don't request the 576 profiles one by one.** The sitemap covers them.

---

## 5. Workstream D: next content (each item needs Syed's approval in the plan)

1. **One net-billing page per power company (DISCO)** (LESCO, IESCO, FESCO, GEPCO, MEPCO, PESCO, HESCO, SEPCO, QESCO, TESCO, K-Electric). Only for companies whose official net-metering page can be verified, and each page must carry content specific to that company, not a template copy.
2. **Short Q&A guides on real buyer questions:** "Is 10 kW enough for 2 ACs?", "On-grid vs hybrid", "A-grade vs B-grade panels", "Net billing payback".
3. **A "List your company" page with published plans,** like visawala.pk's (PKR 18,000/month featured, PKR 10,000 basic). Only once outreach shows paid interest, and with a clear disclosure that placement is paid.
4. **Certificate lookup tool and certificate verification guide** (Phase 2/3 in the plan).

Don't add thin near-duplicate pages. Rankings are held back by trust, not by the number of pages.

---

## 6. Checkpoints

| Date | Check | Healthy | Act if not |
|---|---|---|---|
| 3 Nov 2026 | Search Console queries/pages; outreach replies; Facebook sessions | "solar companies in karachi" improves from 93 toward 30–50; both guides indexed; outreach replies coming in | Still in the 90s means links are the gap: push outreach harder |
| 17 Nov 2026 | Same, plus links found in Search Console → Links | Some external links appearing; at least 500 impressions a month | Review which channel brought visits and drop the weakest |
| 10 Jan 2027 | Go/no-go review (already scheduled) | At least 50 indexed pages, at least 3,000 impressions a month, clicks on the guides, a few WhatsApp contacts from the site | Decide on more effort, paid ads, or stopping |

Check Search Console weekly, not daily. Daily numbers at this volume are noise.

---

## 7. Open decisions (Syed)

- **D7:** start installer outreach as described in §2. Starting = Syed sends the first email batch.
- **D6:** monthly time and budget (for example, whether to try a small Facebook ad test later).
- **Workstream D:** approve which content item comes next.
