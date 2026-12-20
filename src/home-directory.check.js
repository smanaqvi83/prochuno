// Run: node src/home-directory.check.js
//
// Self-contained tests (Node built-ins only, no DOM) for the pure helpers in
// src/home-directory.js. They cover the home filter semantics that have to
// match the city pages: multiple query words over the whole haystack, city,
// printed-validity status, service, category size, review minimum, whole-set
// sorting, and the three-company comparison state.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const h = require('./home-directory.js');

function rec(name, opts) {
  opts = opts || {};
  return {
    slug: name.toLowerCase().replace(/[^a-z0-9]+/g, '-'),
    name: name,
    city: opts.city || 'Lahore',
    status: opts.status || 'historical',
    cat: opts.cat || 'C-3',
    valid: opts.valid || '2026-01-01',
    rating: opts.rating || 0,
    reviews: opts.reviews || 0,
    svc: opts.svc || [],
    wsvc: opts.wsvc || [],
    hay: [name, opts.addr || '', opts.city || 'Lahore', opts.cert || '',
      opts.email || '', opts.phone || '', opts.area || ''].join(' ').toLowerCase()
  };
}

// --- query terms -----------------------------------------------------------
assert.deepStrictEqual(h.parseTerms('  Nova   Solar '), ['nova', 'solar']);
assert.deepStrictEqual(h.parseTerms(null), []);
assert.deepStrictEqual(h.parseTerms('   '), []);

// --- matching across fields, multiple words, AND semantics -----------------
const full = rec('Nova Solar', {
  city: 'Lahore', addr: '12 Main Road', cert: 'CR/99/1',
  email: 'info@nova.pk', phone: '0300-1112223', area: 'Punjab',
  status: 'current', svc: ['netmetering', 'batteries'], rating: 4.5, reviews: 3
});

assert.strictEqual(h.matches(full, { q: 'nova' }), true);          // name
assert.strictEqual(h.matches(full, { q: 'main' }), true);          // address
assert.strictEqual(h.matches(full, { q: 'lahore' }), true);        // city
assert.strictEqual(h.matches(full, { q: 'cr/99/1' }), true);       // certificate
assert.strictEqual(h.matches(full, { q: 'info@nova.pk' }), true);  // email
assert.strictEqual(h.matches(full, { q: '0300-1112223' }), true);  // phone
assert.strictEqual(h.matches(full, { q: 'punjab' }), true);        // area
assert.strictEqual(h.matches(full, { q: 'nova lahore' }), true);   // two words
assert.strictEqual(h.matches(full, { q: 'nova quetta' }), false);  // AND semantics
assert.strictEqual(h.matches(full, { terms: ['nova', 'punjab'] }), true);
assert.strictEqual(h.matches(full, { terms: ['nova', 'sindh'] }), false);

// --- city / status / service / size / review minimum -----------------------
assert.strictEqual(h.matches(full, { city: 'Lahore' }), true);
assert.strictEqual(h.matches(full, { city: 'Karachi' }), false);
assert.strictEqual(h.matches(full, { status: 'current' }), true);
assert.strictEqual(h.matches(full, { status: 'historical' }), false);
assert.strictEqual(h.matches(full, { svc: 'batteries' }), true);
assert.strictEqual(h.matches(full, { svc: 'financing' }), false);

const noSvc = rec('Plain Co', { svc: [] });
assert.strictEqual(h.matches(noSvc, { svc: 'batteries' }), false);

// --- winter service evidence filter (separate from website service tags) ---
// A winter key matches only the evidence-gated wsvc list. It must never match
// an existing website tag such as maintenance or batteries, and an existing
// tag must not match a winter key.
const wint = rec('Thermal Co', { svc: ['maintenance', 'batteries'], wsvc: ['thermal'] });
assert.strictEqual(h.matches(wint, { svc: 'thermal' }), true);
assert.strictEqual(h.matches(wint, { svc: 'cleaning' }), false);
assert.strictEqual(h.matches(wint, { svc: 'maintenance' }), true);   // website tag still works
const existing = rec('Maintenance Co', { svc: ['maintenance', 'batteries'], wsvc: [] });
assert.strictEqual(h.matches(existing, { svc: 'thermal' }), false);  // no auto-assign
assert.strictEqual(h.matches(existing, { svc: 'tilt' }), false);
assert.strictEqual(h.matches(existing, { svc: 'batteries' }), true);
const tiltOnly = rec('Tilt Co', { wsvc: ['tilt', 'lithium'] });
assert.strictEqual(h.matches(tiltOnly, { svc: 'tilt' }), true);
assert.strictEqual(h.matches(tiltOnly, { svc: 'lithium' }), true);
assert.strictEqual(h.matches(tiltOnly, { svc: 'thermal' }), false);
assert.strictEqual(h.filterRecords([wint, existing], { svc: 'thermal' }).length, 1);

const c1 = rec('Big C1', { cat: 'C-1' });
const c2 = rec('Mid C2', { cat: 'C-2' });
const c3 = rec('Small C3', { cat: 'C-3' });
assert.strictEqual(h.matches(c1, { size: 'big' }), true);
assert.strictEqual(h.matches(c2, { size: 'big' }), false);
assert.strictEqual(h.matches(c3, { size: 'big' }), false);
assert.strictEqual(h.matches(c2, { size: '500' }), true);
assert.strictEqual(h.matches(c3, { size: '500' }), false);
assert.strictEqual(h.matches(c3, { size: '250' }), true);
assert.strictEqual(h.matches(c3, { size: '' }), true);

assert.strictEqual(h.matches(full, { minRating: 4.5 }), true);
assert.strictEqual(h.matches(full, { minRating: 4.6 }), false);
assert.strictEqual(h.matches(c3, { minRating: 4 }), false);

// --- the match must not be limited to the first rendered page ---------------
const many = [];
for (let i = 0; i < 20; i++) many.push(rec('Company ' + i));
many[17] = rec('Zonk Power', { city: 'Quetta' });
assert.strictEqual(many.slice(0, 12).some(r => r.name === 'Zonk Power'), false);
const found = h.filterRecords(many, { q: 'zonk' });
assert.strictEqual(found.length, 1);
assert.strictEqual(found[0].name, 'Zonk Power');

// filterRecords must not mutate the source array.
const order = many.map(r => r.name).join('|');
h.filterRecords(many, { q: 'company' });
assert.strictEqual(many.map(r => r.name).join('|'), order);

// --- reviews beyond the first 12 still enable the rating controls ----------
// The home page seeds only 12 cards, so a review on record 18 must still be
// visible to the helper that decides whether rating controls are usable.
const reviewed = [];
for (let i = 0; i < 20; i++) reviewed.push(rec('Firm ' + i));
reviewed[17] = rec('Reviewed Co', { rating: 4.5, reviews: 2 });
assert.strictEqual(h.hasReviews(reviewed.slice(0, 12)), false); // seeded page has none
assert.strictEqual(h.hasReviews(reviewed), true);               // whole set does
assert.strictEqual(h.hasReviews([]), false);
assert.strictEqual(h.hasReviews(null), false);

// --- sorting over the whole set --------------------------------------------
const a = rec('Beta', { status: 'current', svc: ['residential'], valid: '2025-01-01', rating: 4, reviews: 2 });
const b = rec('Alpha', { status: 'current', svc: [], valid: '2027-01-01', rating: 5, reviews: 1 });
const c = rec('Gamma', { status: 'historical', svc: ['residential'], valid: '2026-01-01', rating: 5, reviews: 1 });
const d = rec('Delta', { status: 'historical', svc: [], valid: '2024-01-01', rating: 0, reviews: 0 });
const group = [d, c, b, a];

assert.deepStrictEqual(h.sortRecords(group, 'recommended').map(r => r.name), ['Beta', 'Alpha', 'Gamma', 'Delta']);
assert.deepStrictEqual(h.sortRecords(group, 'az').map(r => r.name), ['Alpha', 'Beta', 'Delta', 'Gamma']);
assert.deepStrictEqual(h.sortRecords(group, 'valid').map(r => r.name), ['Alpha', 'Gamma', 'Beta', 'Delta']);
assert.deepStrictEqual(h.sortRecords(group, 'rating').map(r => r.name), ['Alpha', 'Gamma', 'Beta', 'Delta']);
assert.deepStrictEqual(group.map(r => r.name), ['Delta', 'Gamma', 'Alpha', 'Beta']); // sortRecords copies

// --- three-company comparison state ----------------------------------------
let sel = {};
sel = h.selectSlug(sel, 'a', true);
assert.strictEqual(h.compareReady(sel), false);                 // 1 is not enough
assert.strictEqual(h.compareDisabled(sel, 'b'), false);
sel = h.selectSlug(sel, 'b', true);
assert.strictEqual(h.compareReady(sel), true);                  // 2 opens
sel = h.selectSlug(sel, 'c', true);
assert.strictEqual(h.compareReady(sel), true);                  // 3 opens
assert.strictEqual(h.compareDisabled(sel, 'd'), true);          // 4th unchecked box disabled
assert.strictEqual(h.compareDisabled(sel, 'a'), false);         // already selected stays enabled
sel = h.selectSlug(sel, 'd', true);                             // cap ignores the 4th
assert.deepStrictEqual(Object.keys(sel).sort(), ['a', 'b', 'c']);
assert.strictEqual(sel.d, undefined);
sel = h.selectSlug(sel, 'a', false);                            // uncheck frees a slot
assert.strictEqual(h.compareDisabled(sel, 'd'), false);
assert.strictEqual(h.compareReady(sel), true);

// --- generated payload: content hash, counts and rating controls -----------
const root = path.join(__dirname, '..');
// Build first: stale or missing artifacts must fail, not silently skip checks.
const homePath = path.join(root, 'prochuno-site', 'index.html');
assert.ok(fs.existsSync(homePath), 'Run python3 build.py before the generated-output checks');
{
  const home = fs.readFileSync(homePath, 'utf8');
  assert.match(home, /data-has-review="[01]"/, 'Rebuild the current source before testing');
    const ref = home.match(/data-src="(assets\/home-installers-[0-9a-f]+\.json)"/);
    assert.ok(ref, 'home #installers must name a content-hashed payload via data-src');
    const rel = ref[1];
    const payloadPath = path.join(root, 'prochuno-site', rel);
    assert.ok(fs.existsSync(payloadPath), 'referenced payload must exist: ' + rel);
    assert.ok(!fs.existsSync(path.join(root, 'prochuno-site', 'assets', 'home-installers.json')),
      'no unversioned payload file may be generated');
    assert.ok(!home.includes('assets/home-installers.json'),
      'home HTML must not reference the unversioned payload URL');
    const bytes = fs.readFileSync(payloadPath);
    const hash = crypto.createHash('sha256').update(bytes).digest('hex').slice(0, 16);
    assert.strictEqual(path.basename(rel), 'home-installers-' + hash + '.json',
      'payload filename hash must match its bytes');
    const data = JSON.parse(bytes.toString('utf8'));
    const total = parseInt((home.match(/data-total="(\d+)"/) || [])[1], 10);
    const initial = parseInt((home.match(/data-initial="(\d+)"/) || [])[1], 10);
    assert.strictEqual(data.total, total, 'payload total must match data-total');
    assert.strictEqual(data.records.length, data.total, 'records length must match payload total');
    const slugs = (home.match(/data-slug="[^"]+"/g) || []).map(s => s.slice(11, -1));
    assert.strictEqual(slugs.length, initial, 'home must render exactly data-initial cards');
    assert.deepStrictEqual(slugs, data.records.slice(0, initial).map(r => r.slug),
      'initial cards must match the payload recommended order');
    const hasReview = /data-has-review="1"/.test(home);
    // With no approved review the rating controls stay out of sight, so the page
    // never advertises an empty review filter; the script reveals them later.
    const minrating = home.match(/<div class="field"( hidden)?><label for="minrating">Rating<\/label><select id="minrating"([^>]*)>/);
    const ratingOpt = home.match(/<option value="rating"([^>]*)>/);
    assert.ok(minrating, 'rating field must be present');
    assert.strictEqual(!minrating[1], hasReview, 'rating field must be visible exactly when an approved review exists');
    assert.strictEqual(!/\bdisabled\b/.test(minrating[2]), hasReview,
      'minrating must be enabled exactly when an approved review exists');
    assert.strictEqual(!!ratingOpt, hasReview, 'Highest rated must be offered exactly when an approved review exists');
    assert.ok(!/no reviews yet/.test(home), 'home must not advertise "no reviews yet"');
    console.log('home payload: ' + rel + ', ' + data.total + ' records, ' + initial + ' initial cards');
}

// --- city pages: compact payload when total > initial, inline otherwise ----
const cityFiles = fs.readdirSync(path.join(root, 'prochuno-site'))
  .filter(f => /^solar-installers-.+\.html$/.test(f))
  .sort();
assert.ok(cityFiles.length >= 5, 'expected generated city pages');
for (const file of cityFiles) {
  const html = fs.readFileSync(path.join(root, 'prochuno-site', file), 'utf8');
  const total = parseInt((html.match(/data-total="(\d+)"/) || [])[1], 10);
  const initial = parseInt((html.match(/data-initial="(\d+)"/) || [])[1], 10);
  const slugs = (html.match(/data-slug="[^"]+"/g) || []).map(s => s.slice(11, -1));
  const ref = html.match(/data-src="(assets\/solar-installers-[a-z0-9-]+-[0-9a-f]{16}\.json)"/);
  assert.strictEqual(slugs.length, Math.min(total, initial), file + ': rendered card count mismatch');
  if (total > initial) {
    assert.ok(ref, file + ': city with >' + initial + ' records must set content-hashed data-src');
    const payloadPath = path.join(root, 'prochuno-site', ref[1]);
    assert.ok(fs.existsSync(payloadPath), file + ': missing city payload ' + ref[1]);
    const bytes = fs.readFileSync(payloadPath);
    const hash = crypto.createHash('sha256').update(bytes).digest('hex').slice(0, 16);
    assert.ok(path.basename(ref[1]).endsWith('-' + hash + '.json'), file + ': city payload hash mismatch');
    const data = JSON.parse(bytes.toString('utf8'));
    assert.strictEqual(data.total, total, file + ': city payload total mismatch');
    assert.deepStrictEqual(slugs, data.records.slice(0, initial).map(r => r.slug), file + ': initial cards order mismatch');
  } else {
    assert.strictEqual(ref, null, file + ': small city page should not emit a lazy payload');
  }
}

console.log('home-directory ok');
