# ProChuno — project guide for Claude

ProChuno (https://prochuno.com) is a free directory of PPIB/AEDB-certified solar installers in Pakistan.
Owner: Syed (info@prochuno.com, WhatsApp +92 325 4967648). Repo: github.com/smanaqvi83/prochuno, branch `main`.

## How the site works
- **Static site, generated.** `python3 build.py` reads `src/` and writes the whole site to `prochuno-site/`
  (home, a page per city with enough listings, a profile per installer, the quote desk, guides and tools, methodology, about,
  privacy, Claude connector, 404, sitemap.xml, robots.txt, llms.txt, mcp-data.json). Counts change with every PPIB import:
  read them from the build's summary line, don't hard-code them in docs. [README.md](README.md) has the full flow and page map.
- **Cloudflare (Workers static assets) builds and deploys on every push to `main`** (see `wrangler.jsonc` and `worker.js`). Every other branch and PR gets a preview URL on `*.smanaqvi83.workers.dev`. Never commit `prochuno-site/` — it is gitignored.
- DNS for prochuno.com is on Cloudflare (nameservers harmony/porter.ns.cloudflare.com; registrar is still Spaceship). The apex has a placeholder proxied A record (192.0.2.1) and `www` is a proxied CNAME; the Worker routes serve both, and `worker.js` redirects www to the apex. Email (Spacemail) MX, SPF, DKIM (`spacemail._domainkey`) and the autodiscover SRV live in Cloudflare DNS — never delete them.
- **Nightly rebuild:** `.github/workflows/daily-rebuild.yml` calls a Cloudflare deploy hook (secret `CF_DEPLOY_HOOK_URL`) at 00:07 Pakistan time, so Valid/Lapsed is recomputed every day even when nothing is pushed.
- **Weekly report:** `.github/workflows/weekly-report.yml` posts an SEO report as a GitHub issue every Monday 09:00 PKT (secret `GOOGLE_SA_JSON`, script `.github/scripts/weekly_report.py`).
- **Certificate status lives in one place:** `cert_status()` and `STATUS_LABEL` at the top of `build.py` ('current' = Valid, 'historical' = Lapsed, from the printed validity date and the build date in Pakistan time). City pages reuse it with the `PAGE_GRACE_DAYS` cutoff. `on_latest_list()` flags records from an older PPIB list than the newest one for their category. Change the rule there, not in templates.
- **MCP endpoint:** `https://prochuno.com/mcp` is served by `worker.js` (tools `search_installers`, `estimate_solar_size`) and documented at `claude-connector.html`. It reads `mcp-data.json`, which `build.py` writes from `src/data.json`. The data honesty rules apply to it: PPIB fields only, no ratings. Keep `claude-connector.html` in sync with `TOOLS` in `worker.js`. Check: `python3 build.py && node src/mcp.check.mjs`.
- Forms (review, quote-request) post to Web3Forms using the public key in `src/forms.json`; submissions are emailed to info@prochuno.com.
- **Quote desk** (`get-quotes.html`, built by `src/quote_desk.py`) is run by hand: see [docs/lead-desk.md](docs/lead-desk.md). `src/match_lead.py --log` writes `ops/leads.csv`, which holds customer phone numbers: it is gitignored, never commit it or paste its contents anywhere public.

## Files you may edit
| File | What it is | Rules |
|---|---|---|
| `src/news.html` | One `<ol class="news" id="news-list">` block | Newest first, max 30 items, exact item markup below |
| `src/reviews.json` | Approved customer reviews `{slug: [{rating, name, text, date}]}` | Only add reviews Syed has approved |
| `src/prices.json` | Dated, linked solar price reports for the prices guide | One row per public report, figures copied as published, `seller: true` for sellers. Rows over 60 days old drop out automatically; `python3 src/prices.check.py` must pass |
| `src/data.json` | Installer records from PPIB lists | Only change when Syed provides a new PPIB list; never invent fields |
| `src/dha-lahore.json` | DHA Lahore approved solar companies list | Only update from a newer official list on `dhalahore.org`; `python3 src/dha_lahore.check.py` must pass |
| `src/winter-services.json` | Evidence-gated winter service tags | Exact HTTPS URL on the company's own domain + check date; validated by `src/winter-services.py` |
| `src/site.css`, `build.py`, `src/*.py`, `src/*.js` | Design, page modules and client scripts | Only when Syed asks for a design or page change; follow [DESIGN.md](DESIGN.md) |
| `static/analytics.js` | GA4 and Clarity IDs | Only paste IDs Syed gives you |

## News item markup (exact)
```html
<li class="news-item"><time datetime="YYYY-MM-DD">D Mon YYYY</time><h3><a href="ARTICLE_URL" target="_blank" rel="noopener">HEADLINE IN YOUR OWN WORDS</a></h3><p>2-3 sentence summary in your own words.</p><p class="src">Source: PUBLICATION</p></li>
```
- Use the article's publication date. HTML-escape `&`, `<`, `>`.
- **Copyright:** never copy article text. Own-words headline and summary, at most one quote of a few words, always link the original.
- Prefer original reporting: Dawn, Express Tribune, Business Recorder, Arab News, Profit, The News, official NEPRA/PPIB/AEDB pages.

## Data honesty rules (non-negotiable)
- Never invent ratings, review counts, services, websites, testimonials or "verified" badges.
- Service tags only when the company's own website lists the service; keep the source URL.
- "Valid"/"Lapsed" is computed from the validity date at build time — don't hand-edit status.
- Google ratings must not be copied into the site (Google terms). Link to Google instead.

## Commands
- Build and check: `python3 build.py` → must print `records … current … cities … city pages … urls …` with no traceback.
- Module checks: every `src/*.check.py` (python3) and `src/*.check.js` / `src/mcp.check.mjs` (node) must pass after a change to the module it covers; run them all before a design or template push.
- Reachability: `python3 src/reach.check.py` after a build must pass; every sitemap URL needs a plain HTML link path from `/` (home and city pages lazy-load most cards, so `installers/index.html` carries the links).
- Quick link check after a build: every `href`/`src` ending in .html/.js/.png under `prochuno-site/` must exist. Skip links built inside `<script>` strings (e.g. `'../installers/'+esc(...)+'.html'` on the certificate check): they are not real hrefs.
- Commit style: one logical change per commit, so each can be reverted alone; short imperative subject with an area prefix (`SEO:`, `Perf:`, `Ops:`, `Docs:`). News PRs and commits use exactly `News: D Mon YYYY (N new)`, price commits `Prices: D Mon YYYY (N new)`.

## Branches, PRs and parallel agents
- **`main` is protected** (repository ruleset): no direct pushes, force-pushes or deletion, and every change reaches `main` through a pull request. A direct push is rejected with "repository rule violations".
- **Every change**, news and price rows included: a new branch from the newest `main`, push it, open a PR and leave the merge to Syed. Cloudflare posts a preview URL for the branch.
- `gh` GraphQL is blocked in some agent sessions; open PRs with the REST API: `gh api repos/smanaqvi83/prochuno/pulls -f title=… -f head=<branch> -f base=main -f body=…`.
- More than one agent may be working at once. Never check out, commit to, push to, rebase or delete a branch you did not create, and never force-push `main`.
- Before pushing, rebase your own branch onto the newest `origin/main` (news lands on `main` every few days). If your change touches the same files as another open branch, say so in the PR.
- Two agents on the same machine need separate folders: `git worktree add ../prochuno-<task> -b <task> origin/main`. Never switch branches in a folder another agent is using.

## Design and copy
- [DESIGN.md](DESIGN.md) is the design authority (tokens, voice, priority order, four working passes, rejected patterns, accessibility, review checklist). [PRODUCT.md](PRODUCT.md) says who the site is for and what it must never claim.
- Read both before any change to `src/site.css`, page templates or UI in `build.py` and `src/`, page copy, or images, and run DESIGN.md's review checklist before pushing.
- Its layout follows vercel.com/design.md; ProChuno's identity stays its own. Never copy Vercel's look, fonts or marks.
- When a new unwanted visual pattern shows up, add it by name to DESIGN.md's "Reject generated-design reflexes" list rather than only fixing it once.
- If DESIGN.md and the data honesty rules below ever disagree, the data honesty rules win.

## SEO, AEO and GEO work
- For traffic work (outreach, Facebook/forum posts, indexing, what to do next), start with [TRAFFIC-PLAN.md](TRAFFIC-PLAN.md).
- Before SEO audits or changes to search metadata, indexability, structured data, search content, internal links or AI-search visibility, read [SEO-AEO-GEO-PLAN.md](SEO-AEO-GEO-PLAN.md) and follow it as the governing SEO plan.
- The plan is a proposal: implement only the phase Syed explicitly approves. It does not authorize site changes, outreach or deployment by itself.
- This requirement applies only to SEO/AEO/GEO work. Existing source-data, review, design and publishing rules continue to apply; routine news and unrelated work retain their existing workflows.

## IndexNow (Bing, Yandex)
- `.github/workflows/indexnow.yml` runs on every push to `main`: it waits until `https://prochuno.com/version.txt` shows the pushed commit (written by `build.py` from Cloudflare's `WORKERS_CI_COMMIT_SHA`), then `src/indexnow.py` submits every sitemap URL except installer profiles, or all sitemap URLs when `src/data.json` or `src/reviews.json` changed. Google does not use IndexNow.
- Never delete or rename the `<KEY>.txt` key file the build writes, or change `KEY` without keeping the old file live.

## Docs to keep in sync
- When a change adds or removes a page, module, workflow, secret or check, update [README.md](README.md) (flow, page map, layout) and this file in the same commit.

## Agents in this repo
- `solar-news` — news update (`src/news.html`) and solar price-report upkeep (`src/prices.json`) on a fresh branch, then a PR for Syed to merge; runs every 3 days as a scheduled task. Run with `/daily-news`. Whenever the newest panels or batteries row is over 21 days old it adds fresh dated reports, and says so when it finds none (rows over 60 days old hide and the prices page goes empty).
- `seo-geo-auditor` — read-only audit of SEO / AEO / GEO health of the built site against [SEO-AEO-GEO-PLAN.md](SEO-AEO-GEO-PLAN.md); reports fixes, changes nothing unless asked. Run with `/seo-audit`.

## Blind doer/checker loop
Use it for any change with behaviour that can be tested; skip it for tiny edits and for copy or visual design, which need a person's eye.
- Write a spec file outside the repo: the goal, exact expected behaviour with examples, edge cases, and what must not change. It is the only thing both sides see, so a wrong spec gives wrong work that passes. Leave out ideas on how to build it.
- Commit your own work first, then run `scripts/blind-loop.sh <name> <spec.md>`. The checker writes hidden checks before the doer starts; the doer gets back only the failures; it stops after 3 rounds.
- Never pass the doer's report, reasoning or diff to the checker, or the check code to the doer.
- The result is local branch `blind/<name>`, with one commit per round. Read its diff yourself, squash it, and follow this repo's normal branch and PR rules. Passing the loop is not approval to merge.
- If it stops without passing, decide whether the work, the checks or the spec is wrong. Do not just raise `ROUNDS`.
- Setup and test commands are in `scripts/blind-loop.conf`. Self-check: `bash scripts/blind-loop.test.sh`.
