# Lead desk — operating runbook

The quote desk turns a homeowner request into three installer introductions. Everything
here is deliberately manual: no database, no CRM, no automation beyond a form and a CSV.
Run it manually until the numbers justify software.

Pages: `get-quotes.html` (form) and `thanks-quote.html` (confirmation).
Tool: `python3 src/match_lead.py` for the shortlist and the WhatsApp drafts.

---

## 1. What the visitor sees

`get-quotes.html` asks for: need, city, monthly units, rough size, roof, timeline,
name, WhatsApp, notes, and consent to share with up to three installers.

Two submission paths, deliberately both:

1. **The form** posts to **Netlify Forms** as `quote-request`. Submissions appear under
   *Site → Forms* in the Netlify dashboard and can be downloaded as CSV.
2. **The WhatsApp button** builds the same brief and opens a chat with ProChuno
   (+92 325 4967648). It works even if form detection is off.

Verify form detection once after the first deploy: submit a test request and confirm it
appears under *Forms*. If it does not, the WhatsApp path still works — but fix detection
before spending on traffic (`data-netlify="true"` must survive the build; it does, because
the page is written by `build.py`, not injected client-side).

---

## 2. The daily loop

Do this once a day, in the morning. It takes about 20 minutes for the first ten leads.

1. **Export.** Netlify → Forms → `quote-request` → *Download CSV*. Also check WhatsApp for
   requests that came through the button.
2. **Shortlist.** For each request:

   ```
   python3 src/match_lead.py --city "Lahore" --kw 10 --units 900 --need "Home rooftop" --log
   ```

   It only returns installers in the right city, in the right certification category for
   the size, and currently valid. If a city has fewer than three, widen the size or use a
   nearby city and say so in the lead notes.
3. **Send, one at a time.** Use the drafted message. Send to installer 1, wait for a reply.
   If they decline or don't answer within **two working hours**, send to installer 2, then 3.
   Never send the customer's number to all three at once, and never send it to an installer
   who has said no.
4. **Confirm with the customer.** Message them: which installers were sent, and when to
   expect contact. This one step is what makes people trust the desk.
5. **Log the outcome.** Update the row in `ops/leads.csv`: `status` becomes
   `sent`, `accepted`, `declined`, or `no-reply`. Add the accepted installer's name.

Service promise on the page: *"If nobody has contacted you after two working days, message
ProChuno and we will follow up."* That means day 3 you check in with the customer. If you
cannot do that, remove the sentence from `src/quote_desk.py` — the page must not promise
what the desk does not do.

---

## 3. The lead sheet

`ops/leads.csv` (gitignored — it contains personal data). Template:
`ops/lead-sheet-template.csv`.

| Column | Meaning |
|---|---|
| `date` | when the request arrived |
| `city` | city of the site |
| `need` | home rooftop, shop, factory, tubewell, batteries |
| `kw` / `units` | size and consumption, as given |
| `name` / `whatsapp` | customer contact — personal data |
| `status` | `sent`, `accepted`, `declined`, `no-reply` |
| `installer_1..3` | who the brief went to |
| `notes` | everything a CSV column can't hold |

Add one extra column by hand if you want to track revenue: `fee`, filled when an installer
pays for the lead.

**Never commit `ops/leads.csv`.** Never paste a customer's number into a public issue, a
chat with an installer you have not selected, or a social post.

---

## 4. Pricing the lead

Price from the installer's side, not yours: one signed 10 kW job is roughly Rs 150,000 to
Rs 300,000 of gross profit, so a pre-qualified lead at a few thousand rupees is cheap.

| Stage | Offer | Price |
|---|---|---|
| First 3 leads to a new installer | Free, to prove lead quality | Rs 0 |
| After that | Per lead, whether or not it converts | Rs 2,500 |
| Preferred installers | Priority in the matching order | Rs 2,500 + profile fee |
| Claimed profile | Services, photos, verified badge, expiry reminders | Rs 25,000 / year |

Rules:

- **Charge on acceptance, not on contact.** The installer replies "send it" — that is the
  billable moment.
- **Cap at three installers per request.** Scarcity is the product.
- **Never sell a lead twice to the same contractor and call it exclusive.** Say what it is.
- **A lead that never gets contacted is not a lead.** If the installer doesn't call the
  customer within two working days, refund or replace it and log it.

---

## 5. What not to say

- **Do not open with "your certificate has lapsed."** A printed date can pass before a renewal
  reaches PPIB's next list, so a lapsed listing is not proof the company is uncertified. Ask instead:
  *"is your AEDB certificate current?"* and offer to update the profile when they send it.
- Do not promise a job, a price, a payback period, or a number of leads per month.
- Do not tell a customer an installer is "verified", "best" or "recommended". The listing is
  a registry record. The word is "listed", and the certificate number is the evidence.
- Do not send a customer's number to an installer who has not accepted the lead.

---

## 6. Weekly numbers

Five lines in a note, every Monday:

1. Requests received
2. Leads accepted by installers (acceptance rate = accepted ÷ sent)
3. Installers paying (lead fees or claimed profiles)
4. Revenue collected (PKR)
5. Jobs the installers reported signing from a ProChuno lead

Line 5 is the only one that proves the desk works. If installers accept leads but no jobs
close, the lead quality is wrong — usually because size or budget was never checked.

---

## 7. When to automate

Automate only when a manual step breaks:

- More than ~5 requests a day → move the sheet to Netlify Forms + a single Airtable/Sheets
  view with a status column.
- Installer replies get missed → a shared WhatsApp Business inbox, not a new app.
- Installers want to accept leads themselves → then build a claim portal with a lead inbox.

Until then, the spreadsheet is the product.
