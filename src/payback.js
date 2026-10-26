// Payback arithmetic for a rooftop system in Pakistan under net billing.
//
// Runs only in this browser: no network calls, no storage. Every rupee figure is
// either typed by the visitor or taken from a dated, linked report shown on the
// page. Nothing here is a quote, a design or advice.
//
// The model, in plain words:
//   generation  = kWp x (units per kWp per month)
//   self-used   = the part of generation the site actually uses while the sun is up
//                 (cannot exceed what the site consumes in a month)
//   exported    = generation - self-used
//   saving      = self-used x import tariff + exported x buy-back rate
//
// Under the old net metering rules every generated unit cancelled an imported one,
// so the old saving was min(generation, monthly consumption) x import tariff. That
// second number is shown only for comparison, to show what the 2026 change costs.

(function () {
  'use strict';

  var BOUNDS = {
    kw: [0.5, 2000, 'System size must be between 0.5 and 2000 kWp.'],
    cost: [50000, 500000000, 'Installed cost must be between Rs 50,000 and Rs 500 million.'],
    units: [0, 100000, 'Monthly units must be between 0 and 100,000, or left blank.'],
    tariff: [1, 500, 'Your per-unit rate must be between Rs 1 and Rs 500.'],
    yieldM: [40, 250, 'Units per kWp per month must be between 40 and 250.'],
    self: [0, 100, 'Self-use share must be between 0 and 100 percent.'],
    buyback: [0, 500, 'Buy-back rate must be between Rs 0 and Rs 500.'],
    oldbuyback: [0, 500, 'Old net-metering rate must be between Rs 0 and Rs 500, or left blank.']
  };

  function el(id) { return document.getElementById(id); }

  function commas(n) {
    var s = String(Math.round(Math.abs(n)));
    var out = '';
    for (var i = 0; i < s.length; i++) {
      if (i > 0 && (s.length - i) % 3 === 0) out += ',';
      out += s.charAt(i);
    }
    return (n < 0 ? '-' : '') + out;
  }

  function rs(n) { return 'Rs ' + commas(n); }

  function yrs(n) {
    if (!isFinite(n) || n <= 0) return 'not reached';
    if (n > 40) return 'over 40 years';
    return (n < 10 ? n.toFixed(1) : String(Math.round(n))) + ' years';
  }

  function read(key) {
    var v = parseFloat((el('p-' + key) || {}).value);
    return isFinite(v) ? v : NaN;
  }

  function check(key, optional) {
    var v = read(key);
    if (isNaN(v)) return optional ? { ok: true, value: null } : { ok: false, msg: BOUNDS[key][2] };
    var b = BOUNDS[key];
    if (v < b[0] || v > b[1]) return { ok: false, msg: b[2] };
    return { ok: true, value: v };
  }

  function scenario(i, opts) {
    var gen = i.kw * (opts.yieldM || i.yieldM);
    var self = Math.min(gen * ((opts.self === undefined ? i.self : opts.self) / 100), i.units || Infinity);
    var exported = gen - self;
    var saving = self * i.tariff + exported * (opts.buyback === undefined ? i.buyback : opts.buyback);
    var cost = i.cost * (opts.costFactor || 1);
    return {
      gen: gen, self: self, exported: exported,
      monthly: saving, annual: saving * 12,
      payback: saving > 0 ? cost / (saving * 12) : Infinity
    };
  }

  function row(label, s) {
    return '<tr><th scope="row">' + label + '</th><td>' + rs(s.monthly) +
      '</td><td class="num">' + yrs(s.payback) + '</td></tr>';
  }

  var tracked = false;

  function track(i, s) {
    // One completion event per view: enough to measure tool use, no noise.
    if (tracked || !window.gtag) return;
    tracked = true;
    try {
      gtag('event', 'payback_calculated', {
        system_kw_band: i.kw <= 5 ? 'up-to-5' : i.kw <= 15 ? '5-15' : i.kw <= 250 ? '15-250' : 'over-250',
        self_use_band: i.self < 40 ? 'under-40' : i.self <= 70 ? '40-70' : 'over-70',
        payback_band: !isFinite(s.payback) ? 'none' : s.payback <= 5 ? 'up-to-5y' : s.payback <= 10 ? '5-10y' : 'over-10y'
      });
    } catch (e) {}
  }

  function update() {
    var err = el('p-error');
    var promptEl = el('p-prompt');
    var out = el('p-result');
    var keys = ['kw', 'cost', 'tariff', 'yieldM', 'self', 'buyback'];
    var vals = {};
    var failed = null;

    for (var k = 0; k < keys.length; k++) {
      var r = check(keys[k]);
      if (!r.ok) { failed = r.msg; break; }
      vals[keys[k]] = r.value;
    }
    if (!failed) {
      var u = check('units', true);
      if (!u.ok) failed = u.msg;
      else vals.units = u.value;
    }
    if (!failed) {
      var ob = check('oldbuyback', true);
      if (!ob.ok) failed = ob.msg;
      else vals.oldbuyback = ob.value || 0;
    }

    // Nothing is prefilled for cost or tariff: both belong to the visitor.
    var emptyInput = !String((el('p-cost') || {}).value || '').trim() ||
      !String((el('p-tariff') || {}).value || '').trim();

    if (failed) {
      if (out) out.hidden = true;
      if (emptyInput) {
        // First visit: ask for the one number only the visitor has.
        if (promptEl) promptEl.hidden = false;
        err.hidden = true;
        return;
      }
      if (promptEl) promptEl.hidden = true;
      err.textContent = failed;
      err.hidden = false;
      return;
    }
    err.hidden = true;
    if (promptEl) promptEl.hidden = true;

    var i = vals;
    var capped = i.units !== null && i.units > 0 && i.kw * i.yieldM * (i.self / 100) > i.units;
    var s = scenario(i, {});
    var costKw = i.cost / i.kw;

    el('r-gen').textContent = commas(s.gen) + ' units';
    el('r-selfuse').textContent = commas(s.self) + ' units';
    el('r-export').textContent = commas(s.exported) + ' units';
    el('r-costkw').textContent = rs(costKw) + ' per kWp';
    el('r-month').textContent = rs(s.monthly);
    el('r-year').textContent = rs(s.annual);
    el('r-payback').textContent = yrs(s.payback);
    var pb2 = el('r-payback2');
    if (pb2) pb2.textContent = yrs(s.payback);

    var note = el('r-cap');
    note.hidden = !capped;
    if (capped) {
      note.textContent = 'Self-use is capped at your monthly consumption of ' + commas(i.units) +
        ' units: a site cannot use more power than it consumes. Lower the system size or the self-use share.';
    }

    var cmp = el('r-compare');
    if (i.units > 0) {
      // Net metering netted generation against use; the monthly surplus was bought
      // back at the old rate (about Rs 26), not thrown away.
      var nm = Math.min(s.gen, i.units) * i.tariff + Math.max(0, s.gen - i.units) * i.oldbuyback;
      var nmPayback = nm > 0 ? i.cost / (nm * 12) : Infinity;
      el('r-nm').textContent = yrs(nmPayback);
      var diff = s.payback - nmPayback;
      var size = function (n) { return (n < 10 ? n.toFixed(1) : String(Math.round(n))); };
      el('r-gap').textContent = (!isFinite(diff) || !isFinite(s.payback))
        ? 'no comparison at these figures'
        : Math.abs(diff) < 0.05 ? 'about the same'
        : diff > 0 ? '+' + size(diff) + ' years longer'
        : size(-diff) + ' years shorter';
      cmp.hidden = false;
    } else {
      cmp.hidden = true;
    }

    var tbody = el('p-sens');
    var rows = [
      row('Use 40% of generation on site', scenario(i, { self: 40 })),
      row('Use 60% of generation on site', scenario(i, { self: 60 })),
      row('Use 80% of generation on site', scenario(i, { self: 80 })),
      row('Exported units earn nothing', scenario(i, { buyback: 0 })),
      row('Installed cost 15% higher', scenario(i, { costFactor: 1.15 })),
      row('Generation 10% lower than assumed', scenario(i, { yieldM: i.yieldM * 0.9 }))
    ];
    tbody.innerHTML = rows.join('');

    out.hidden = false;
    track(i, s);
  }

  function reset() {
    el('p-kw').value = 10;
    el('p-cost').value = '';
    el('p-units').value = 900;
    el('p-tariff').value = '';
    el('p-yieldM').value = 125;
    el('p-self').value = 60;
    el('p-buyback').value = __BUYBACK_DEFAULT__;
    el('p-oldbuyback').value = __OLD_DEFAULT__;
    update();
  }

  function init() {
    var ids = ['p-kw', 'p-cost', 'p-units', 'p-tariff', 'p-yieldM', 'p-self', 'p-buyback', 'p-oldbuyback'];
    for (var i = 0; i < ids.length; i++) {
      var node = el(ids[i]);
      if (node) node.addEventListener('input', update);
    }
    var resetBtn = el('p-reset');
    if (resetBtn) resetBtn.addEventListener('click', reset);
    update();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
