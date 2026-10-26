#!/usr/bin/env python3
"""Match a quote-desk lead to certified installers and draft the outreach.

This is the bench tool for the manual quote desk described in docs/lead-desk.md.
It uses the same registry the site is built from, so the shortlist can only ever
contain installers that are listed, in the right category for the system size,
and currently valid.

Usage
  python3 src/match_lead.py --city Lahore --kw 10
  python3 src/match_lead.py --city Lahore --kw 10 --units 1200 --need "Home rooftop"
  python3 src/match_lead.py --city Karachi --kw 8 --units 700 --log

--log appends one row to ops/leads.csv (created with a header if missing). That
file holds personal data and is gitignored: never commit it.
"""

import argparse
import csv
import datetime
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "data.json"
LEADS = ROOT / "ops" / "leads.csv"
SITE = "https://prochuno.com/"
HEADER = [
    "date", "city", "need", "kw", "units", "name", "whatsapp", "status",
    "installer_1", "installer_2", "installer_3", "notes",
]

# System-size ceiling per certification category (AEDB Certification Regulations 2021).
MAX_KW = {"C-1": float("inf"), "C-2": 500.0, "C-3": 250.0}


def fdate(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def load(today):
    records = json.loads(DATA.read_text())
    for r in records:
        r["current"] = bool(r.get("valid")) and datetime.date.fromisoformat(r["valid"]) >= today
    return records


def eligible(records, city, kw, include_lapsed):
    want = city.strip().lower()
    out = []
    for r in records:
        if r["city"].strip().lower() != want:
            continue
        if not include_lapsed and not r["current"]:
            continue
        if kw and kw > MAX_KW.get(r["cat"], 0):
            continue
        out.append(r)
    # Current first, then confirmed services, then the longest remaining validity.
    out.sort(key=lambda r: (
        not r["current"],
        not r.get("svc"),
        -datetime.date.fromisoformat(r["valid"]).toordinal(),
        r["name"].lower(),
    ))
    return out


def intl(wa):
    """data.json stores the WhatsApp number in international form (92315…)."""
    digits = re.sub(r"\D", "", wa or "")
    if not digits:
        return ""
    if digits.startswith("92"):
        return "+" + digits
    if digits.startswith("0"):
        return "+92" + digits[1:]
    return "+92" + digits


def draft(r, args):
    need = args.need or "a rooftop solar system"
    size = f" about {args.kw:g} kW" if args.kw else ""
    units = f", using around {args.units:g} units a month" if args.units else ""
    return (
        f"Assalam o Alaikum, this is ProChuno. A customer in {r['city']} has asked for quotes "
        f"for {need}{size}{units}. Can I send you the details? Reply YES and I will share "
        f"the requirement."
    )


def show(r, i, args):
    wa = r.get("wa") or ""
    tel = r.get("nums") or []
    print(f"\n  {i}. {r['name']}  [{r['cat']}]")
    print(f"     certificate {r['cert']}" + (f", valid to {fdate(r['valid'])}" if r.get("valid") else ""))
    if not r["current"]:
        print("     NOT CURRENT on the source list — confirm the renewed certificate before sending a lead")
    print(f"     phone   {', '.join(tel) if tel else 'not listed'}")
    print(f"     WhatsApp {intl(wa) if wa else 'not listed'}")
    print(f"     profile  {SITE}installers/{r['slug']}.html")
    if wa:
        print(f"     message  {draft(r, args)}")


def city_alternatives(records, kw, exclude):
    counts = {}
    for r in records:
        if r["current"] and (not kw or kw <= MAX_KW.get(r["cat"], 0)):
            counts[r["city"]] = counts.get(r["city"], 0) + 1
    ranked = sorted(((c, n) for c, n in counts.items() if c != exclude and n >= 3),
                    key=lambda x: (-x[1], x[0]))
    return ranked[:5]


def log_row(records, args, chosen):
    LEADS.parent.mkdir(exist_ok=True)
    new = not LEADS.exists()
    names = [r["name"] for r in chosen] + [""] * (3 - len(chosen))
    with LEADS.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(HEADER)
        w.writerow([
            datetime.date.today().isoformat(),
            args.city,
            args.need or "",
            f"{args.kw:g}" if args.kw else "",
            f"{args.units:g}" if args.units else "",
            args.name or "",
            re.sub(r"[^\d+]", "", args.whatsapp or ""),
            "sent",
            *names,
            args.notes or "",
        ])
    print(f"\nlogged to {LEADS.relative_to(ROOT)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Shortlist installers for a quote-desk lead.")
    ap.add_argument("--city", required=True, help="city of the site, e.g. Lahore")
    ap.add_argument("--kw", type=float, help="system size in kWp (filters by certification category)")
    ap.add_argument("--units", type=float, help="monthly units from the bill")
    ap.add_argument("--need", help='e.g. "Home rooftop", "Factory or large site"')
    ap.add_argument("--name", help="customer name, for the log only")
    ap.add_argument("--whatsapp", help="customer WhatsApp, for the log only")
    ap.add_argument("--notes", help="anything else, for the log only")
    ap.add_argument("--limit", type=int, default=3, help="how many installers to shortlist (default 3)")
    ap.add_argument("--allow-lapsed", action="store_true",
                    help="also consider listings whose validity date has passed")
    ap.add_argument("--log", action="store_true", help="append the lead to ops/leads.csv")
    args = ap.parse_args(argv)

    today = datetime.date.today()
    records = load(today)

    matches = eligible(records, args.city, args.kw, args.allow_lapsed)
    if not matches:
        print(f"No {'matching' if not args.allow_lapsed else 'listed'} installers in {args.city}"
              f"{f' for {args.kw:g} kW' if args.kw else ''}.", file=sys.stderr)
        alts = city_alternatives(records, args.kw, args.city.strip().lower())
        if alts:
            print("Cities with at least three current installers for this size:", file=sys.stderr)
            for c, n in alts:
                print(f"  {c} ({n})", file=sys.stderr)
        return 1

    chosen = matches[: args.limit]
    print(f"Lead desk — {args.city}"
          f"{f' · {args.kw:g} kW' if args.kw else ''}"
          f"{f' · {args.need}' if args.need else ''}")
    print(f"{len(matches)} current installer(s) match; sending to {len(chosen)}.")
    print("Send one at a time, in order, and wait for a reply before the next.")
    for i, r in enumerate(chosen, 1):
        show(r, i, args)

    if len(chosen) < args.limit:
        print(f"\nOnly {len(chosen)} current match(es). Add {args.limit - len(chosen)} from a nearby city,"
              " or widen the size.")
    if args.log:
        log_row(records, args, chosen)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
