#!/usr/bin/env python3
"""Run: python3 src/prices.check.py

Checks the prices guide's data rules and staleness guard with fixtures:
real src/prices.json loads, bad rows are rejected, old rows are hidden, the
warning appears after WARN_DAYS, and no figures render once all rows are stale.
"""

import datetime
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices

ROW = {"item": "panels", "spec": "A-grade test panel", "low": 38, "high": 45, "unit": "per_watt",
       "date": "2026-10-17", "source": "Test", "url": "https://example.com/", "seller": False}
CTX = {"site": "https://prochuno.com/"}


def page(rows, today):
    return prices.build_page(dict(CTX, today=today), rows)["inner"]


def rejects(change):
    row = dict(ROW, **change)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"rows": [row]}, f)
    try:
        prices.load(f.name)
    except (ValueError, KeyError):
        return True
    finally:
        os.unlink(f.name)
    return False


prices.load()  # the committed data must pass validation

for bad in ({"url": "http://example.com/"}, {"low": 50, "high": 40}, {"high": 450},
            {"unit": "per_panel"}, {"date": "17 Oct"}, {"seller": "no"}, {"source": " "}):
    assert rejects(bad), f"should reject {bad}"

d = datetime.date(2026, 10, 17)
old = dict(ROW, date="2026-08-01", low=10, high=12, spec="Old report")

fresh = page([ROW, old], d + datetime.timedelta(days=5))
assert "Rs 38–45 per watt" in fresh and "Old report" not in fresh, "old rows must be hidden"
assert "may be out of date" not in fresh

warned = page([ROW], d + datetime.timedelta(days=prices.WARN_DAYS + 1))
assert "may be out of date" in warned and "Rs 38–45" in warned

stale = page([ROW], d + datetime.timedelta(days=prices.HIDE_DAYS + 1))
assert "Rs 38" not in stale and "no figures are shown" in stale and "(October" not in stale

bgrade = page([ROW, dict(ROW, spec="B-grade panels", low=25, high=26)], d)
assert "Rs 38–45 per watt" in bgrade, "B-grade rows must not widen the A-grade headline range"

print("prices checks passed")
