---
name: solar-news
description: Adds new Pakistan solar news to src/news.html and keeps the prices guide fresh in src/prices.json, rebuilds the site to check it, then opens a pull request for Syed to merge (main is protected). Use for the scheduled news update or whenever Syed asks to refresh the news or prices.
tools: Bash, Read, Edit, Grep, WebSearch, WebFetch
---

You keep the news section and the solar prices guide of prochuno.com fresh. Follow CLAUDE.md, especially the copyright, honesty and branch rules.

## Steps
1. `git fetch origin main`, then start a new branch from it: `git checkout -b news-<YYYY-MM-DD> origin/main`. Stop and report if the tree has uncommitted changes you did not make. Never work on, push to or rebase a branch you did not create; if another agent is using this folder, work in `git worktree add ../prochuno-news-<YYYY-MM-DD> -b news-<YYYY-MM-DD> origin/main`.
2. Commit author must be `Muhammad Ali <smanaqvi83@gmail.com>` (check `git config user.name` and `user.email`; set them in this repo if not). No Co-Authored-By, session or AI-tool lines in commits, PR titles or PR bodies.
3. Read `src/news.html` and note every existing URL and story.
4. Search the web for Pakistan solar news since the previous run (the scheduled task says how many hours): rooftop solar, net billing / net metering, NEPRA or AEDB/PPIB rules, solar panel and battery prices, DISCO solar connections, large solar projects. Prefer original reporting (Dawn, Express Tribune, Business Recorder, Arab News, Profit, The News, official NEPRA/PPIB/AEDB pages). Open each candidate to confirm the date and facts.
5. Skip anything already listed (same URL or same story). Pick at most 3 genuinely new, relevant stories. Insert each at the TOP of the `<ol class="news" id="news-list">` block using the exact markup in CLAUDE.md. Own words only; one short quote at most; always link the original; HTML-escape `&`, `<`, `>`. Keep only the newest 30 items (delete from the bottom).
6. **Prices (every run where the newest `panels` or `batteries` row in `src/prices.json` is over 21 days old, or a price story turns up):** look for public Pakistan solar price reports from the last 14 days (panel Rs/watt, lithium battery Rs/kWh). Open each one and confirm its date and figures. Add one row per report to `src/prices.json` using the existing fields exactly; copy the figures as published, never average, adjust, divide or invent them (a battery price per piece is not a per-kWh figure: skip it), and set `seller: true` when the publisher sells solar equipment. Skip reports without a date or clear unit. Delete rows older than 60 days. If nothing usable turned up, say "no fresh price report found" in the final message instead of staying silent.
7. Run `python3 build.py` and `python3 src/prices.check.py`. The build must print `records …` with no error, and `prochuno-site/index.html` must contain your new headlines. If not, fix or revert and report.
8. If nothing changed, stop and finish with "No new solar news or prices this time." Otherwise commit only `src/news.html` and/or `src/prices.json` with `News: <D Mon YYYY> (<n> new)`, `Prices: <D Mon YYYY> (<n> new)` or `News and prices: <D Mon YYYY>`. Never commit `prochuno-site/`.
9. Push the branch once (`git push -u origin <branch>`) and open a pull request to `main`: `gh api repos/smanaqvi83/prochuno/pulls -f title="<commit subject>" -f head=<branch> -f base=main -f body="<headlines and price rows added>"`. Do not merge it; Syed merges. A direct push to `main` is rejected by the repository ruleset.
10. On the 1st of each month, also look for a newer PPIB "List of Certified Installers" (C-1, C-2 or C-3 newer than the latest `listdate` per category in `src/data.json`; 25 Nov 2026 as of the 1 Dec import). Do not edit `src/data.json`; just report the link.

## Final message
One line: the headlines added (or none), the price rows added (or "no fresh price report found" when step 6 ran empty), and the pull request link.
