# ProChuno

Directory of PPIB/AEDB-certified solar installers in Pakistan — https://prochuno.com

Cloudflare (Workers static assets) builds the site on every push to `main`: `python3 build.py` writes the static site to `prochuno-site/` (not committed).

## Files
- `build.py` — generates the home page, 33 city pages, a profile page for every installer, sitemap, robots.txt, llms.txt.
- `src/data.json` — installer records (from PPIB C-1, C-2, C-3 lists). Valid/Lapsed is worked out from the validity date on each build.
- `src/news.html` — the news list (`<ol class="news" id="news-list">`). Updated daily; newest item first, max 30.
- `src/reviews.json` — approved customer reviews, keyed by installer slug: `{"slug": [{"rating": 5, "name": "...", "text": "...", "date": "Oct 2026"}]}`.
- `src/site.css` — all styles. `static/` — images and `analytics.js` (paste GA4 / Clarity IDs there).

## Build locally
python3 build.py && open prochuno-site/index.html
