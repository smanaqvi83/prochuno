"""Check the city guides after `python3 build.py`: every city page has one, names its
electricity company, and shows the PVGIS yearly figure that matches the stored data.
Run: python3 src/city-guides.check.py"""
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'prochuno-site')
pv = json.load(open(os.path.join(ROOT, 'src', 'winter-pvgis.json')))['cities']
pages = glob.glob(os.path.join(OUT, 'solar-installers-*.html'))
assert pages, 'build first'
for path in pages:
    s = open(path, encoding='utf-8').read()
    city = re.search(r'<h1[^>]*>Solar companies and installers in ([^<]+)</h1>', s).group(1)
    g = re.search(r'<section class="block" id="guide".*?</section>', s, re.S)
    assert g, f'{city}: no city guide'
    assert s.index('id="guide"') < s.index('id="installers"'), f'{city}: city guide must precede card list'
    assert 'id="news-list"' not in s, f'{city}: city page must not duplicate the national news list'
    g = g.group(0)
    assert re.search(r'<strong>Electricity company:</strong> [A-Z]', g), f'{city}: no electricity company'
    if city in pv:
        year = round(sum(m['E_m'] for m in pv[city]['standard']['months']))
        assert f'{year:,} units a year' in g, f'{city}: yearly figure missing or wrong (expected {year:,})'
    else:
        assert 'units a year' not in g, f'{city}: yield shown without stored PVGIS data'
print(f'city-guides ok: {len(pages)} city pages')
