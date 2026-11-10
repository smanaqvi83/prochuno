"""Checks for the DHA Lahore list: python3 src/dha_lahore.check.py"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dha_lahore

recs = json.load(open(os.path.join(HERE, "data.json")))
d, rows = dha_lahore.load(recs)                      # raises on bad serials, unknown or repeated slugs
assert len(rows) == 31, "the 6 Feb 2026 DHA list has 31 rows; update this when the list changes"

def core(name):                                      # company name without M/S, legal form and punctuation
    name = re.sub(r"^M/?S\s+|\(.*?\)|\b(pvt|private|limited|ltd|smc)\b", " ", name, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", name.lower())
typos = {"cellsoltrde": "cellsoltrade"}              # DHA prints "Cellsol Trde"
for n, name, r in rows:
    if r:
        a = typos.get(core(name), core(name))
        assert a == core(r["name"]), f"row {n}: {name!r} linked to a different name {r['name']!r}"

try:                                                 # a slug that is not in data.json must fail loudly
    dha_lahore.load([r for r in recs if r["slug"] != rows[0][2]["slug"]])
    raise SystemExit("unknown slug was accepted")
except ValueError:
    pass
print("dha_lahore checks passed")
