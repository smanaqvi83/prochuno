#!/usr/bin/env python3
"""ProChuno weekly report (Search Console + GA4). Reads the service account JSON from env GOOGLE_SA_JSON.
Prints Markdown to stdout. Read-only: only reads Google data and local repo freshness dates."""
import json, os, datetime, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import net_metering, payback

def freshness_lines(today):
    lines = ["", "## Content freshness"]
    rows = json.loads((ROOT / "src/prices.json").read_text())["rows"]
    for item, label in (("panels", "Solar panel prices"), ("batteries", "Lithium battery prices")):
        dates = sorted((datetime.date.fromisoformat(r["date"]) for r in rows if r["item"] == item), reverse=True)
        if not dates:
            lines.append(f"- **ACTION NEEDED:** {label} has no rows in `src/prices.json`")
            continue
        age = (today - dates[0]).days
        flag = " (**HIDDEN >60d: refill now**)" if age > 60 else (" (**refresh due >21d**)" if age > 21 else "")
        lines.append(f"- {label}: newest {dates[0]} ({age}d old){flag}")
    dha_checked = datetime.date.fromisoformat(json.loads((ROOT / "src/dha-lahore.json").read_text())["checked"])
    for label, rev, limit in (
        ("Net-metering guide (`src/net_metering.py`)", net_metering.REVIEWED, net_metering.STALE_DAYS),
        ("Payback calculator (`src/payback.py`)", payback.REVIEWED, payback.STALE_DAYS),
        ("DHA Lahore guide (`src/dha-lahore.json`)", dha_checked, 90),
    ):
        age = (today - rev).days
        flag = f" (**STALE >{limit}d**)" if age > limit else (f" (**re-check soon, {limit - age}d left**)" if age > limit - 15 else "")
        lines.append(f"- {label}: checked {rev} ({age}d old){flag}")
    return lines

if __name__ == "__main__" and os.environ.get("FRESHNESS_ONLY") == "1":
    print("\n".join(freshness_lines(datetime.date.today())).strip())
    raise SystemExit(0)

from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession

SITE = "sc-domain:prochuno.com"
GA = "properties/558502264"
creds = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["GOOGLE_SA_JSON"]),
    scopes=["https://www.googleapis.com/auth/webmasters.readonly",
            "https://www.googleapis.com/auth/analytics.readonly"])
http = AuthorizedSession(creds)

def post(url, body):
    r = http.post(url, json=body, timeout=60)
    return r.json() if r.ok else {"error": f"{r.status_code} {r.text[:200]}"}

def gsc(start, end, dims, limit=25000):
    u = f"https://searchconsole.googleapis.com/webmasters/v3/sites/{SITE.replace(':', '%3A')}/searchAnalytics/query"
    return post(u, {"startDate": str(start), "endDate": str(end), "dimensions": dims, "rowLimit": limit})

def totals(start, end):
    rows = gsc(start, end, [], 1).get("rows") or [{}]
    r = rows[0]
    return {"clicks": r.get("clicks", 0), "impressions": r.get("impressions", 0),
            "ctr": round(r.get("ctr", 0) * 100, 2), "position": round(r.get("position", 0), 1)}

today = datetime.date.today()
e1 = today - datetime.timedelta(days=3); s1 = e1 - datetime.timedelta(days=6)   # GSC lags 2-3 days
e0 = s1 - datetime.timedelta(days=1);    s0 = e0 - datetime.timedelta(days=6)
t1, t0 = totals(s1, e1), totals(s0, e0)

L = [f"# ProChuno weekly report: {today}", "",
     f"Search Console {s1} to {e1} (vs {s0} to {e0})", "",
     "| Metric | This week | Last week |", "|---|---|---|"]
for k in ("clicks", "impressions", "ctr", "position"):
    L.append(f"| {k} | {t1[k]} | {t0[k]} |")

L += ["", "## Top pages by impressions"]
for r in sorted(gsc(s1, e1, ["page"], 50).get("rows", []), key=lambda r: -r["impressions"])[:10]:
    L.append(f"- {r['keys'][0]}: {int(r['impressions'])} impr, {int(r['clicks'])} clicks, pos {round(r['position'], 1)}")

L += ["", "## Quick wins (position 4-10, 5+ impressions)"]
qw = [r for r in gsc(s1, e1, ["query", "page"]).get("rows", []) if 4 <= r["position"] <= 10 and r["impressions"] >= 5]
for r in sorted(qw, key=lambda r: -r["impressions"])[:8]:
    L.append(f"- \"{r['keys'][0]}\" on {r['keys'][1]}: {int(r['impressions'])} impr, pos {round(r['position'], 1)}")
if not qw: L.append("- none this week")

org = {"filter": {"fieldName": "sessionDefaultChannelGroup",
                  "stringFilter": {"matchType": "EXACT", "value": "Organic Search"}}}
rng = [{"startDate": "28daysAgo", "endDate": "yesterday"}]
g = post(f"https://analyticsdata.googleapis.com/v1beta/{GA}:runReport",
         {"dateRanges": rng, "dimensionFilter": org,
          "metrics": [{"name": "sessions"}, {"name": "totalUsers"}, {"name": "screenPageViews"}]})
L += ["", "## GA4 organic search, last 28 days"]
if g.get("rows"):
    v = [x["value"] for x in g["rows"][0]["metricValues"]]
    L.append(f"- sessions {v[0]}, users {v[1]}, pageviews {v[2]}")
else:
    L.append(f"- {g.get('error', 'no organic sessions')}")
ch = post(f"https://analyticsdata.googleapis.com/v1beta/{GA}:runReport",
          {"dateRanges": rng, "dimensions": [{"name": "sessionDefaultChannelGroup"}], "metrics": [{"name": "sessions"}]})
L += ["", "## GA4 sessions by channel, last 28 days"]
for r in ch.get("rows", []):
    L.append(f"- {r['dimensionValues'][0]['value']}: {r['metricValues'][0]['value']}")
lp = post(f"https://analyticsdata.googleapis.com/v1beta/{GA}:runReport",
          {"dateRanges": rng, "dimensions": [{"name": "landingPage"}], "metrics": [{"name": "sessions"}],
           "orderBys": [{"metric": {"metricName": "sessions"}, "desc": True}], "limit": 8})
L += ["", "## GA4 top landing pages"]
for r in lp.get("rows", []):
    L.append(f"- {r['dimensionValues'][0]['value']}: {r['metricValues'][0]['value']} sessions")

L += ["", "## Index status (URL Inspection)"]
for u in ["/", "/solar-installers-lahore.html", "/solar-installers-karachi.html", "/solar-installers-islamabad.html",
          "/solar-installers-hyderabad.html", "/guides/net-metering-pakistan.html", "/solar-calculator.html"]:
    i = post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
             {"inspectionUrl": "https://prochuno.com" + u, "siteUrl": SITE})
    ix = (i.get("inspectionResult") or {}).get("indexStatusResult") or {}
    st = ix.get("coverageState") or i.get("error") or "?"
    if ix.get("lastCrawlTime"): st += f" (last crawl {ix['lastCrawlTime'][:10]})"
    L.append(f"- {u}: {st}")
L += freshness_lines(today)
print("\n".join(L))
