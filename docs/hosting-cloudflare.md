# Moving hosting from Netlify to Cloudflare

Why: Netlify's free plan has 300 credits a month and each production deploy costs 15, so about
20 deploys a month before the whole site is paused. Cloudflare serves a static site like this
for free with no deploy credits.

The deploy experience stays the same:

| | Netlify today | Cloudflare (Workers Builds) |
|---|---|---|
| Push or merge to `main` | builds and deploys prochuno.com | builds and deploys prochuno.com |
| Pull request | Deploy Preview link in a PR comment | preview URL in a PR comment |
| Build | `python3 build.py` | `python3 build.py` |
| `.html` URLs, `_redirects`, headers | as built | as built (`wrangler.jsonc`, `_headers`, `_redirects`) |
| Forms | Netlify Forms | Web3Forms (emails each submission) |
| IndexNow after deploy | waits for `version.txt` | unchanged (`version.txt` uses `WORKERS_CI_COMMIT_SHA`) |

Nothing changes for visitors or search engines: same URLs, same canonical tags, same redirects.

## Steps (in this order; Netlify stays live until step 6)

1. **Cloudflare account.** Sign up at dash.cloudflare.com (free plan).
2. **Form key.** At web3forms.com, create an access key for `info@prochuno.com`. It is a public key that goes in the page HTML.
3. **Connect the repo.** Cloudflare dashboard → Workers & Pages → Create → Import a repository → GitHub → `smanaqvi83/prochuno`.
   - Project name: `prochuno` (must match `wrangler.jsonc`)
   - Build command: `python3 build.py`
   - Deploy command: `npx wrangler deploy`
   - Builds for non-production branches: **on**, with command `npx wrangler versions upload` (this gives every PR a preview URL and a PR comment)
   - Build variables: `WEB3FORMS_KEY` = the key from step 2
4. **Test on the workers.dev address** Cloudflare shows after the first build:
   - `/`, a city page, an installer page, `/guides/net-metering-pakistan.html`
   - a removed city URL (e.g. `/solar-installers-sialkot.html`) → 301 to `/`
   - a made-up URL → the 404 page
   - submit one quote request and one review → both arrive at info@prochuno.com and land on the thank-you pages
5. **Move DNS to Cloudflare.** Cloudflare → Add a domain → `prochuno.com` → Free. Cloudflare copies the existing DNS records.
   - **Before changing anything, check the email records are all there:** every `MX` record and the `TXT` records for SPF, DKIM and DMARC from Spacemail, exactly as in Spaceship's DNS. If one is missing, add it. Email stops working if these are lost.
   - Remove the old `A`/`CNAME` records for `prochuno.com` and `www` that point to Netlify.
   - In Spaceship, replace the nameservers with the two Cloudflare shows.
   - Then Workers & Pages → `prochuno` → Settings → Domains & Routes → add custom domains `prochuno.com` and `www.prochuno.com`.
6. **Retire Netlify** once prochuno.com has served from Cloudflare for two days and email works:
   - Netlify → Forms → download any submissions you want to keep.
   - Netlify → Site configuration → stop builds, then delete the site.
   - Remove `netlify.toml` in a small PR.

## If something goes wrong

Until step 5, Netlify is untouched and still serving the site. After step 5, switching the
nameservers back to Spaceship's restores the old setup within a few hours.
