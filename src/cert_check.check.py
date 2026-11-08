"""Check the certificate lookup page: every record is embedded and the data
cannot close its <script> early. Run after build: python3 src/cert_check.check.py"""
import json, re, pathlib
html = pathlib.Path("prochuno-site/tools/installer-certificate-check.html").read_text()
data = re.search(r'<script type="application/json" id="cc-data">(.*?)</script>', html, re.S).group(1)
rows = json.loads(data)
recs = json.load(open("src/data.json"))
assert len(rows) == len(recs), (len(rows), len(recs))
assert {r[5] for r in rows} == {r["slug"] for r in recs}, "slugs differ"
assert all(pathlib.Path(f"prochuno-site/installers/{r[5]}.html").exists() for r in rows), "profile missing"
print("cert_check.check.py:", len(rows), "records OK")
