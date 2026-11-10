"""Checks for src/installer_stats.py: python3 src/installer_stats.check.py"""
import datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import installer_stats as st

T = datetime.date(2026, 11, 10)
def rec(city, prov, cat, valid):
    return {"city": city, "province": prov, "cat": cat, "valid": valid,
            "status": "current" if datetime.date.fromisoformat(valid) >= T else "historical"}
recs = [rec("Lahore", "Punjab", "C-1", "2027-06-30"), rec("Lahore", "Punjab", "C-3", "2026-11-10"),
        rec("Lahore", "Punjab", "C-3", "2026-11-09"), rec("Karachi", "Sindh", "C-2", "2024-06-30"),
        rec("Quetta", "Balochistan", "C-1", "2027-06-30")]
s = st.summarize(recs, T)
assert (s["n"], s["valid"]) == (5, 3)                      # a date equal to today is still valid
assert s["cat"] == {"C-1": (2, 2), "C-2": (1, 0), "C-3": (2, 1)}
assert s["city"] == [("Lahore", 3, 2), ("Karachi", 1, 0), ("Quetta", 1, 1)]
assert s["province"][0] == ("Punjab", 3, 2)
assert s["year"] == [("2024", 1), ("2026", 2), ("2027", 2)]
assert s["top_date"] == ("2027-06-30", 2)
assert (s["expiring_30"], s["expiring_90"]) == (1, 1)
for key in ("cat",):                                       # every breakdown adds up to the totals
    assert sum(a for a, _ in s[key].values()) == s["n"] and sum(b for _, b in s[key].values()) == s["valid"]
for key in ("city", "province"):
    assert sum(r[1] for r in s[key]) == s["n"] and sum(r[2] for r in s[key]) == s["valid"]
assert st.pct(1, 3) == "33%" and st.pct(0, 0) == "n/a"
assert st.summarize([], T)["top_date"] is None
print("installer_stats checks passed")
