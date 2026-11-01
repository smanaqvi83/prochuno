# ProChuno website monitor

Runs every 3 days as a scheduled task. Each run compares the live sources with
`latest.json` (the previous snapshot), writes `reports/YYYY-MM-DD.md`, and replaces
`latest.json`. This branch is never merged into `main`; nothing here changes the site.

Sources: PPIB certified-installer lists (C-1, C-2, C-3), the websites of listed
installers that have one (from `src/data.json` on `main`), and NEPRA / PPIB news.
